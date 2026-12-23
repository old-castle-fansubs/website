import functools
import random
import re
from collections.abc import Callable
from typing import Any

from django.contrib.contenttypes.models import ContentType
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.utils import timezone

from oc_website.media import language_name, media_rows
from oc_website.models import (
    AnimeRequest,
    Comment,
    FeaturedImage,
    News,
    Project,
    ProjectRelease,
)
from oc_website.taxonomies import ProjectStatus

MAX_GUESTBOOK_COMMENTS_PER_PAGE = 10
NEWS_PER_PAGE = 5
MAX_ANIME_REQUESTS_PER_PAGE = 10


def get_page_number(request: HttpRequest) -> int:
    try:
        return int(request.GET.get("page", 1))
    except ValueError:
        return 1


def staff_only(
    view: Callable[..., HttpResponse],
) -> Callable[..., HttpResponse]:
    @functools.wraps(view)
    def wrapper(request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        if not request.user.is_staff:
            raise Http404
        return view(request, *args, **kwargs)

    return wrapper


def view_home(request: HttpRequest) -> HttpResponse:
    # Lily's "We're back!" points at the latest published post.
    latest_news = News.objects.filter(publication_date__lte=timezone.now()).first()
    return render(request, "home.html", context=dict(latest_news=latest_news))


def view_projects(request: HttpRequest) -> HttpResponse:
    # A show is listed once its first release is out; until then only its
    # own address leads to its page, which can be linked to ahead of time.
    projects = (
        Project.objects.filter(is_visible=True, releases__release_date__lte=timezone.now()).distinct().order_by("title")
    )
    return render(
        request,
        "projects.html",
        context=dict(
            project_count=projects.count(),
            ongoing_projects=projects.filter(status=ProjectStatus.ACTIVE.value),
            finished_projects=projects.filter(status=ProjectStatus.FINISHED.value),
        ),
    )


def view_releases(request: HttpRequest) -> HttpResponse:
    """Every torrent we ever put out, singles and batches, newest first."""
    releases = (
        ProjectRelease.objects.out()
        .filter(project__is_visible=True)
        # Drafts left in the admin with nothing to download are not releases.
        .filter(links__isnull=False)
        .distinct()
        .select_related("project")
        .prefetch_related("files", "links")
        .order_by("-release_date")
    )
    return render(request, "releases.html", context=dict(releases=releases))


# The gallery is a 4 x 5 grid at most.
MAX_SCREENSHOTS = 20


def _spread(items: list[Any], limit: int) -> list[Any]:
    """At most limit items, picked evenly from start to end."""
    if len(items) <= limit:
        return items
    step = (len(items) - 1) / (limit - 1)
    return [items[round(k * step)] for k in range(limit)]


# Lily hands over the files in one of these poses, picked anew on each visit.
HANDOVERS = [
    ("mouth", "Lily carrying a VHS tape in her teeth"),
    ("peek", "Lily peeking over a VHS tape"),
    ("salute", "Lily saluting, a VHS tape under her arm"),
    ("toss", "Lily tossing a VHS tape"),
]

# Pages that were split up keep their old address.
PROJECT_REDIRECTS = {"an1m": "an1m1"}


def view_project(request: HttpRequest, slug: str) -> HttpResponse:
    if slug in PROJECT_REDIRECTS:
        return redirect("project", slug=PROJECT_REDIRECTS[slug], permanent=True)
    try:
        project = Project.objects.get(slug=slug)
    except Project.DoesNotExist as exc:
        raise Http404("Project does not exist") from exc

    releases = list(project.releases.out().filter(is_visible=True).prefetch_related("files", "links"))
    batch = _complete_batch(project, releases)
    shown = [batch] if batch else releases
    languages = project.languages
    for release in shown:
        files = list(release.files.all())
        release.info_rows = media_rows(release.media_info, len(files))
    return render(
        request,
        "project.html",
        context=dict(
            project=project,
            elsewhere=_elsewhere(project),
            screenshots=_spread(list(project.screenshots.all()), MAX_SCREENSHOTS),
            # One release (the batch, or a lone one) sits beside the cover.
            top=shown[0] if len(shown) == 1 else None,
            releases=shown,
            batch_release=batch,
            torrents=_torrents(project, batch),
            languages=[(code, language_name(code)) for code in languages],
            handover=random.choice(HANDOVERS),
        ),
    )


def _torrents(project: Project, batch: ProjectRelease | None) -> list[ProjectRelease]:
    """Every torrent of the show: the batch first, then the rest in order.

    With a batch, each of its files gets the single-episode torrent it
    first came out in (as file.single), and only torrents that match no
    file are returned after the batch.
    """
    releases = list(
        project.releases.out()
        .filter(links__isnull=False)
        .distinct()
        .prefetch_related("files", "links")
        .order_by("release_date")
    )
    if batch is None:
        return releases
    # Releases come oldest first, so a later version of an episode (a v2
    # put out on its own) replaces the earlier one here.
    by_episode, by_crc = {}, {}
    for release in releases:
        files = list(release.files.all())
        if release.pk == batch.pk or len(files) != 1:
            continue
        if files[0].episode_number is not None:
            by_episode.setdefault(files[0].episode_number, []).append(release)
        if crc := _crc(files[0].file_name):
            by_crc.setdefault(crc, []).append(release)
    matched = set()
    for file in batch.files.all():
        singles = by_episode.get(file.episode_number) or by_crc.get(_crc(file.file_name), [])
        file.single = singles[-1] if singles else None
        matched.update(release.pk for release in singles)
    return [batch] + [r for r in releases if r.pk != batch.pk and r.pk not in matched]


def _crc(file_name: str) -> str | None:
    """The CRC32 in a release name's last brackets, e.g. [14061001]."""
    match = re.search(r"\[([0-9A-Fa-f]{8})\][^\[]*$", file_name)
    return match.group(1).upper() if match else None


ELSEWHERE = (
    ("animenewsnetwork.com", "ANN"),
    ("myanimelist.net", "MAL"),
    ("anidb.net", "AniDB"),
)


def _elsewhere(project: Project) -> list[tuple[str, list[str]]]:
    """The show's pages on other sites, in a fixed order: ANN, MAL, AniDB.

    A show made of several entries (the Attack No. 1 movies) keeps them all.
    """
    links = []
    for host, label in ELSEWHERE:
        urls = [link.url for link in project.links.all() if host in link.url]
        if urls:
            links.append((label, urls))
    return links


def _complete_batch(project: Project, releases: list[ProjectRelease]) -> ProjectRelease | None:
    """Use a complete visible release; never mistake a partial batch for it."""
    if project.status != ProjectStatus.FINISHED.value or not releases:
        return None
    if len(releases) == 1:
        return releases[0]
    episodes_by_release = [
        {file.episode_number for file in release.files.all() if file.episode_number is not None} for release in releases
    ]
    all_episodes = set().union(*episodes_by_release)
    if not all_episodes:
        return None
    return next(
        (release for release, episodes in zip(releases, episodes_by_release, strict=True) if episodes == all_episodes),
        None,
    )


def view_about(request: HttpRequest) -> HttpResponse:
    return render(request, "about.html")


def view_takedowns(request: HttpRequest) -> HttpResponse:
    # Shows whose downloads came down at a rights holder's request.
    takedowns = (
        Project.objects.filter(is_visible=True, takedown_request__gt="")
        .only("title", "slug", "takedown_request")
        .order_by("title")
    )
    return render(request, "takedowns.html", context={"takedowns": takedowns})


def view_news(request: HttpRequest, news_id: int | None = None) -> HttpResponse:
    news = News.objects.filter(publication_date__lte=timezone.now())
    if news_id:
        news_entries = news.filter(pk=news_id)
        if not news_entries:
            raise Http404("News does not exist")
        return render(
            request,
            "news.html",
            context=dict(news_entries=news_entries, single=True),
        )
    page = Paginator(news, NEWS_PER_PAGE).get_page(get_page_number(request))
    return render(
        request,
        "news.html",
        context=dict(news_entries=page.object_list, page=page, single=False),
    )


def view_featured_images(request: HttpRequest) -> HttpResponse:
    return render(
        request,
        "featured.html",
        context=dict(featured_images=FeaturedImage.objects.filter(feature_date__lte=timezone.now())),
    )


@staff_only
def view_anime_requests(request: HttpRequest) -> HttpResponse:
    anime_requests = AnimeRequest.objects.with_counts().filter(
        Q(request_date__lte=timezone.now()) | Q(request_date__isnull=True),
    )
    if search_text := request.GET.get("search_text"):
        filter_arg = (
            Q(anidb_entry__title__icontains=search_text)
            | Q(anidb_entry__type__icontains=search_text)
            | Q(anidb_entry__synopsis__icontains=search_text)
        )
        try:
            filter_arg |= Q(anidb_id=int(search_text))
        except ValueError:
            pass
        anime_requests = anime_requests.filter(filter_arg)
    if sort_style := request.GET.get("sort"):
        order_mapping = {
            "title": "anidb_entry__title",
            "episodes": "anidb_entry__episodes",
            "type": "anidb_entry__type",
            "request_date": "request_date",
            "start_date": "anidb_entry__start_date",
            "comment_count": "comment_count",
        }
        order_mapping.update({f"-{key}": f"-{value}" for key, value in order_mapping.items()})
        anime_requests = anime_requests.order_by(order_mapping.get(sort_style, "-request_date"))
    paginator = Paginator(anime_requests, MAX_ANIME_REQUESTS_PER_PAGE)
    return render(
        request,
        "requests.html",
        context=dict(
            search_text=search_text,
            sort_style=sort_style,
            page=paginator.page(get_page_number(request)),
        ),
    )


@staff_only
def view_anime_request(request: HttpRequest, request_id: int) -> HttpResponse:
    try:
        anime_request = AnimeRequest.objects.with_counts().get(pk=request_id)
    except AnimeRequest.DoesNotExist as exc:
        raise Http404("Anime request does not exist") from exc
    return render(
        request,
        "request.html",
        context=dict(
            anime_request=anime_request,
            comments=Comment.objects.filter(
                parent_comment_id=None,
                content_type=ContentType.objects.get(
                    model=anime_request._meta.model_name  # pylint: disable=protected-access
                ),
                object_id=anime_request.id,
            ),
        ),
    )


@staff_only
def view_guest_book(request: HttpRequest) -> HttpResponse:
    all_comment_count = Comment.objects.filter(content_type=None).count()
    paginator = Paginator(
        Comment.objects.filter(content_type=None, parent_comment_id=None),
        MAX_GUESTBOOK_COMMENTS_PER_PAGE,
    )
    return render(
        request,
        "guest_book.html",
        context=dict(
            page=paginator.page(get_page_number(request)),
            all_comment_count=all_comment_count,
        ),
    )
