import json
from datetime import timedelta
from typing import Any

import pytest
import requests
from django.core.management import call_command
from django.core.management.base import CommandError
from django.utils import timezone

from oc_website import nyaa
from oc_website.models import Project, ProjectRelease, ProjectReleaseFile, ProjectReleaseLink

NAME = "[OldCastle] Mako - 01 [B550B6C6]"
MAGNET = f"magnet:?xt=urn:btih:{'ab' * 20}&dn={NAME}.mkv"


@pytest.fixture(name="project")
def fixture_project() -> Project:
    return Project.objects.create(
        title="Mako",
        slug="mako",
        status="active",
        synopsis="A mermaid.",
        is_visible=False,
        big_image="projects/big/mako.jpg",
        small_image="projects/small/mako.jpg",
    )


def make_release(project: Project, when: timedelta, torrent: bytes | None = b"d8:announce") -> ProjectRelease:
    release = ProjectRelease.objects.create(project=project, release_date=timezone.now() + when, torrent=torrent)
    ProjectReleaseLink.objects.create(release=release, url=MAGNET)
    ProjectReleaseFile.objects.create(release=release, file_name=f"{NAME}.mkv", file_version=1, episode_number=1)
    return release


class FakeNyaa:
    """Stands in for requests.post; answers like nyaa.si's upload API."""

    def __init__(self, answer: dict[str, Any] | Exception) -> None:
        self.answer = answer
        self.posts: list[dict[str, Any]] = []

    def __call__(self, url: str, **kwargs: Any) -> Any:
        self.posts.append({"url": url, **kwargs})
        if isinstance(self.answer, Exception):
            raise self.answer
        answer = self.answer

        class Response:
            def raise_for_status(self) -> None:
                pass

            def json(self) -> dict[str, Any]:
                return answer

        return Response()


@pytest.fixture(name="post")
def fixture_post(monkeypatch: pytest.MonkeyPatch) -> FakeNyaa:
    monkeypatch.setenv("NYAA_SI_USER", "oldcastle")
    monkeypatch.setenv("NYAA_SI_PASS", "secret")
    fake = FakeNyaa({"url": "https://nyaa.si/view/42"})
    monkeypatch.setattr(nyaa.requests, "post", fake)
    return fake


@pytest.mark.django_db
def test_posts_a_due_release_once(project: Project, post: FakeNyaa) -> None:
    release = make_release(project, -timedelta(minutes=1))

    call_command("publish_due")
    call_command("publish_due")

    assert len(post.posts) == 1
    sent = post.posts[0]
    assert sent["url"] == nyaa.UPLOAD_URL
    assert sent["auth"] == ("oldcastle", "secret")
    assert sent["files"]["torrent"] == (f"{NAME}.torrent", b"d8:announce")
    data = json.loads(sent["data"]["torrent_data"])
    assert data["name"] == NAME
    assert data["category"] == nyaa.CATEGORY
    assert data["complete"] is False
    assert release.is_on_nyaa
    assert "https://nyaa.si/view/42" in release.links.values_list("url", flat=True)


@pytest.mark.django_db
def test_brings_up_the_show_page(project: Project, post: FakeNyaa) -> None:
    make_release(project, -timedelta(minutes=1))

    call_command("publish_due")

    project.refresh_from_db()
    assert project.is_visible


@pytest.mark.django_db
def test_leaves_a_scheduled_release_alone(project: Project, post: FakeNyaa) -> None:
    make_release(project, timedelta(hours=2))

    call_command("publish_due")

    assert post.posts == []
    project.refresh_from_db()
    assert not project.is_visible


@pytest.mark.django_db
def test_leaves_releases_without_a_torrent_alone(project: Project, post: FakeNyaa) -> None:
    make_release(project, -timedelta(minutes=1), torrent=None)

    call_command("publish_due")

    assert post.posts == []


@pytest.mark.django_db
def test_gives_up_on_a_release_days_old(project: Project, post: FakeNyaa) -> None:
    make_release(project, -timedelta(days=4))

    call_command("publish_due")

    assert post.posts == []


@pytest.mark.django_db
@pytest.mark.parametrize(
    "answer",
    [requests.ConnectionError("nyaa.si is down"), {"errors": {"torrent": ["bad"]}}],
)
def test_a_failed_post_is_tried_again(project: Project, post: FakeNyaa, answer: Any) -> None:
    release = make_release(project, -timedelta(minutes=1))
    post.answer = answer

    with pytest.raises(CommandError, match="not posted"):
        call_command("publish_due")
    assert not release.is_on_nyaa

    post.answer = {"url": "https://nyaa.si/view/43"}
    call_command("publish_due")
    assert release.is_on_nyaa


@pytest.mark.django_db
def test_dry_run_posts_nothing(project: Project, post: FakeNyaa, capsys: pytest.CaptureFixture[str]) -> None:
    make_release(project, -timedelta(minutes=1))

    call_command("publish_due", "--dry-run")

    assert post.posts == []
    assert f"due: {NAME}" in capsys.readouterr().out


@pytest.mark.django_db
def test_a_batch_is_complete(project: Project, post: FakeNyaa) -> None:
    release = make_release(project, -timedelta(minutes=1))
    ProjectReleaseFile.objects.create(release=release, file_name="[OldCastle] Mako - 02.mkv", file_version=1)

    call_command("publish_due")

    assert json.loads(post.posts[0]["data"]["torrent_data"])["complete"] is True
