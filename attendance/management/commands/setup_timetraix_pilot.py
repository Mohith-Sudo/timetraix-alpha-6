"""
One-shot Alpha pilot setup for the whole team.

  python manage.py setup_timetraix_pilot

- HR/Admin username HR / password Q12345678#
- 6 project team employees, password Alpha@2026# (login = email)
- Fixed shift 09:00-18:00 with 30-min grace (late after 09:30)
- HR alerts to hr@viproveinfotech.in
- Company branding Alpha (no Horilla label)
"""

from django.core.management.base import BaseCommand

from attendance.timetraix_pilot import (
    ADMIN_PASSWORD,
    ADMIN_USERNAME,
    DUMMY_PASSWORD,
    HR_ALERT_EMAIL,
    HR_PASSWORD,
    HR_USERNAME,
    setup_timetraix_pilot,
)


class Command(BaseCommand):
    help = "Setup Alpha pilot admin, dummies, grace, HR alerts, and branding."

    def handle(self, *args, **options):
        result = setup_timetraix_pilot()
        self.stdout.write(self.style.SUCCESS("Alpha pilot setup complete."))
        self.stdout.write("")
        self.stdout.write("=== ADMIN login (full access) ===")
        self.stdout.write(f"  Username : {ADMIN_USERNAME}")
        self.stdout.write(f"  Password : {ADMIN_PASSWORD}")
        self.stdout.write("")
        self.stdout.write("=== HR login (HR access) ===")
        self.stdout.write(f"  Username : {HR_USERNAME}")
        self.stdout.write(f"  Password : {HR_PASSWORD}")
        self.stdout.write("")
        self.stdout.write(f"=== HR alert inbox ===")
        self.stdout.write(f"  {HR_ALERT_EMAIL}")
        self.stdout.write(f"  configured: {result['alerts']['recipients']}")
        self.stdout.write("")
        self.stdout.write(
            f"=== Team employees (password for ALL: {DUMMY_PASSWORD}) ==="
        )
        for row in result["employees"]:
            flag = "NEW" if row["created"] else "UPD"
            self.stdout.write(
                f"  [{flag}] {row['badge']}  {row['name']:<16}  "
                f"login={row['email']}  pass={row['password']}"
            )
        self.stdout.write("")
        self.stdout.write(
            "Shift: Alpha Standard 09:00-18:00 | Grace 30 min "
            "(late after 09:30) | Early-out before 18:00 | "
            "Missed logout after 18:00"
        )
        self.stdout.write(
            f"Branding HQ: {result['branding'].get('hq')} | "
            f"grace_id={result['policy'].get('grace_id')}"
        )
