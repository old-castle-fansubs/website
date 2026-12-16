from django.db import migrations

# Nell's cover: the full key art from the original TV poster, cut above
# its broadcast ad strip, in place of a tight crop of the same art.


def forwards(apps, schema_editor):
    Project = apps.get_model("oc_website", "Project")
    Project.objects.filter(slug="wandering_girl_nell").update(
        big_image="projects/big/wandering_girl_nell-cover.jpg",
        small_image="projects/small/wandering_girl_nell-cover.jpg",
    )


class Migration(migrations.Migration):
    dependencies = [("oc_website", "0037_vertical_covers")]

    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
