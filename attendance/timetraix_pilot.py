"""
Alpha pilot setup helpers: admin, dummy employees, HR alerts, branding.
"""

from __future__ import annotations

from datetime import date

# Two permanent logins:
#   admin -> full access (superuser)
#   HR    -> everything HR needs, but no system-level controls
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "Admin@Alpha#2026"
ADMIN_EMAIL = "admin@viproveinfotech.in"
ADMIN_LEGACY_USERNAMES = ("11",)

HR_USERNAME = "HR"
HR_PASSWORD = "Q12345678#"
HR_EMAIL = "hr@viproveinfotech.in"
HR_GROUP_NAME = "Alpha HR"
# Existing role groups whose permissions are merged into the HR group.
HR_SOURCE_GROUPS = (
    "HR Manager",
    "Attendance Manager",
    "Leave Manager",
    "Recruiter",
    "Performance Manager",
    "Asset Manager",
    "Helpdesk Agent",
)
# System-level models HR may view but not add / change / delete.
HR_READ_ONLY_MODELS = (
    ("base", "company"),
    ("base", "companygroupassignment"),
    ("base", "companylanguagesetting"),
    ("base", "dynamicemailconfiguration"),
)

# Shared password for team employee login
DUMMY_PASSWORD = "Alpha@2026#"

# All attendance alerts go here (login/logout/late/early/missed)
HR_ALERT_EMAIL = "hr@viproveinfotech.in"

# Viprove project team employees
PILOT_EMPLOYEES = [
    ("VIP001", "Usha", "Jagadish", "training@viproveinfotech.in"),
    ("VIP003", "Akshatha", "M", "akshatha.003@gmail.com"),
    ("VIP004", "Anitha", "", "anitaasb2003@gmail.com"),
    ("VIP009", "Mohith", "M L", "mohithmanu69@gmail.com"),
    ("VIP005", "Prince", "", "princesherawat7@gmail.com"),
    ("VIP006", "Sushma", "M K", "mksushma41@gmail.com"),
    ("VIP007", "Vinayak", "M", "vinayakmm09@gmail.com"),
    ("VIP008", "Yallappa", "Gouda", "kirandsang@gmail.com"),
]


def _ensure_employee_profile(user, first, last, email, phone, like=None):
    """Horilla pages expect every login to own an Employee profile."""
    from employee.models import Employee, EmployeeWorkInformation

    emp = Employee.objects.filter(employee_user_id=user).first()
    if emp is None:
        emp = Employee(
            employee_user_id=user,
            employee_first_name=first,
            employee_last_name=last,
            email=email,
            phone=phone,
        )
        emp.save()
    else:
        emp.employee_first_name = first
        emp.employee_last_name = last
        emp.email = email
        emp.save(
            update_fields=["employee_first_name", "employee_last_name", "email"]
        )
    if not EmployeeWorkInformation.objects.filter(employee_id=emp).exists():
        src = (
            EmployeeWorkInformation.objects.filter(employee_id=like).first()
            if like is not None
            else EmployeeWorkInformation.objects.first()
        )
        info = EmployeeWorkInformation(employee_id=emp)
        if src is not None:
            info.company_id = src.company_id
        info.save()
    return emp


def _assign_group_everywhere(user, group_names, exclusive=False):
    """
    Give `user` the named groups in every company.

    COMPANY_SCOPED_PERMISSIONS is on, so a plain user.groups entry grants
    nothing: the CompanyScopedBackend reads CompanyGroupAssignment rows.
    The plain M2M is kept in sync (the model's own convention).
    """
    from base.models import Company, CompanyGroupAssignment
    from django.contrib.auth.models import Group

    groups = list(Group.objects.filter(name__in=group_names))
    if exclusive:
        CompanyGroupAssignment.objects.filter(user=user).exclude(
            group__in=groups
        ).delete()
    for company in Company.objects.all():
        for group in groups:
            CompanyGroupAssignment.objects.get_or_create(
                user=user, company=company, group=group
            )
    user.groups.set(groups)
    return len(groups)


def ensure_hr_group():
    """Create / refresh the 'Alpha HR' group from the existing role groups."""
    from django.contrib.auth.models import Group

    perms = {}
    for name in HR_SOURCE_GROUPS:
        group = Group.objects.filter(name=name).first()
        if group is None:
            continue
        for perm in group.permissions.select_related("content_type"):
            perms[perm.pk] = perm
    allowed = []
    for perm in perms.values():
        key = (perm.content_type.app_label, perm.content_type.model)
        if key in HR_READ_ONLY_MODELS and not perm.codename.startswith("view_"):
            continue
        allowed.append(perm)
    group, _ = Group.objects.get_or_create(name=HR_GROUP_NAME)
    group.permissions.set(allowed)
    return {"group": HR_GROUP_NAME, "permissions": len(allowed)}


