"""
26th → 25th attendance cycle Excel for HR.

Builds a day-by-day calendar workbook for the pay-cycle ending on the 25th,
stores it for in-app download, and emails HR / admins automatically.
"""

from __future__ import annotations

import io
import logging
import os
from collections import defaultdict
from datetime import date, timedelta

import pandas as pd
from django.conf import settings
from django.core.files.base import ContentFile
from django.core.mail import EmailMessage
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _
from xlsxwriter.utility import xl_range

from attendance.methods.utils import monthly_leave_days
from attendance.models import AttendanceAlertSetting, AttendanceCycleReport, WorkRecords
from attendance.timetraix_notify import parse_recipients
from attendance.timetraix_shift import TIMETRAIX_HR_EMAIL
from base.backends import ConfiguredEmailBackend
from base.models import Company, Holidays
from employee.models import Employee
from payroll.models.payroll_batch import PayPeriodSettings

logger = logging.getLogger(__name__)

CYCLE_START_DAY = 26
STATUS_LABELS = {
    "FDP": "Present",
    "HDP": "Half Day",
    "ABS": "Absent",
    "HD": "Holiday / Weekly Off",
    "CONF": "Conflict",
    "DFT": "Draft / No punch",
}


def cycle_range_for(on_date: date | None = None) -> tuple[date, date]:
    """Pay cycle containing ``on_date`` with start day 26 (26th → 25th)."""
    on_date = on_date or timezone.localdate()
    return PayPeriodSettings(cycle_start_day=CYCLE_START_DAY).period_for(on_date)


def is_cycle_end_day(on_date: date | None = None) -> bool:
    on_date = on_date or timezone.localdate()
    _start, end = cycle_range_for(on_date)
    return on_date == end


def resolve_hr_recipients(company: Company | None = None) -> list[str]:
    """Unique HR + admin inboxes for cycle delivery."""
    found: list[str] = []

    def _add(raw):
        for address in parse_recipients(raw):
            lower = address.lower()
            if lower not in {a.lower() for a in found}:
                found.append(address)

    qs = AttendanceAlertSetting.objects.filter(is_active=True)
    if company is not None:
        company_rows = list(qs.filter(company_id=company))
        if company_rows:
            for row in company_rows:
                _add(row.hr_recipient_emails)
        else:
            for row in qs.filter(company_id__isnull=True):
                _add(row.hr_recipient_emails)
    else:
        for row in qs:
            _add(row.hr_recipient_emails)

    _add(TIMETRAIX_HR_EMAIL)

    try:
        from django.contrib.auth import get_user_model

        User = get_user_model()
        for email in (
            User.objects.filter(is_superuser=True, is_active=True)
            .exclude(email__isnull=True)
            .exclude(email="")
            .values_list("email", flat=True)
        ):
            _add(email)
    except Exception:
        logger.exception("Could not load superuser emails for cycle report")

    return found


def _date_columns(start: date, end: date) -> list[date]:
    days = []
    cur = start
    while cur <= end:
        days.append(cur)
        cur += timedelta(days=1)
    return days


def _active_employees(company: Company | None = None):
    qs = Employee.objects.filter(is_active=True).select_related("employee_work_info")
    if company is not None:
        qs = qs.filter(employee_work_info__company_id=company)
    return qs.order_by("employee_first_name", "employee_last_name", "id")


