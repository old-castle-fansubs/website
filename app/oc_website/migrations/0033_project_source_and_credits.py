from django.db import migrations, models

SSW = "<a href='https://southwindsubs.wordpress.com/'>South Wind Subs</a>"
BAGLE = "https://en.wikipedia.org/wiki/Bagle_(computer_worm)"

# slug: (source, credits, notes left as prose)
FACTS = {
    "an1": ("Unknown raws", "", ""),
    "an1m": ("Johnny's Blu-ray rips", "", ""),
    "ashita_e_attack": ("R-Raws web-rip encodes", "", ""),
    "corrector_yui": ("R-Raws", "", ""),
    "corrector_yui_2": (
        "R-Raws",
        "",
        "<p>The virus is called “Bugrus” in the original, a blend of “bug” and"
        " “virus”. That sounded too corny, so we went with the name English"
        " Wikipedia uses, Beagle, which happens to be the name of"
        f" <a href='{BAGLE}'>a real computer worm</a>.</p>",
    ),
    "cuore": ("R-Raws", "", ""),
    "fables": ("Moozzi2 Blu-ray rips", "", ""),
    "gensei_shugoshin": ("R-Raws web-rip encodes", "", ""),
    "glass_mask": ("Moozzi2", "Based on Odyssey-Oppai's VHS hardsubs", ""),
    "ichigatsu": ("Unknown raws", "", ""),
    "jeanie": ("R-Raws encodes", "", ""),
    "kyoufu_shinbun": (
        "Our own DVD rip",
        "",
        "<p>The release includes the live-action special.</p>",
    ),
    "lassie": ("Unknown DVD rip", f"Joint release with {SSW}", ""),
    "mhsro": ("Web release", "", ""),
    "noroi_no_one_piece": (
        "R-Raws encodes",
        "First draft of the subtitles by Tougewolf_",
        "",
    ),
    "paris_no_isabelle": (
        "R-Raws DVD encodes",
        "",
        "<p>The old version 1 of episode 1 used karasu's raws, donated by"
        " Johnny.</p>",
    ),
    "radio_city_fantasy": ("PPP-Raw", "", ""),
    "saint_tail": (
        "Johnny's Blu-ray rip",
        "Based on Tokyopop's subtitles",
        "",
    ),
    "sequence": ("Renascent", "", ""),
    "umi_no_yami": ("R-Raws for the OVA, ARR for the special", "", ""),
    "wandering_girl_nell": (
        "ARR encodes",
        f"Joint release with {SSW} from episode 17",
        "",
    ),
    "wandering_sun": ("Our own DVD rip", "", ""),
}


def forwards(apps, schema_editor):
    Project = apps.get_model("oc_website", "Project")
    for project in Project.objects.filter(slug__in=FACTS):
        project.source, project.credits, project.notes = FACTS[project.slug]
        project.save(update_fields=["source", "credits", "notes"])


class Migration(migrations.Migration):
    dependencies = [("oc_website", "0032_project_years_and_ann_links")]

    operations = [
        migrations.AddField(
            model_name="project",
            name="source",
            field=models.CharField(blank=True, max_length=120),
        ),
        migrations.AddField(
            model_name="project",
            name="credits",
            field=models.CharField(blank=True, max_length=300),
        ),
        migrations.RunPython(forwards, migrations.RunPython.noop),
    ]