def ensure_admin_user():
    """Create or reset the full-access Alpha admin account (username admin)."""
    from django.contrib.auth.models import Group
    from horilla_auth.models import HorillaUser

    user = HorillaUser.objects.filter(username=ADMIN_USERNAME).first()
    created = False
    if user is None:
        for legacy in ADMIN_LEGACY_USERNAMES:
            legacy_user = HorillaUser.objects.filter(username=legacy).first()
            if legacy_user is not None:
                user = legacy_user
                break
    if user is None:
        user = HorillaUser(username=ADMIN_USERNAME)
        created = True
    user.username = ADMIN_USERNAME
    user.email = ADMIN_EMAIL
    user.first_name = "Alpha"
    user.last_name = "Admin"
    user.is_staff = True
    user.is_superuser = True
    user.is_active = True
    user.set_password(ADMIN_PASSWORD)
    user.save()
    _assign_group_everywhere(user, ("Admin",))
    hr = HorillaUser.objects.filter(username=HR_USERNAME).first()
    like = getattr(hr, "employee_get", None) if hr is not None else None
    try:
        _ensure_employee_profile(
            user, "Alpha", "Admin", ADMIN_EMAIL, "9000000000", like=like
        )
    except Exception:
        pass
    return {"username": ADMIN_USERNAME, "created": created, "user_id": user.pk}


def ensure_hr_user():
    """Create or reset the HR account: HR-scoped permissions, not a superuser."""
    from horilla_auth.models import HorillaUser

    group_info = ensure_hr_group()
    user = HorillaUser.objects.filter(username=HR_USERNAME).first()
    created = False
    if user is None:
        user = HorillaUser(username=HR_USERNAME)
        created = True
    user.username = HR_USERNAME
    user.email = HR_EMAIL
    user.first_name = "Ramya"
    user.last_name = ""
    user.is_staff = False
    user.is_superuser = False
    user.is_active = True
    user.set_password(HR_PASSWORD)
    user.save()
    user.user_permissions.clear()
    _assign_group_everywhere(user, (HR_GROUP_NAME,), exclusive=True)
    try:
        emp = _ensure_employee_profile(user, "Ramya", "", HR_EMAIL, "9880000002")
        emp.badge_id = "VIP002"
        emp.save(update_fields=["badge_id"])
        from employee.models import Employee, EmployeeWorkInformation
        info = EmployeeWorkInformation.objects.filter(employee_id=emp).first()
        if info:
            usha_mgr = Employee.objects.filter(email="training@viproveinfotech.in").first()
            if usha_mgr:
                info.reporting_manager_id = usha_mgr
                info.save(update_fields=["reporting_manager_id"])
    except Exception:
        pass
    return {
        "username": HR_USERNAME,
        "created": created,
        "user_id": user.pk,
        "permissions": group_info["permissions"],
    }


def ensure_company_branding():
    """Rename any Horilla / placeholder company label to Viprove Infotech."""
    from base.models import Company

    updated = 0
    for company in Company.objects.all():
        name = (company.company or "").strip()
        if not name or name.lower() in {"horilla", "horilla hrms", "testone", "test", "alpha"}:
            company.company = "Viprove Infotech"
            company.save(update_fields=["company"])
            updated += 1
        elif "horilla" in name.lower() or "alpha" in name.lower():
            company.company = name.replace("Horilla", "Viprove Infotech").replace(
                "horilla", "Viprove Infotech"
            ).replace("Alpha", "Viprove Infotech").replace("alpha", "Viprove Infotech")
            company.save(update_fields=["company"])
            updated += 1
    if not Company.objects.exists():
        Company.objects.create(company="Viprove Infotech", hq=True)
        updated += 1
    # Ensure at least one HQ named Viprove Infotech for white-label crumbs.
    hq = Company.objects.filter(hq=True).last() or Company.objects.first()
    if hq and (not hq.company or hq.company != "Viprove Infotech"):
        hq.company = "Viprove Infotech"
        hq.hq = True
        hq.save()
        updated += 1
    elif hq and not hq.hq:
        hq.hq = True
        hq.save(update_fields=["hq"])
    return {"companies_updated": updated, "hq": getattr(hq, "company", None)}


