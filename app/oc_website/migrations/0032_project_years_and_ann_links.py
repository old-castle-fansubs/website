from django.db import migrations, models

# Air years and Anime News Network entries, checked by hand against ANN.
YEARS = {
    "an1": "1969–1971",
    "an1m": "1970–1971",
    "ashita_e_attack": "1977",
    "corrector_yui": "1999–2000",
    "corrector_yui_2": "2000",
    "cuore": "1981",
    "fables": "1973",
    "gensei_shugoshin": "1988",
    "glass_mask": "1984",
    "ichigatsu": "1991",
    "jeanie": "1979",
    "kyoufu_shinbun": "1991",
    "lassie": "1996",
    "mhsro": "2016–2017",
    "paris_no_isabelle": "1979",
    "radio_city_fantasy": "1984",
    "saint_tail": "1995–1996",
    "sequence": "1992",
    "umi_no_yami": "1989",
    "wandering_girl_nell": "1979–1980",
    "wandering_sun": "1971",
}
ANN = {
    "an1": 1186,
    "ashita_e_attack": 1179,
    "corrector_yui": 1282,
    "corrector_yui_2": 1282,
    "cuore": 1055,
    "fables": 432,
    "gensei_shugoshin": 7118,
    "glass_mask": 1503,
    "ichigatsu": 2703,
    "jeanie": 1860,
    "kyoufu_shinbun": 7307,
    "lassie": 1697,
    "mhsro": 18446,
    "paris_no_isabelle": 4725,
    "radio_city_fantasy": 893,
    "saint_tail": 307,
    "sequence": 2715,
    "umi_no_yami": 2723,
    "wandering_girl_nell": 1726,
}
ANN_URL = "https://www.animenewsnetwork.com/encyclopedia/anime.php?id={}"


def forwards(apps, schema_editor):
    Project = apps.get_model("oc_website", "Project")
    Link = apps.get_model("oc_website", "ProjectExternalLink")
    for project in Project.objects.all():
        project.years = YEARS.get(project.slug, "")
        project.save(update_fields=["years"])
        if project.slug in ANN:
            Link.objects.get_or_create(
                project=project, url=ANN_URL.format(ANN[project.slug])
            )


def backwards(apps, schema_editor):
    Link = apps.get_model("oc_website", "ProjectExternalLink")
    Link.objects.filter(url__contains="animenewsnetwork.com").delete()


class Migration(migrations.Migration):
    dependencies = [("oc_website", "0031_file_duration")]

    operations = [
        migrations.AddField(
            model_name="project",
            name="years",
            field=models.CharField(blank=True, max_length=20),
        ),
        migrations.RunPython(forwards, backwards),
    ]
