from django.db import migrations


def rebrand_global_tours(apps, schema_editor):
    database = schema_editor.connection.alias
    tour_model = apps.get_model("horilla_tour", "Tour")
    step_model = apps.get_model("horilla_tour", "TourStep")

    for model, queryset in (
        (
            tour_model,
            tour_model._base_manager.using(database).filter(company_id__isnull=True),
        ),
        (
            step_model,
            step_model._base_manager.using(database).filter(
                tour__company_id__isnull=True
            ),
        ),
    ):
        for item in queryset.iterator():
            changed_fields = []
            for field in ("title", "description"):
                value = getattr(item, field, None)
                if value and "Horilla" in value:
                    setattr(item, field, value.replace("Horilla", "Timetraix"))
                    changed_fields.append(field)
            if changed_fields:
                item.save(using=database, update_fields=changed_fields)


class Migration(migrations.Migration):
    dependencies = [
        ("horilla_tour", "0088_alter_tour_is_active_alter_tourprogress_is_active_and_more"),
    ]

    operations = [
        migrations.RunPython(rebrand_global_tours, migrations.RunPython.noop),
    ]
