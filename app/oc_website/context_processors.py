import random
from pathlib import Path
from typing import Any, Callable

from django.conf import settings
from django.http import HttpRequest
from django.utils import timezone

from oc_website.models import Project, ProjectRelease
from oc_website.taxonomies import ProjectStatus

LATEST_RELEASE_COUNT = 4

# The header's mascot pictures, by the name settings.MASCOT gives them.
MASCOTS = {
    "chin": dict(
        name="chin", src="img/stone/mascot-chin.webp", width=528, height=460
    ),
    "recline": dict(
        name="recline",
        src="img/stone/mascot-recline.webp",
        width=2172,
        height=724,
    ),
    "sniff": dict(
        name="sniff", src="img/stone/mascot-sniff.webp", width=477, height=460
    ),
}


def _latest_releases() -> list[dict[str, Any]]:
    releases = (
        ProjectRelease.objects.filter(
            is_visible=True,
            project__is_visible=True,
            release_date__lte=timezone.now(),
        )
        .select_related("project")
        .prefetch_related("files")[:LATEST_RELEASE_COUNT]
    )
    return [
        dict(
            project=release.project,
            date=release.release_date,
            episodes=release.episodes,
        )
        for release in releases
    ]


def _status() -> dict[str, int]:
    projects = Project.objects.filter(is_visible=True)
    return dict(
        ongoing=projects.filter(status=ProjectStatus.ACTIVE.value).count(),
        finished=projects.filter(status=ProjectStatus.FINISHED.value).count(),
        releases=ProjectRelease.objects.filter(
            is_visible=True, project__is_visible=True
        ).count(),
    )


# Only explicitly curated, subtitle-free frames belong in the archive CTA.
# ProjectScreenshot remains the gallery of subtitle-bearing release frames.
ARCHIVE_CLEAN_DIR = Path(__file__).parent / "static/img/archive-clean"


def _archive_pick() -> dict[str, Any] | None:
    """Use a curated clean still, falling back to the project's cover art."""
    finished = Project.objects.filter(
        is_visible=True, status=ProjectStatus.FINISHED.value
    )
    clean_by_slug: dict[str, list[Path]] = {}
    if ARCHIVE_CLEAN_DIR.is_dir():
        for folder in ARCHIVE_CLEAN_DIR.iterdir():
            if folder.is_dir():
                images = sorted(
                    path
                    for path in folder.iterdir()
                    if path.suffix.lower()
                    in {".webp", ".png", ".jpg", ".jpeg"}
                )
                if images:
                    clean_by_slug[folder.name] = images
    project = finished.filter(slug__in=clean_by_slug).order_by("?").first()
    if project:
        image = random.choice(clean_by_slug[project.slug])
        return dict(
            project=project,
            still=f"img/archive-clean/{project.slug}/{image.name}",
        )
    project = finished.order_by("?").first()
    return (
        dict(project=project, still_url=project.big_image.url)
        if project
        else None
    )


def sidebar(request: HttpRequest) -> dict[str, Callable[[], Any]]:
    # Callables: templates call them only when they render the sidebar, so
    # pages that don't (the admin) run no queries for it.
    return dict(
        sidebar_archive_pick=_archive_pick,
        sidebar_latest_releases=_latest_releases,
        sidebar_status=_status,
    )


def mascot(request: HttpRequest) -> dict[str, dict[str, Any]]:
    choice = settings.MASCOT
    if settings.DEBUG and request.GET.get("mascot") in MASCOTS:
        choice = request.GET["mascot"]
    if choice == "random":
        choice = random.choice(("chin", "sniff"))
    return dict(mascot=MASCOTS.get(choice, MASCOTS["chin"]))
