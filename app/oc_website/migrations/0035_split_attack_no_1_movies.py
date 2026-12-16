from django.db import migrations

# The four Attack No. 1 films get a page each; the old shared page
# (an1m) is hidden and redirects to the first film.
FILMS = [
    {
        "slug": "an1m1",
        "title": "Attack No. 1: Movie 1",
        "years": "1970",
        "file": "Movie 1",
        "mal": 9163,
        "anidb": 7642,
        "tagline": "Kozue Ayuhara's first steps toward Japan's national team.",
        "synopsis": (
            "<p>Kozue Ayuhara has one dream: to play volleyball for Japan."
            " The first of four films cut from the TV series follows her and"
            " her school team from their first practices to their first real"
            " matches.</p>"
        ),
    },
    {
        "slug": "an1m2",
        "title": "Attack No. 1: Namida no Kaiten Receive",
        "years": "1970",
        "file": "Movie 2",
        "mal": 9165,
        "anidb": 7643,
        "tagline": "Kozue and Midori against a rival's rolling receive.",
        "synopsis": (
            "<p>Kozue's team sets its sights on the national title, and she"
            " and Midori have to find a way past a rival school's rolling"
            " receive.</p>"
        ),
    },
    {
        "slug": "an1m3",
        "title": "Attack No. 1: Namida no Sekai Senshuken",
        "years": "1970",
        "file": "Movie 3",
        "mal": 9166,
        "anidb": 7644,
        "tagline": "Japan's junior team at the World Championships in New York.",
        "synopsis": (
            "<p>Kozue and Midori are picked for Japan's junior team. Under"
            " coach Inokuma they train hard and fly to New York for the World"
            " Junior Championships, where the Soviet team waits in the"
            " final.</p>"
        ),
    },
    {
        "slug": "an1m4",
        "title": "Attack No. 1: Namida no Fushichō",
        "years": "1971",
        "file": "Movie 4",
        "mal": 9164,
        "anidb": 7645,
        "tagline": "The last film: a final against Tenryū High.",
        "synopsis": (
            "<p>The last of the four films. Kozue's high school team fights"
            " its way to a final against Tenryū High.</p>"
        ),
    },
]


def forwards(apps, schema_editor):
    Project = apps.get_model("oc_website", "Project")
    Link = apps.get_model("oc_website", "ProjectExternalLink")
    Release = apps.get_model("oc_website", "ProjectRelease")
    try:
        old = Project.objects.get(slug="an1m")
    except Project.DoesNotExist:
        return
    for film in FILMS:
        project = Project.objects.create(
            title=film["title"],
            slug=film["slug"],
            status=old.status,
            synopsis=film["synopsis"],
            tagline=film["tagline"],
            years=film["years"],
            source="Johnny's Blu-ray rip",
            credits=old.credits,
            notes="",
            takedown_request=old.takedown_request,
            is_visible=True,
            big_image=f"projects/big/{film['slug']}.jpg",
            small_image=f"projects/small/{film['slug']}.jpg",
        )
        Link.objects.create(
            project=project,
            url=f"https://myanimelist.net/anime/{film['mal']}",
        )
        Link.objects.create(
            project=project, url=f"https://anidb.net/anime/{film['anidb']}"
        )
        Release.objects.filter(
            project=old, files__file_name__contains=f"- {film['file']} "
        ).update(project=project)
    old.is_visible = False
    old.save(update_fields=["is_visible"])


def backwards(apps, schema_editor):
    Project = apps.get_model("oc_website", "Project")
    Release = apps.get_model("oc_website", "ProjectRelease")
    old = Project.objects.get(slug="an1m")
    films = Project.objects.filter(slug__in=[film["slug"] for film in FILMS])
    Release.objects.filter(project__in=films).update(project=old)
    films.delete()
    old.is_visible = True
    old.save(update_fields=["is_visible"])


class Migration(migrations.Migration):
    dependencies = [("oc_website", "0034_mal_links")]

    operations = [migrations.RunPython(forwards, backwards)]