def build_cycle_workbook(
    start: date,
    end: date,
    *,
    company: Company | None = None,
    employees=None,
) -> bytes:
    """Return .xlsx bytes for the attendance cycle calendar + summary."""
    employees = list(employees if employees is not None else _active_employees(company))
    days = _date_columns(start, end)
    formatted = [d.strftime("%d-%b") for d in days]

    months = {(d.year, d.month) for d in days}
    specific_dates = set(
        Holidays.objects.filter(
            is_specific=True, start_date__gte=start, start_date__lte=end
        ).values_list("start_date", flat=True)
    )
    leave_dates: set[date] = set()
    for year, month in months:
        leave_dates |= {
            d
            for d in monthly_leave_days(month, year)
            if start <= d <= end and d not in specific_dates
        }

    specific_employee_holidays: dict[int, set[date]] = {}
    for holiday in Holidays.objects.filter(
        is_specific=True, start_date__gte=start, start_date__lte=end
    ).prefetch_related("employees"):
        for emp in holiday.employees.all():
            specific_employee_holidays.setdefault(emp.pk, set()).add(holiday.start_date)

    records = WorkRecords.objects.filter(date__gte=start, date__lte=end)
    if company is not None:
        records = records.filter(employee_id__employee_work_info__company_id=company)
    record_lookup = defaultdict(lambda: "ABS")
    for record in records:
        record_lookup[(record.employee_id_id, record.date)] = record.work_record_type

    today = timezone.localdate()
    data_rows = []
    summary_rows = []
    for employee in employees:
        row = {"Employee": str(employee)}
        counts = {k: 0 for k in STATUS_LABELS}
        emp_specific = specific_employee_holidays.get(employee.pk, set())
        for day, label in zip(days, formatted):
            is_holiday = day in leave_dates or day in emp_specific
            if not is_holiday and day <= today:
                code = record_lookup.get((employee.pk, day), "DFT")
            else:
                code = record_lookup.get((employee.pk, day), "")
                if code == "DFT":
                    code = ""
            row[label] = code or ""
            if code in counts:
                counts[code] += 1
        data_rows.append(row)
        summary_rows.append(
            {
                "Employee": str(employee),
                "Badge": getattr(employee, "badge_id", "") or "",
                "Present (FDP)": counts["FDP"],
                "Half Day (HDP)": counts["HDP"],
                "Absent (ABS)": counts["ABS"],
                "Holiday / Off (HD)": counts["HD"],
                "Conflict (CONF)": counts["CONF"],
                "Draft / No punch (DFT)": counts["DFT"],
            }
        )

    columns = ["Employee"] + formatted
    df = pd.DataFrame(data_rows, columns=columns)
    summary_df = pd.DataFrame(summary_rows)

    company_title = getattr(company, "company", "") if company else "Viprove Infotech"
    company_address = getattr(company, "address", "") if company else ""
    generated_on = timezone.localtime(timezone.now()).strftime("%d/%m/%Y %I:%M:%S %p")
    date_range = f"{start.strftime('%d %b %Y')} TO {end.strftime('%d %b %Y')}"
    DATA_HEADER_ROW = 8

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
        df.to_excel(
            writer, index=False, sheet_name="Attendance Cycle", startrow=DATA_HEADER_ROW
        )
        summary_df.to_excel(writer, index=False, sheet_name="Summary", startrow=3)
        workbook = writer.book
        worksheet = writer.sheets["Attendance Cycle"]
        summary_sheet = writer.sheets["Summary"]

        company_format = workbook.add_format({"bold": True, "font_size": 14})
        meta_format = workbook.add_format({"italic": True, "font_size": 10})
        banner_format = workbook.add_format(
            {"bold": True, "font_size": 11, "bg_color": "#DBEAFE"}
        )
        header_format = workbook.add_format(
            {
                "bold": True,
                "font_color": "#ffffff",
                "bg_color": "#1e3a8a",
                "border": 1,
                "align": "center",
                "valign": "vcenter",
            }
        )
        formats = {
            "ABS": workbook.add_format(
                {"bg_color": "#808080", "font_color": "#ffffff", "align": "center"}
            ),
            "FDP": workbook.add_format(
                {"bg_color": "#38c338", "font_color": "#ffffff", "align": "center"}
            ),
            "HDP": workbook.add_format(
                {"bg_color": "#dfdf52", "font_color": "#000000", "align": "center"}
            ),
            "CONF": workbook.add_format(
                {"bg_color": "#ed4c4c", "font_color": "#ffffff", "align": "center"}
            ),
            "DFT": workbook.add_format(
                {"bg_color": "#a8b1ff", "font_color": "#ffffff", "align": "center"}
            ),
            "HD": workbook.add_format(
                {"bg_color": "#c65d0f", "font_color": "#ffffff", "align": "center"}
            ),
        }

        total_columns = max(len(df.columns), 1)
        worksheet.write(0, 0, company_title or "Alpha", company_format)
        if company_address:
            worksheet.write(1, 0, company_address, meta_format)
        worksheet.merge_range(
            xl_range(3, 0, 3, total_columns - 1),
            _("Attendance cycle calendar (26th → 25th)"),
            banner_format,
        )
        worksheet.write(5, 0, f"{_('Date range')}: {date_range}", meta_format)
        worksheet.write(6, 0, f"{_('Generated on')}: {generated_on}", meta_format)

        for col_idx, col in enumerate(df.columns):
            worksheet.write(DATA_HEADER_ROW, col_idx, col, header_format)

        for row_idx, row in enumerate(
            df.itertuples(index=False), start=DATA_HEADER_ROW + 1
        ):
            for col_idx, cell_value in enumerate(row):
                if cell_value in formats:
                    worksheet.write(row_idx, col_idx, cell_value, formats[cell_value])

        for col_idx, col in enumerate(df.columns):
            content_len = df[col].astype(str).map(len).max() if len(df) else 0
            if pd.isna(content_len):
                content_len = 0
            max_len = max(int(content_len), len(str(col)))
            worksheet.set_column(col_idx, col_idx, min(max_len + 2, 18 if col_idx else 36))

        summary_sheet.write(0, 0, _("Cycle summary"), company_format)
        summary_sheet.write(1, 0, date_range, meta_format)
        for col_idx, col in enumerate(summary_df.columns):
            summary_sheet.write(3, col_idx, col, header_format)
            content_len = (
                summary_df[col].astype(str).map(len).max() if len(summary_df) else 0
            )
            if pd.isna(content_len):
                content_len = 0
            summary_sheet.set_column(
                col_idx, col_idx, min(max(int(content_len), len(str(col))) + 2, 28)
            )

        # Legend
        legend_row = DATA_HEADER_ROW + max(len(df), 1) + 3
        worksheet.write(legend_row, 0, _("Legend"), company_format)
        for offset, (code, label) in enumerate(STATUS_LABELS.items(), start=1):
            worksheet.write(
                legend_row + offset, 0, f"{code} = {label}", formats.get(code, meta_format)
            )

    output.seek(0)
    return output.read()


