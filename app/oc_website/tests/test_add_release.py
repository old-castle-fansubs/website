import base64
import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from oc_website.models import Project, ProjectRelease

MAGNET = "magnet:?xt=urn:btih:" + "ab" * 20
NYAA = "https://nyaa.si/view/1"


@pytest.fixture(name="project")
def fixture_project() -> Project:
    return Project.objects.create(
        title="Cuore",
        slug="cuore",
        status="finished",
        synopsis="Heart.",
        is_visible=False,
        big_image="projects/big/cuore.jpg",
        small_image="projects/small/cuore.jpg",
    )


def write_release(tmp_path: Path, links: list[str]) -> Path:
    path = tmp_path / "release.json"
    path.write_text(
        json.dumps(
            {
                "project": "Cuore",
                "release_date": "2026-12-14T18:00:00+01:00",
                "links": links,
                "files": [
                    {
                        "file_name": "[OldCastle] Cuore - 01 [14061001].mkv",
                        "file_version": 1,
                        "episode_number": 1,
                        "episode_title": "The new school",
                        "languages": ["en", "pl"],
                    },
                    {
                        "file_name": "[OldCastle] Cuore - 02 [B3901002].mkv",
                        "file_version": 1,
                        "episode_number": 2,
                        "episode_title": None,
                        "languages": ["en"],
                    },
                ],
            }
        )
    )
    return path


@pytest.mark.django_db
def test_add_release(project: Project, tmp_path: Path) -> None:
    call_command("add_release", str(write_release(tmp_path, [MAGNET])))

    release = ProjectRelease.objects.get()
    assert release.project == project
    assert release.is_visible
    assert release.release_date == datetime(2026, 12, 14, 17, tzinfo=UTC)
    assert release.btih == "ab" * 20
    files = list(release.files.all())
    assert [file.episode_number for file in files] == [1, 2]
    assert files[0].episode_title == "The new school"
    assert sorted(files[0].languages.values_list("name", flat=True)) == [
        "en",
        "pl",
    ]
    project.refresh_from_db()
    assert project.is_visible


@pytest.mark.django_db
def test_add_release_again_adds_only_new_links(project: Project, tmp_path: Path) -> None:
    call_command("add_release", str(write_release(tmp_path, [MAGNET])))
    call_command("add_release", str(write_release(tmp_path, [MAGNET, NYAA])))

    release = ProjectRelease.objects.get()
    assert set(release.links.values_list("url", flat=True)) == {
        MAGNET,
        NYAA,
    }
    assert release.files.count() == 2


@pytest.mark.django_db
def test_add_release_unknown_project(tmp_path: Path) -> None:
    with pytest.raises(CommandError, match="no project titled"):
        call_command("add_release", str(write_release(tmp_path, [])))


@pytest.mark.django_db
def test_add_release_check_saves_nothing(project: Project, tmp_path: Path) -> None:
    call_command("add_release", str(write_release(tmp_path, [MAGNET])), "--check")

    assert not ProjectRelease.objects.exists()
    project.refresh_from_db()
    assert not project.is_visible


@pytest.mark.django_db
def test_add_release_refuses_a_known_torrent(project: Project, tmp_path: Path) -> None:
    call_command("add_release", str(write_release(tmp_path, [MAGNET])))
    path = write_release(tmp_path, [MAGNET.upper().replace("MAGNET", "magnet")])
    data = json.loads(path.read_text())
    data["release_date"] = "2026-12-21T18:00:00+01:00"
    path.write_text(json.dumps(data))

    with pytest.raises(CommandError, match="already has this torrent"):
        call_command("add_release", str(path), "--check")
    assert ProjectRelease.objects.count() == 1


@pytest.mark.django_db
def test_add_release_new_torrent_for_the_same_project(project: Project, tmp_path: Path) -> None:
    call_command("add_release", str(write_release(tmp_path, [MAGNET])))
    path = write_release(tmp_path, ["magnet:?xt=urn:btih:" + "cd" * 20])
    data = json.loads(path.read_text())
    data["release_date"] = "2026-12-21T18:00:00+01:00"
    path.write_text(json.dumps(data))

    call_command("add_release", str(path))
    assert ProjectRelease.objects.count() == 2


def schedule(path: Path, release_date: str, torrent: bytes | None = None) -> Path:
    data = json.loads(path.read_text())
    data["release_date"] = release_date
    if torrent is not None:
        data["torrent"] = base64.b64encode(torrent).decode()
    path.write_text(json.dumps(data))
    return path


@pytest.mark.django_db
def test_add_release_keeps_the_torrent(project: Project, tmp_path: Path) -> None:
    path = schedule(write_release(tmp_path, [MAGNET]), "2026-12-14T18:00:00+01:00", b"d8:announce")

    call_command("add_release", str(path))

    assert bytes(ProjectRelease.objects.get().torrent) == b"d8:announce"


@pytest.mark.django_db
def test_add_release_scheduled_leaves_the_show_hidden(project: Project, tmp_path: Path) -> None:
    path = schedule(write_release(tmp_path, [MAGNET]), "2099-12-25T19:00:00+01:00", b"d8:announce")

    call_command("add_release", str(path))

    release = ProjectRelease.objects.get()
    assert not release.is_out
    project.refresh_from_db()
    assert not project.is_visible