def ensure_hr_alert_recipients(email: str = HR_ALERT_EMAIL):
    """Route all Alpha attendance alerts to the shared HR inbox."""
    from attendance.models import AttendanceAlertSetting
    from attendance.timetraix_shift import TIMETRAIX_MISSED_LOGOUT_DEADLINE

    alert, _ = AttendanceAlertSetting.objects.get_or_create(
        company_id=None,
        defaults={
            "hr_recipient_emails": email,
            "notify_login": True,
            "notify_logout": True,
            "notify_late": True,
            "notify_pending_logout": True,
            "missed_logout_deadline": TIMETRAIX_MISSED_LOGOUT_DEADLINE,
            "is_active": True,
        },
    )
    recipients = {
        part.strip().lower()
        for part in (alert.hr_recipient_emails or "").replace(";", ",").split(",")
        if part.strip() and part.strip().lower() != "akshatha.003@gmail.com"
    }
    recipients.add(email.strip().lower())
    alert.hr_recipient_emails = ", ".join(sorted(recipients))
    alert.notify_login = True
    alert.notify_logout = True
    alert.notify_late = True
    alert.notify_pending_logout = True
    alert.missed_logout_deadline = (
        alert.missed_logout_deadline or TIMETRAIX_MISSED_LOGOUT_DEADLINE
    )
    alert.is_active = True
    alert.save()
    return {"recipients": alert.hr_recipient_emails, "setting_id": alert.pk}


def ensure_pilot_employees(password: str = DUMMY_PASSWORD):
    """
    Create/update 10 Alpha dummy employees.

    Login username = email. Password is the same for every dummy.
    Shift is forced to Alpha Standard. New employees can still be added
    later in the UI (also locked to that shift).
    """
    from attendance.timetraix_shift import ensure_timetraix_shift_policy, get_timetraix_shift
    from base.models import Company, Department, JobPosition
    from employee.models import Employee, EmployeeWorkInformation
    from horilla_auth.models import HorillaUser

    ensure_timetraix_shift_policy(assign_employees=False)
    shift = get_timetraix_shift()
    company = Company.objects.filter(hq=True).last() or Company.objects.first()
    dept, _ = Department.objects.get_or_create(department="Alpha Pilot")
    if company is not None and hasattr(dept, "company_id"):
        try:
            dept.company_id.add(company)
        except Exception:
            pass
    position, _ = JobPosition.objects.get_or_create(
        job_position="Trainee Developer", department_id=dept
    )

    rows = []
    for badge, first, last, email in PILOT_EMPLOYEES:
        emp = Employee.objects.filter(badge_id=badge).first()
        created = False
        if emp is None:
            emp = Employee.objects.filter(email=email).first()
        if emp is None:
            emp = Employee(
                badge_id=badge,
                employee_first_name=first,
                employee_last_name=last,
                email=email,
                phone=f"90000{badge[-3:]}",
                is_active=True,
            )
            emp.save()
            created = True
        else:
            emp.badge_id = badge
            emp.employee_first_name = first
            emp.employee_last_name = last
            emp.email = email
            emp.is_active = True
            emp.save()

        info = EmployeeWorkInformation.objects.filter(employee_id=emp).first()
        if info is None:
            info = EmployeeWorkInformation(employee_id=emp)
        info.department_id = dept
        info.job_position_id = position
        info.email = email
        if company is not None:
            info.company_id = company
        if shift is not None:
            info.shift_id = shift
        # Reporting manager: Usha Jagadish to everyone except Usha Jagadish
        usha_mgr = Employee.objects.filter(email="training@viproveinfotech.in").first()
        if usha_mgr is not None and emp.pk != usha_mgr.pk:
            info.reporting_manager_id = usha_mgr
        else:
            info.reporting_manager_id = None
        if not info.date_joining:
            info.date_joining = date(2026, 1, 1)
        info.save()

        user = getattr(emp, "employee_user_id", None)
        if user is None:
            user = HorillaUser.objects.filter(username=email).first()
            if user is None:
                user = HorillaUser(
                    username=email,
                    email=email,
                    is_staff=False,
                    is_superuser=False,
                    is_active=True,
                )
            emp.employee_user_id = user
        user.username = email
        user.email = email
        user.is_active = True
        user.set_password(password)
        user.save()
        if emp.employee_user_id_id != user.pk:
            emp.employee_user_id = user
            emp.save(update_fields=["employee_user_id"])

        rows.append(
            {
                "badge": badge,
                "name": f"{first} {last}",
                "email": email,
                "password": password,
                "created": created,
            }
        )
    return rows


