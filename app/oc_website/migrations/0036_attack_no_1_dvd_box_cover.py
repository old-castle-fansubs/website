from django.db import migrations

# The series gets its DVD-BOX 1 art under a new name, so no cache keeps
# serving the old cover.


def forwards(apps, schema_editor):
    Project = apps.get_model("oc_website", "Project")
    Project.objects.filter(slug="an1").update(
        big_image="projects/big/an1-dvdbox.jpg",
        small_image="projects/small/an1-dvdbox.jpg",
    )


def backwards(apps, schema_editor):
    Project = apps.get_model("oc_website", "Project")
    Project.objects.filter(slug="an1").update(
        big_image="projects/big/an1-big.jpg",
        small_image="projects/small/an1-small.jpg",
    )


class Migration(migrations.Migration):
    dependencies = [("oc_website", "0035_split_attack_no_1_movies")]

    operations = [migrations.RunPython(forwards, backwards)]
