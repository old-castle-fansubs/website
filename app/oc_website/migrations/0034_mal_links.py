from django.db import migrations

# MyAnimeList entries, mapped from each show's AniDB entries with the ARM
# id mapping (arm.haglund.dev).
MAL = {
    "an1": [1550],
    "an1m": [9163, 9165, 9166, 9164],
    "ashita_e_attack": [4339],
    "corrector_yui": [111],
    "corrector_yui_2": [111],
    "cuore": [3835],
    "fables": [4615],
    "gensei_shugoshin": [25363],
    "glass_mask": [506],
    "ichigatsu": [6060],
    "jeanie": [6012],
    "kyoufu_shinbun": [17615],
    "lassie": [3425],
    "mhsro": [31631],
    "noroi_no_one_piece": [41340],
    "paris_no_isabelle": [3879],
    "radio_city_fantasy": [11221],
    "saint_tail": [1567],
    "sequence": [2096],
    "umi_no_yami": [4484],
    "wandering_girl_nell": [3877],
    "wandering_sun": [3819],
}
# Found through the same mapping: ANN lists it as "Nozomi in the Sun".
ANN = {"wandering_sun": 1444}


def forwards(apps, schema_editor):
    Project = apps.get_model("oc_website", "Project")
    Link = apps.get_model("oc_website", "ProjectExternalLink")
    for project in Project.objects.all():
        for mal_id in MAL.get(project.slug, []):
            Link.objects.get_or_create(
                project=project,
                url=f"https://myanimelist.net/anime/{mal_id}",
            )
        if project.slug in ANN:
            Link.objects.get_or_create(
                project=project,
                url="https://www.animenewsnetwork.com/encyclopedia/anime.php"
                f"?id={ANN[project.slug]}",
            )


def backwards(apps, schema_editor):
    Link = apps.get_model("oc_website", "ProjectExternalLink")
    Link.objects.filter(url__contains="myanimelist.net").delete()
    Link.objects.filter(
        url__contains="animenewsnetwork.com", project__slug__in=ANN
    ).delete()


class Migration(migrations.Migration):
    dependencies = [("oc_website", "0033_project_source_and_credits")]

    operations = [migrations.RunPython(forwards, backwards)]