def _filename_for(start: date, end: date) -> str:
    return f"attendance-cycle-{start.isoformat()}_to_{end.isoformat()}.xlsx"


@transaction.atomic
def generate_cycle_report(
    *,
    on_date: date | None = None,
    company: Company | None = None,
    force: bool = False,
    created_by=None,
) -> AttendanceCycleReport:
    """
    Build and store the cycle Excel for the period containing ``on_date``.

    If a report for the same company + period already exists and ``force`` is
    False, return that row without rebuilding.
    """
    on_date = on_date or timezone.localdate()
    start, end = cycle_range_for(on_date)
    existing = (
        AttendanceCycleReport.objects.select_for_update()
        .filter(company_id=company, period_start=start, period_end=end)
        .order_by("-id")
        .first()
    )
    if existing and not force:
        return existing

    payload = build_cycle_workbook(start, end, company=company)
    filename = _filename_for(start, end)
    report = existing or AttendanceCycleReport(
        company_id=company,
        period_start=start,
        period_end=end,
        cycle_start_day=CYCLE_START_DAY,
        created_by=created_by,
    )
    report.generated_at = timezone.now()
    report.status = AttendanceCycleReport.STATUS_READY
    report.error_detail = ""
    report.file.save(filename, ContentFile(payload), save=False)
    report.save()
    return report


