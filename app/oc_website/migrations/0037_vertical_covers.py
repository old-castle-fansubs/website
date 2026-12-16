from django.db import migrations

# Square and landscape covers swapped for vertical key art, under new
# file names so no cache keeps serving the old ones.
SLUGS = [
    "fables",
    "ichigatsu",
    "kyoufu_shinbun",
    "sequence",
    "ashita_e_attack",
]


def forwards(apps, schema_editor):
    Project = apps.get_model("oc_website", "Project")
    for slug in SLUGS:
        Project.objects.filter(slug=slug).update(
            big_image=f"projects/big/{slug}-cover.jpg",
            small_image=f"projects/small/{slug}-cover.jpg",
        )


class Migration(migrations.Migration):
    dependencies = [("oc_website", "0036_attack_no_1_dvd_box_cover")]

    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
