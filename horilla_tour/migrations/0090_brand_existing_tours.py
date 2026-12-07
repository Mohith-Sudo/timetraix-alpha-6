import re

from django.db import migrations


_HORILLA = re.compile("horilla", re.IGNORECASE)


def rebrand_tours(apps, schema_editor):
    database = schema_editor.connection.alias
    tour_model = apps.get_model("horilla_tour", "Tour")
    step_model = apps.get_model("horilla_tour", "TourStep")

    for model in (tour_model, step_model):
        queryset = model._base_manager.using(database).all()
        for item in queryset.iterator():
            changed_fields = []
            for field in ("title", "description"):
                value = getattr(item, field, None)
                if value:
                    branded = _HORILLA.sub("Timetraix", value)
                    if branded != value:
                        setattr(item, field, branded)
                        changed_fields.append(field)
            if changed_fields:
                item.save(using=database, update_fields=changed_fields)

    step_model._base_manager.using(database).filter(
        tour__slug="getting-started", sequence=1
    ).update(title="Welcome to Timetraix 👋")


class Migration(migrations.Migration):
    dependencies = [
        ("horilla_tour", "0089_rebrand_default_tours"),
    ]

    operations = [
        migrations.RunPython(rebrand_tours, migrations.RunPython.noop),
    ]
