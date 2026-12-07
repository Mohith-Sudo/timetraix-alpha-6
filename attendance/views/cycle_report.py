"""HR views for the 26th→25th attendance cycle Excel."""

from django.contrib import messages
from django.http import FileResponse, Http404, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from attendance.cycle_report import (
    cycle_range_for,
    email_cycle_report,
    generate_cycle_report,
)
from attendance.models import AttendanceCycleReport
from base.methods import get_session_company
from horilla.decorators import login_required, permission_required


def _can_manage_cycle_reports(user) -> bool:
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    return user.has_perm("attendance.view_workrecords") or user.has_perm(
        "attendance.view_attendancecyclereport"
    )


@login_required
def attendance_cycle_report_list(request):
    if not _can_manage_cycle_reports(request.user):
        return HttpResponseForbidden(_("You do not have permission to view cycle reports."))

    from django.db.models import Q

    company = get_session_company(request)
    reports = AttendanceCycleReport.objects.select_related("company_id", "created_by")
    if company is not None:
        reports = reports.filter(Q(company_id=company) | Q(company_id__isnull=True))
    reports = reports.order_by("-period_end", "-id")[:24]
    start, end = cycle_range_for()
    return render(
        request,
        "attendance/cycle_report/list.html",
        {
            "reports": reports,
            "current_start": start,
            "current_end": end,
        },
    )


@login_required
def attendance_cycle_report_download(request, pk=None):
    if not _can_manage_cycle_reports(request.user):
        return HttpResponseForbidden(
            _("You do not have permission to download cycle reports.")
        )

    company = get_session_company(request)
    if pk:
        report = get_object_or_404(AttendanceCycleReport, pk=pk)
    else:
        qs = AttendanceCycleReport.objects.filter(file__isnull=False).exclude(file="")
        if company is not None:
            scoped = qs.filter(company_id=company).order_by("-period_end", "-id").first()
            report = scoped or qs.filter(company_id__isnull=True).order_by(
                "-period_end", "-id"
            ).first()
        else:
            report = qs.order_by("-period_end", "-id").first()
        if report is None:
            messages.info(
                request,
                _("No cycle report is ready yet. Generate one for the current period."),
            )
            return redirect(reverse("attendance-cycle-report-list"))

    if not report.file:
        raise Http404(_("Report file not found."))

    return FileResponse(
        report.file.open("rb"),
        as_attachment=True,
        filename=report.file.name.rsplit("/", 1)[-1],
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@login_required
@permission_required("attendance.view_workrecords")
def attendance_cycle_report_generate(request):
    """Manual generate (+ optional email) for HR / admin."""
    if request.method != "POST":
        return redirect(reverse("attendance-cycle-report-list"))

    company = get_session_company(request)
    send_mail = request.POST.get("send_mail") == "1"
    force = request.POST.get("force") == "1"
    employee = getattr(request.user, "employee_get", None)

    try:
        report = generate_cycle_report(
            company=company, force=force, created_by=employee
        )
        messages.success(
            request,
            _("Cycle report ready for %(start)s → %(end)s.")
            % {
                "start": report.period_start.strftime("%d %b %Y"),
                "end": report.period_end.strftime("%d %b %Y"),
            },
        )
        if send_mail:
            ok, detail = email_cycle_report(report)
            if ok:
                messages.success(request, _("Cycle report emailed to HR."))
            else:
                messages.warning(
                    request, _("Report saved, but email was not sent: %s") % detail
                )
    except Exception as exc:
        messages.error(request, _("Could not generate cycle report: %s") % exc)

    return redirect(reverse("attendance-cycle-report-list"))
