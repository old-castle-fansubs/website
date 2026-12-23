from datetime import UTC, datetime, timedelta

import pytest
from django.contrib.auth.models import User
from django.contrib.contenttypes.models import ContentType
from django.test import Client
from django.utils import timezone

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
from oc_website.views import _spread

PAST = datetime(2021, 12, 1, tzinfo=UTC)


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
    ProjectExternalLink.objects.create(project=project, url="https://anidb.net/anime/1")
    release = ProjectRelease.objects.create(project=project, release_date=PAST)
    ProjectReleaseLink.objects.create(release=release, url="magnet:?xt=urn:btih:" + "ab" * 20)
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
    FeaturedImage.objects.create(feature_date=PAST, image="featured_images/shot.jpg")
    anidb_entry = AniDBEntry.objects.create(anidb_id=1, title="Glass Mask", episodes=23, start_date=PAST)
    anime_request = AnimeRequest.objects.create(request_date=PAST, anidb_entry=anidb_entry)
    Comment.objects.create(comment_date=PAST, text="Guest book *comment*", author="someone")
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
        "/takedowns/",
        "/news/",
        "/news/?page=2",
        "/projects/",
        "/project/glass-mask/",
        "/featured_images/",
        "/admin/login/",
    ],
)
def test_page_renders(content: dict[str, int], client: Client, url: str) -> None:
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
    client.force_login(User.objects.create(username="admin", is_staff=True, is_superuser=True))
    return client


@pytest.mark.django_db
@pytest.mark.parametrize("url", STAFF_URLS)
def test_staff_page_renders_for_staff(content: dict[str, int], staff_client: Client, url: str) -> None:
    response = staff_client.get(url.format(**content))
    assert response.status_code == 200


@pytest.mark.django_db
@pytest.mark.parametrize("url", STAFF_URLS)
def test_staff_page_is_hidden_from_others(content: dict[str, int], client: Client, url: str) -> None:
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
def test_home_welcomes_back(client: Client) -> None:
    response = client.get("/")
    assert b"We're back!" in response.content
    assert b"Latest releases" not in response.content


@pytest.mark.django_db
def test_releases_list_the_projects(content: dict[str, int], client: Client) -> None:
    response = client.get("/projects/")
    assert b"/project/glass-mask/" in response.content


@pytest.mark.django_db
def test_news_has_its_own_page(content: dict[str, int], client: Client) -> None:
    response = client.get("/news/")
    assert b"Hello" in response.content
    assert b"First" in response.content


@pytest.mark.django_db
def test_missing_news_is_404(client: Client) -> None:
    assert client.get("/news/999/").status_code == 404


@pytest.mark.django_db
def test_project_shows_its_screenshots(content: dict[str, int], client: Client) -> None:
    project = Project.objects.get()
    assert b"Screenshots" not in client.get("/project/glass-mask/").content
    ProjectScreenshot.objects.create(project=project, image="projects/screenshots/glass-mask-0.webp")
    response = client.get("/project/glass-mask/")
    assert b"Screenshots" in response.content
    assert b"/uploads/projects/screenshots/glass-mask-0.webp" in response.content


@pytest.mark.django_db
def test_finished_project_prefers_complete_batch_over_newer_partial_release(
    content: dict[str, int], client: Client
) -> None:
    project = Project.objects.get()
    project.status = "finished"
    project.save()
    batch = ProjectRelease.objects.create(project=project, release_date=PAST + timedelta(days=1))
    partial = ProjectRelease.objects.create(project=project, release_date=PAST + timedelta(days=2))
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
    assert [release.pk for release in response.context["releases"]] == [batch.pk]
    # Every torrent of the show is listed, the batch first and in bold.
    assert response.context["torrents"][0].pk == batch.pk
    assert b"<tr class='batch'>" in response.content
    assert b"id='sidebar-left'" not in response.content


@pytest.mark.django_db
def test_finished_project_without_batch_keeps_individual_downloads(content: dict[str, int], client: Client) -> None:
    project = Project.objects.get()
    project.status = "finished"
    project.save()
    release = ProjectRelease.objects.create(project=project, release_date=PAST + timedelta(days=1))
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
def test_takedown_hides_downloads_and_info_hash(content: dict[str, int], client: Client) -> None:
    Project.objects.update(takedown_request="Rights holder")
    response = client.get("/project/glass-mask/")
    assert b"Rights holder" in response.content
    assert b"magnet:?" not in response.content
    assert ("ab" * 20).encode() not in response.content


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


@pytest.mark.django_db
def test_missing_page_shows_lost_lily(client: Client) -> None:
    response = client.get("/no-such-page/")
    assert response.status_code == 404
    assert b"img/lily/lost-404.webp" in response.content


@pytest.mark.django_db
def test_project_page_hides_dead_tracker_links(client: Client) -> None:
    project = Project.objects.create(
        title="Show",
        slug="show",
        status="finished",
        synopsis="<p>x</p>",
        big_image="projects/big/show.jpg",
        small_image="projects/small/show.jpg",
    )
    release = ProjectRelease.objects.create(project=project, release_date=datetime(2020, 1, 1, tzinfo=UTC))
    ProjectReleaseLink.objects.create(release=release, url="https://anidex.info/torrent/1")
    ProjectReleaseLink.objects.create(release=release, url="https://nyaa.si/view/1")
    response = client.get("/project/show/")
    assert b"nyaa.si/view/1" in response.content
    assert b"anidex" not in response.content.lower()