# Viprove Infotech Corporate Holiday Calendar (28 Sep 2026 - 31 Dec 2027)
# Bengaluru, Karnataka, India. Note: 2027-08-15 combines Independence Day &
# Eid-e-Milad because Holidays has a unique (start_date, end_date, company_id)
# constraint and a 30-character name limit.
VIPROVE_CORPORATE_HOLIDAYS = [
    # 2026 (National Holidays + Sep - Dec Corporate Calendar)
    (date(2026, 1, 26), "Republic Day"),
    (date(2026, 8, 15), "Independence Day"),
    (date(2026, 10, 2), "Gandhi Jayanti"),
    (date(2026, 10, 20), "Mahanavami / Ayudha Pooja"),
    (date(2026, 10, 21), "Vijayadashami"),
    (date(2026, 11, 10), "Balipadyami / Deepavali"),
    (date(2026, 11, 27), "Kanakadasa Jayanti"),
    (date(2026, 12, 25), "Christmas"),
    # 2027 (Jan - Dec)
    (date(2027, 1, 15), "Makara Sankranti"),
    (date(2027, 1, 26), "Republic Day"),
    (date(2027, 3, 6), "Maha Shivaratri"),
    (date(2027, 3, 10), "Id-ul-Fitr / Khutbah-e-Ramzan"),
    (date(2027, 3, 26), "Good Friday"),
    (date(2027, 4, 7), "Ugadi"),
    (date(2027, 4, 14), "Dr. B. R. Ambedkar Jayanti"),
    (date(2027, 4, 19), "Mahavir Jayanti"),
    (date(2027, 5, 1), "May Day"),
    (date(2027, 5, 17), "Bakrid / Id-ul-Zuha"),
    (date(2027, 6, 16), "Last Day of Muharram"),
    (date(2027, 8, 15), "Independence Day / Eid-e-Milad"),
    (date(2027, 9, 4), "Varasiddhi Vinayaka Vrata"),
    (date(2027, 10, 2), "Gandhi Jayanti"),
    (date(2027, 10, 9), "Vijayadashami"),
    (date(2027, 10, 15), "Maharshi Valmiki Jayanti"),
    (date(2027, 10, 29), "Deepavali"),
    (date(2027, 11, 1), "Kannada Rajyotsava"),
    (date(2027, 11, 16), "Kanakadasa Jayanti"),
    (date(2027, 12, 25), "Christmas"),
    # 2028 (National Holidays of India)
    (date(2028, 1, 26), "Republic Day"),
    (date(2028, 8, 15), "Independence Day"),
    (date(2028, 10, 2), "Gandhi Jayanti"),
]


def ensure_viprove_holiday_calendar():
    """Seed Viprove Infotech 2026-2027 holidays and weekly offs (Sundays, 2nd & 4th Saturdays)."""
    from base.models import Company, CompanyLeaves, Holidays

    company = Company.objects.filter(hq=True).first() or Company.objects.first()
    created_holidays = 0
    for h_date, h_name in VIPROVE_CORPORATE_HOLIDAYS:
        obj, created = Holidays.objects.entire().get_or_create(
            start_date=h_date,
            end_date=h_date,
            company_id=company,
            defaults={
                "name": h_name[:30],
                "recurring": False,
                "is_specific": False,
                "is_active": True,
            },
        )
        if not created and obj.name != h_name[:30]:
            obj.name = h_name[:30]
            obj.recurring = False
            obj.is_specific = False
            obj.is_active = True
            obj.save(update_fields=["name", "recurring", "is_specific", "is_active"])
        if created:
            created_holidays += 1

    # Weekly offs: all Saturdays and Sundays
    CompanyLeaves.objects.entire().filter(
        based_on_week_day="5", based_on_week__in=["1", "3"]
    ).delete()
    weekly_offs = [
        (None, "5"),  # Every Saturday
        (None, "6"),  # Every Sunday
    ]
    for week, weekday in weekly_offs:
        leave_obj, _ = CompanyLeaves.objects.entire().get_or_create(
            based_on_week=week,
            based_on_week_day=weekday,
        )
        if company is not None:
            leave_obj.company_id.add(company)

    return {"holidays_total": len(VIPROVE_CORPORATE_HOLIDAYS), "holidays_created": created_holidays}


def setup_timetraix_pilot():
    """Run full pilot setup used by management command."""
    from attendance.timetraix_shift import ensure_timetraix_shift_policy

    branding = ensure_company_branding()
    policy = ensure_timetraix_shift_policy(assign_employees=True)
    hr_login = ensure_hr_user()
    admin = ensure_admin_user()
    alerts = ensure_hr_alert_recipients()
    employees = ensure_pilot_employees()
    holidays = ensure_viprove_holiday_calendar()
    return {
        "branding": branding,
        "policy": policy,
        "admin": admin,
        "hr_login": hr_login,
        "alerts": alerts,
        "employees": employees,
        "holidays": holidays,
    }
