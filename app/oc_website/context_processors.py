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


# 4:3 stills from each show, in a folder named after its slug, for the
# sidebar.
STILLS_DIR = Path(__file__).parent / "static/img/stills"


def _archive_pick() -> dict[str, Any] | None:
    """A finished show and one of its stills, picked at random on every
    page view; a show with stills when there is any."""
    finished = Project.objects.filter(
        is_visible=True, status=ProjectStatus.FINISHED.value
    )
    stills = {path.name for path in STILLS_DIR.iterdir() if path.is_dir()}
    project = finished.filter(slug__in=stills).order_by("?").first()
    if project:
        still = random.choice(
            sorted((STILLS_DIR / project.slug).glob("*.webp"))
        )
        return dict(
            project=project,
            still=f"img/stills/{project.slug}/{still.name}",
        )
    project = finished.order_by("?").first()
    return dict(project=project, still=None) if project else None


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
    if choice == "random":
        choice = random.choice(list(MASCOTS))
    return dict(mascot=MASCOTS.get(choice, MASCOTS["chin"]))