@pytest.mark.django_db
def test_releases_page_lists_hidden_singles(client: Client) -> None:
    project = Project.objects.create(
        title="Show",
        slug="show",
        status="finished",
        synopsis="<p>x</p>",
        big_image="projects/big/show.jpg",
        small_image="projects/small/show.jpg",
    )
    single = ProjectRelease.objects.create(
        project=project,
        is_visible=False,
        release_date=datetime(2020, 1, 1, tzinfo=UTC),
    )
    ProjectReleaseLink.objects.create(release=single, url="https://nyaa.si/view/7")
    ProjectReleaseLink.objects.create(release=single, url="https://anidex.info/torrent/7")
    response = client.get("/releases/")
    assert response.status_code == 200
    assert b"nyaa.si/view/7" in response.content
    assert b"anidex" not in response.content.lower()


def test_spread_picks_evenly_up_to_the_limit() -> None:
    assert _spread(list(range(24)), 20)[0] == 0
    assert _spread(list(range(24)), 20)[-1] == 23
    assert len(set(_spread(list(range(24)), 20))) == 20
    assert _spread([1, 2, 3], 20) == [1, 2, 3]


@pytest.mark.django_db
def test_takedowns_lists_each_show(client: Client) -> None:
    for slug, title, holder in (
        ("an1", "Attack No. 1", "TMS"),
        ("an1m1", "Attack No. 1: Movie 1", "TMS"),
        ("x", "X", ""),
    ):
        Project.objects.create(
            title=title,
            slug=slug,
            status="finished",
            takedown_request=holder or None,
            big_image="b.jpg",
            small_image="s.jpg",
        )
    html = client.get("/takedowns/").content.decode()
    assert "<li><a href='/project/an1/'>Attack No. 1</a>, at the request of TMS</li>" in html
    assert "<li><a href='/project/an1m1/'>Attack No. 1: Movie 1</a>, at the request of TMS</li>" in html
    assert "/project/x/" not in html


@pytest.mark.django_db
def test_takedowns_without_any(client: Client) -> None:
    assert "Nothing has been taken down so far." in client.get("/takedowns/").content.decode()


@pytest.mark.django_db
def test_feed_mixes_news_and_releases_newest_first(content: dict[str, int]) -> None:
    news = News.objects.get(pk=content["news"])
    news.content = "<img src='/uploads/news/lily.webp'/>"
    news.save()
    release = ProjectRelease.objects.get()
    release.release_date = PAST + timedelta(days=1)
    release.save()
    News.objects.create(publication_date=datetime(2099, 1, 1, tzinfo=UTC), title="Future", author="dash", content="")

    response = Client().get("/feed/")

    assert response.status_code == 200
    assert response["Content-Type"].startswith("application/atom+xml")
    body = response.content.decode()
    assert body.index("Release: glass-mask-01.mkv") < body.index("<title>Hello</title>")
    assert "http://testserver/uploads/news/lily.webp" in body
    assert "http://testserver/project/glass-mask/" in body
    assert "Future" not in body


@pytest.mark.django_db
def test_feed_leaves_out_hidden_and_linkless_releases(content: dict[str, int]) -> None:
    project = Project.objects.get()
    ProjectRelease.objects.create(project=project, release_date=PAST + timedelta(days=2))
    hidden = ProjectRelease.objects.create(project=project, release_date=PAST + timedelta(days=3), is_visible=False)
    ProjectReleaseLink.objects.create(release=hidden, url="https://nyaa.si/view/1")

    body = Client().get("/feed/").content.decode()

    assert body.count("<entry>") == 2


@pytest.mark.django_db
def test_scheduled_release_stays_hidden_until_its_date(content: dict[str, int], client: Client) -> None:
    project = Project.objects.get(slug="glass-mask")
    later = ProjectRelease.objects.create(project=project, release_date=timezone.now() + timedelta(days=2))
    ProjectReleaseLink.objects.create(release=later, url="magnet:?xt=urn:btih:" + "cd" * 20)
    ProjectReleaseFile.objects.create(release=later, file_name="glass-mask-02.mkv", file_version=1, episode_number=2)

    for url in ["/project/glass-mask/", "/releases/", "/feed/"]:
        response = client.get(url)
        assert response.status_code == 200
        assert b"ab" * 20 in response.content, url
        assert b"cd" * 20 not in response.content, url

    later.release_date = timezone.now() - timedelta(minutes=1)
    later.save()
    assert b"cd" * 20 in client.get("/project/glass-mask/").content


@pytest.mark.django_db
def test_a_show_is_listed_once_its_first_release_is_out(content: dict[str, int], client: Client) -> None:
    show = Project.objects.create(
        title="Mako",
        slug="mako",
        status="active",
        synopsis="A mermaid.",
        big_image="projects/big/mako.jpg",
        small_image="projects/small/mako.jpg",
    )
    first = ProjectRelease.objects.create(project=show, release_date=timezone.now() + timedelta(days=2))
    ProjectReleaseLink.objects.create(release=first, url="magnet:?xt=urn:btih:" + "cd" * 20)

    assert b"/project/mako/" not in client.get("/projects/").content
    assert client.get("/project/mako/").status_code == 200  # its own address works all along

    first.release_date = timezone.now() - timedelta(minutes=1)
    first.save()
    assert b"/project/mako/" in client.get("/projects/").content
