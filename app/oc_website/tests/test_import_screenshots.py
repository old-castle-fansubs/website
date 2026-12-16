import re
from pathlib import Path
from typing import Any

import pytest
from django.core.management import call_command

from oc_website.models import Project


@pytest.fixture(name="project")
def fixture_project() -> Project:
    return Project.objects.create(
        title="Glass Mask",
        slug="glass_mask",
        status="finished",
        synopsis="An actress.",
        big_image="projects/big/glass-mask.jpg",
        small_image="projects/small/glass-mask.jpg",
    )


@pytest.mark.django_db
def test_import_replaces_screenshots_in_name_order(
    project: Project, tmp_path: Path, settings: Any
) -> None:
    settings.MEDIA_ROOT = tmp_path / "media"
    shots = tmp_path / "shots"
    (shots / "glass_mask").mkdir(parents=True)
    (shots / "nobody").mkdir()
    for name in ("2.webp", "1.webp", "notes.txt"):
        (shots / "glass_mask" / name).write_bytes(name.encode())

    call_command("import_screenshots", str(shots))
    call_command("import_screenshots", str(shots))

    images = [shot.image for shot in project.screenshots.all()]
    assert [image.read() for image in images] == [b"1.webp", b"2.webp"]
    # Names carry the order and a hash of the content, e.g. glass_mask-0-<8 hex>.
    assert [
        re.sub(r"-[0-9a-f]{8}\.webp$", ".webp", image.name) for image in images
    ] == [
        "projects/screenshots/glass_mask-0.webp",
        "projects/screenshots/glass_mask-1.webp",
    ]
    assert all(re.search(r"-[0-9a-f]{8}\.webp$", image.name) for image in images)
