import pytest

PLAIN_STATIC = "django.contrib.staticfiles.storage.StaticFilesStorage"


@pytest.fixture(autouse=True)
def plain_static_storage(settings):
    """Link static files by their plain names: the hashed names need a
    collectstatic run first, which test_collectstatic covers on its own."""
    settings.STORAGES = {
        **settings.STORAGES,
        "staticfiles": {"BACKEND": PLAIN_STATIC},
    }
