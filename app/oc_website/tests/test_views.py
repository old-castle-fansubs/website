from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from django.contrib.auth.models import User
from django.contrib.contenttypes.models import ContentType
from django.test import Client

from oc_website.models import (
    AniDBEntry,
    AnimeRequest,
    Comment,
    FeaturedImage,
    Language,
    News,
    Project,
    ProjectExternalLink,
    ProjectRelease,
    ProjectReleaseFile,
    ProjectReleaseLink,
    ProjectScreenshot,
)

PAST = datetime(2021, 12, 1, tzinfo=timezone.utc)


@pytest.fixture(name="content")
def fixture_content() -> dict[str, int]:
    project = Project.objects.create(
        title="Glass Mask",
        slug="glass-mask",
        status="active",
        synopsis="An *actress*.",
        big_image="projects/big/glass-mask.jpg",
        small_image="projects/small/glass-mask.jpg",
    )
    ProjectExternalLink.objects.create(
        project=project, url="https://anidb.net/anime/1"
    )
    release = ProjectRelease.objects.create(project=project, release_date=PAST)
    ProjectReleaseLink.objects.create(
        release=release, url="magnet:?xt=urn:btih:" + "ab" * 20
    )
    release_file = ProjectReleaseFile.objects.create(
        release=release,
        file_name="glass-mask-01.mkv",
        file_version=1,
        episode_number=1,
        episode_title="The girl",
    )
    release_file.languages.add(Language.objects.create(name="eng"))
    news = News.objects.create(
        publication_date=PAST,
        title="Hello",
        author="dash",
        content="First **news**.",
    )
    FeaturedImage.objects.create(
        feature_date=PAST, image="featured_images/shot.jpg"
    )
    anidb_entry = AniDBEntry.objects.create(
        anidb_id=1, title="Glass Mask", episodes=23, start_date=PAST
    )
    anime_request = AnimeRequest.objects.create(
        request_date=PAST, anidb_entry=anidb_entry
    )
    Comment.objects.create(
        comment_date=PAST, text="Guest book *comment*", author="someone"
    )
    Comment.objects.create(
        content_type=ContentType.objects.get_for_model(AnimeRequest),
        object_id=anime_request.pk,
        comment_date=PAST,
        text="Please!",
        author="someone",
    )
    return {"news": news.pk, "anime_request": anime_request.pk}


@pytest.mark.django_db
@pytest.mark.parametrize(
    "url",
    [
        "/",
        "/?page=2",
        "/news/{news}/",
        "/about/",
        "/projects/",
        "/project/glass-mask/",
        "/featured_images/",
        "/admin/login/",
    ],
)
def test_page_renders(
    content: dict[str, int], client: Client, url: str
) -> None:
    response = client.get(url.format(**content))
    assert response.status_code == 200


STAFF_URLS = [
    "/anime_requests/",
    "/anime_requests/?search_text=glass&sort=title",
    "/anime_request/{anime_request}/",
    "/guest_book/",
]


@pytest.fixture(name="staff_client")
def fixture_staff_client(client: Client) -> Client:
    client.force_login(
        User.objects.create(username="admin", is_staff=True, is_superuser=True)
    )
    return client


@pytest.mark.django_db
@pytest.mark.parametrize("url", STAFF_URLS)
def test_staff_page_renders_for_staff(
    content: dict[str, int], staff_client: Client, url: str
) -> None:
    response = staff_client.get(url.format(**content))
    assert response.status_code == 200


@pytest.mark.django_db
@pytest.mark.parametrize("url", STAFF_URLS)
def test_staff_page_is_hidden_from_others(
    content: dict[str, int], client: Client, url: str
) -> None:
    response = client.get(url.format(**content))
    assert response.status_code == 404


@pytest.mark.django_db
def test_staff_tabs(staff_client: Client) -> None:
    assert b"Guest book" not in Client().get("/").content
    assert b"Guest book" in staff_client.get("/").content