def email_cycle_report(
    report: AttendanceCycleReport, *, recipients: list[str] | None = None
) -> tuple[bool, str]:
    """Attach the stored Excel and email HR/admin recipients."""
    recipients = recipients or resolve_hr_recipients(report.company_id)
    if not recipients:
        detail = "No HR recipients configured"
        report.mark_email_result(False, detail, recipients)
        return False, detail

    if not report.file:
        detail = "Report file missing"
        report.mark_email_result(False, detail, recipients)
        return False, detail

    backend = ConfiguredEmailBackend()
    from_email = getattr(backend, "dynamic_from_email_with_display_name", None) or ""
    if not from_email:
        detail = "Email server not configured"
        report.mark_email_result(False, detail, recipients)
        return False, detail

    subject = _(
        "Attendance cycle report %(start)s → %(end)s"
    ) % {
        "start": report.period_start.strftime("%d %b %Y"),
        "end": report.period_end.strftime("%d %b %Y"),
    }
    body = (
        "Hello HR team,\n\n"
        f"Please find attached the attendance cycle calendar "
        f"({report.period_start.strftime('%d %b %Y')} to "
        f"{report.period_end.strftime('%d %b %Y')}).\n\n"
        "Cycle rule: 26th of previous month through 25th of current month.\n"
        "Sheet 1 = day-by-day status for every active employee.\n"
        "Sheet 2 = present / absent / leave summary.\n\n"
        "You can also download this file anytime from Attendance → Work Records "
        "→ Download cycle report.\n\n"
        "— Alpha / Timetraix"
    )
    message = EmailMessage(
        subject=subject,
        body=body,
        from_email=from_email,
        to=recipients,
        connection=backend,
    )
    report.file.open("rb")
    try:
        message.attach(
            os.path.basename(report.file.name),
            report.file.read(),
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
    finally:
        report.file.close()

    try:
        message.send(fail_silently=False)
    except Exception as exc:
        logger.exception("Cycle report email failed for %s", report.pk)
        detail = str(exc)
        report.mark_email_result(False, detail, recipients)
        return False, detail

    report.mark_email_result(True, "Sent", recipients)
    return True, "Sent"


def run_monthly_cycle_report(*, force: bool = False, on_date: date | None = None) -> dict:
    """
    Scheduler entrypoint.

    On the cycle end day (25th), generate + email one report per company that
    has active employees, plus a global report when companies are mixed / none.
    """
    on_date = on_date or timezone.localdate()
    if not force and not is_cycle_end_day(on_date):
        return {"skipped": True, "reason": "not_cycle_end_day", "date": str(on_date)}

    company_ids = (
        Employee.objects.filter(
            is_active=True, employee_work_info__company_id__isnull=False
        )
        .values_list("employee_work_info__company_id", flat=True)
        .distinct()
    )
    companies = list(Company.objects.filter(id__in=company_ids))
    targets: list[Company | None] = companies or [None]
    # Always include a company=None pack when multiple companies exist so HR
    # can download one combined workbook as well.
    if len(companies) > 1:
        targets.append(None)

    results = []
    for company in targets:
        try:
            report = generate_cycle_report(on_date=on_date, company=company, force=force)
            if report.emailed_at and not force:
                results.append(
                    {
                        "company": getattr(company, "company", None),
                        "report_id": report.pk,
                        "emailed": False,
                        "detail": "already_emailed",
                    }
                )
                continue
            ok, detail = email_cycle_report(report)
            results.append(
                {
                    "company": getattr(company, "company", None),
                    "report_id": report.pk,
                    "emailed": ok,
                    "detail": detail,
                }
            )
        except Exception as exc:
            logger.exception("Cycle report failed for company=%s", company)
            results.append(
                {
                    "company": getattr(company, "company", None),
                    "report_id": None,
                    "emailed": False,
                    "detail": str(exc),
                }
            )
    return {"skipped": False, "date": str(on_date), "results": results}
