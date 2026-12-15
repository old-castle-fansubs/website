from django.db import migrations

TAGLINES = {
    "cuore": (
        "A Turin schoolboy, a stern new teacher, and a year of lessons in "
        "kindness."
    ),
    "ashita_e_attack": (
        "A scrappy high-school volleyball team sets its sights on the "
        "national title."
    ),
    "an1": "Kozue fights her way to the top of girls' volleyball.",
    "an1m": "The Attack No. 1 story, retold as recap movies.",
    "corrector_yui": (
        "A computer-illiterate schoolgirl must save the network that runs "
        "the world."
    ),
    "corrector_yui_2": (
        "Yui and the Correctors face a new virus and a secretive rival "
        "Corrector."
    ),
    "fables": (
        "A young woodchuck makes his home in the Green Forest among friends "
        "and foes."
    ),
    "lassie": "A boy and his clever collie in an English coal-mining town.",
    "gensei_shugoshin": (
        "A broke family of guardian deities exorcises demons for a living."
    ),
    "glass_mask": "Plain, stubborn Maya will give anything to act.",
    "kyoufu_shinbun": "Every morning, Rei gets a newspaper that foretells death.",
    "ichigatsu": "A troubled young woman falls for the man next door.",
    "jeanie": (
        "In Civil War Virginia, Jeanie waits for a sweetheart who comes back "
        "a Northerner."
    ),
    "mhsro": (
        "In a hidden village, young Riders raise monsters instead of "
        "hunting them."
    ),
    "noroi_no_one_piece": (
        "Three schoolgirls receive a beautiful dress, and a curse with it."
    ),
    "paris_no_isabelle": (
        "When Paris falls, fifteen-year-old Isabelle becomes a secret agent."
    ),
    "radio_city_fantasy": (
        "A meeting in a Shinjuku underpass opens the way to a fairyland of "
        "spring."
    ),
    "saint_tail": (
        "By night, schoolgirl Meimi is the thief who steals back what was "
        "stolen."
    ),
    "sequence": "A boy with no memory meets a girl from his own future.",
    "umi_no_yami": (
        "Twin sisters, one boy, and a bacterium that wakes terrible psychic "
        "powers."
    ),
    "wandering_girl_nell": (
        "Fleeing a debt, Nell and her grandfather search Britain for her "
        "mother."
    ),
    "wandering_sun": (
        "Two girls swapped at birth, one rich and one poor, both dreaming "
        "of singing."
    ),
}


def fill(apps, _schema_editor) -> None:
    Project = apps.get_model("oc_website", "Project")
    for slug, tagline in TAGLINES.items():
        Project.objects.filter(slug=slug, tagline="").update(tagline=tagline)


def clear(apps, _schema_editor) -> None:
    Project = apps.get_model("oc_website", "Project")
    for slug, tagline in TAGLINES.items():
        Project.objects.filter(slug=slug, tagline=tagline).update(tagline="")


class Migration(migrations.Migration):
    dependencies = [
        ("oc_website", "0026_project_tagline"),
    ]

    operations = [
        migrations.RunPython(fill, clear),
    ]