@pytest.mark.django_db
@pytest.mark.parametrize(
    "model",
    [
        "anidbentry",
        "animerequest",
        "comment",
        "featuredimage",
        "language",
        "news",
        "project",
        "projectrelease",
    ],
)
def test_admin_list_renders(
    content: dict[str, int],  # pylint: disable=unused-argument
    staff_client: Client,
    model: str,
) -> None:
    response = staff_client.get(f"/admin/oc_website/{model}/")
    assert response.status_code == 200


@pytest.mark.django_db
def test_news_list_redirects_home(client: Client) -> None:
    response = client.get("/news/?page=2")
    assert response.status_code == 302
    assert response["Location"] == "/?page=2"


@pytest.mark.django_db
def test_home_lists_news_and_sidebar(
    content: dict[str, int], client: Client
) -> None:
    response = client.get("/")
    assert b"Hello" in response.content
    assert b"Latest releases" in response.content
    assert b"ep. 1" in response.content


@pytest.mark.django_db
def test_missing_news_is_404(client: Client) -> None:
    assert client.get("/news/999/").status_code == 404


@pytest.mark.django_db
def test_empty_site_has_no_archive_pick(client: Client) -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert b"From the archive" not in response.content


@pytest.mark.django_db
def test_archive_pick_shows_a_finished_project(
    content: dict[str, int], client: Client
) -> None:
    Project.objects.update(status="finished")
    response = client.get("/")
    assert b"From the archive" in response.content
    assert b"/project/glass-mask/" in response.content


@pytest.mark.django_db
def test_archive_pick_shows_the_tagline_whole(
    content: dict[str, int], client: Client
) -> None:
    Project.objects.update(status="finished", tagline="Maya wants to act.")
    response = client.get("/")
    assert b"Maya wants to act." in response.content
    assert b"An actress" not in response.content


@pytest.mark.django_db
def test_archive_uses_only_curated_clean_stills(
    content: dict[str, int], client: Client, tmp_path: Path
) -> None:
    project = Project.objects.get()
    project.status = "finished"
    project.save()
    folder = tmp_path / project.slug
    folder.mkdir()
    (folder / "clean.webp").write_bytes(b"curated clean frame")
    ProjectScreenshot.objects.create(
        project=project, image="projects/screenshots/subtitled-release.webp"
    )
    with patch("oc_website.context_processors.ARCHIVE_CLEAN_DIR", tmp_path):
        response = client.get("/")
    assert b"img/archive-clean/glass-mask/clean.webp" in response.content
    assert b"subtitled-release.webp" not in response.content


@pytest.mark.django_db
def test_archive_falls_back_to_cover_while_project_keeps_subtitled_frames(
    content: dict[str, int], client: Client, tmp_path: Path
) -> None:
    project = Project.objects.get()
    project.status = "finished"
    project.save()
    ProjectScreenshot.objects.create(
        project=project, image="projects/screenshots/subtitled-release.webp"
    )
    with patch("oc_website.context_processors.ARCHIVE_CLEAN_DIR", tmp_path):
        response = client.get("/")
    assert b"/uploads/projects/big/glass-mask.jpg" in response.content
    assert b"subtitled-release.webp" not in response.content
    assert (
        b"subtitled-release.webp" in client.get("/project/glass-mask/").content
    )


@pytest.mark.django_db
def test_status_mentions_hiatus_only_without_ongoing_projects(
    content: dict[str, int], client: Client
) -> None:
    assert b"indefinite hiatus" not in client.get("/").content
    Project.objects.update(status="finished")
    assert b"indefinite hiatus" in client.get("/").content


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("choice", "picture"),
    [
        ("chin", b"img/stone/mascot-chin.webp"),
        ("sniff", b"img/stone/mascot-sniff.webp"),
        ("nonsense", b"img/stone/mascot-chin.webp"),
    ],
)
def test_header_mascot_follows_setting(
    client: Client, settings: Any, choice: str, picture: bytes
) -> None:
    settings.MASCOT = choice
    response = client.get("/")
    assert picture in response.content


