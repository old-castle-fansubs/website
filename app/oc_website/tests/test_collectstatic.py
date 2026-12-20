from django.core.management import call_command
from django.templatetags.static import static

MANIFEST_STATIC = "django.contrib.staticfiles.storage.ManifestStaticFilesStorage"


def test_collectstatic_hashes_every_file(settings, tmp_path):
    """The deploy's collectstatic succeeds (every url() in the CSS points at
    a file) and links go to content-hashed names."""
    settings.STATIC_ROOT = tmp_path
    settings.STORAGES = {
        **settings.STORAGES,
        "staticfiles": {"BACKEND": MANIFEST_STATIC},
    }
    call_command("collectstatic", interactive=False, verbosity=0)

    url = static("style.css")
    assert url.startswith("/static/style.")
    assert url != "/static/style.css"
    assert (tmp_path / url.removeprefix("/static/")).exists()