@pytest.mark.django_db
def test_random_mascot_is_one_of_them(client: Client, settings: Any) -> None:
    settings.MASCOT = "random"
    content = client.get("/").content
    assert b"mascot-chin" in content or b"mascot-sniff" in content


@pytest.mark.django_db
def test_project_shows_its_screenshots(
    content: dict[str, int], client: Client
) -> None:
    project = Project.objects.get()
    assert b"Screenshots" not in client.get("/project/glass-mask/").content
    ProjectScreenshot.objects.create(
        project=project, image="projects/screenshots/glass-mask-0.webp"
    )
    response = client.get("/project/glass-mask/")
    assert b"Screenshots" in response.content
    assert (
        b"/uploads/projects/screenshots/glass-mask-0.webp" in response.content
    )


@pytest.mark.django_db
def test_finished_project_prefers_complete_batch_over_newer_partial_release(
    content: dict[str, int], client: Client
) -> None:
    project = Project.objects.get()
    project.status = "finished"
    project.save()
    batch = ProjectRelease.objects.create(
        project=project, release_date=PAST + timedelta(days=1)
    )
    partial = ProjectRelease.objects.create(
        project=project, release_date=PAST + timedelta(days=2)
    )
    hidden = ProjectRelease.objects.create(
        project=project,
        release_date=PAST + timedelta(days=3),
        is_visible=False,
    )
    for release, numbers in (
        (batch, (1, 2, 3)),
        (partial, (1, 2)),
        (hidden, (4,)),
    ):
        for number in numbers:
            ProjectReleaseFile.objects.create(
                release=release,
                file_name=f"{release.pk}-{number}.mkv",
                file_version=1,
                episode_number=number,
            )
    response = client.get("/project/glass-mask/")
    assert [release.pk for release in response.context["releases"]] == [
        batch.pk
    ]
    assert b"glass-mask-01.mkv" not in response.content
    assert b"id='sidebar-left'" not in response.content


@pytest.mark.django_db
def test_finished_project_without_batch_keeps_individual_downloads(
    content: dict[str, int], client: Client
) -> None:
    project = Project.objects.get()
    project.status = "finished"
    project.save()
    release = ProjectRelease.objects.create(
        project=project, release_date=PAST + timedelta(days=1)
    )
    ProjectReleaseFile.objects.create(
        release=release,
        file_name="episode-2.mkv",
        file_version=1,
        episode_number=2,
    )
    response = client.get("/project/glass-mask/")
    assert response.context["batch_release"] is None
    assert len(response.context["releases"]) == 2
    assert b"glass-mask-01.mkv" in response.content
    assert b"episode-2.mkv" in response.content


@pytest.mark.django_db
def test_takedown_hides_downloads_and_info_hash(
    content: dict[str, int], client: Client
) -> None:
    Project.objects.update(takedown_request="Rights holder")
    response = client.get("/project/glass-mask/")
    assert b"Rights holder" in response.content
    assert b"magnet:?" not in response.content
    assert ("ab" * 20).encode() not in response.content


@pytest.mark.django_db
def test_catalogue_has_no_sidebar(
    content: dict[str, int], client: Client
) -> None:
    response = client.get("/projects/")
    assert b"id='sidebar-left'" not in response.content
    assert b"id='sidebar-right'" not in response.content
    assert b"Glass Mask" in response.content


@pytest.mark.parametrize(
    ("url", "label"),
    [
        ("magnet:?xt=urn:btih:" + "ab" * 20, "Magnet"),
        ("https://nyaa.si/view/123", "Nyaa.si"),
        ("https://nyaa.net/view/123", "Nyaa.net"),
        ("https://anidex.info/torrent/123", "AniDex"),
        ("https://example.com/nyaa.si", "example.com"),
    ],
)
def test_release_links_have_readable_labels(url: str, label: str) -> None:
    assert ProjectReleaseLink(url=url).label == label
