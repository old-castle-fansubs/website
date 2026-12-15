from typing import Any, Callable

from django.http import HttpRequest
from django.utils import timezone

from oc_website.models import FeaturedImage, Project, ProjectRelease
from oc_website.taxonomies import ProjectStatus

LATEST_RELEASE_COUNT = 4


def _episodes(release: ProjectRelease) -> str:
    numbers = sorted(
        {
            file.episode_number
            for file in release.files.all()
            if file.episode_number is not None
        }
    )
    if not numbers:
        return ""
    if len(numbers) == 1:
        return f"ep. {numbers[0]}"
    return f"ep. {numbers[0]}–{numbers[-1]}"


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
            episodes=_episodes(release),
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


def _featured_image() -> FeaturedImage | None:
    return FeaturedImage.objects.filter(
        feature_date__lte=timezone.now()
    ).first()


def sidebar(request: HttpRequest) -> dict[str, Callable[[], Any]]:
    # Callables: templates call them only when they render the sidebar, so
    # pages that don't (the admin) run no queries for it.
    return dict(
        sidebar_featured_image=_featured_image,
        sidebar_latest_releases=_latest_releases,
        sidebar_status=_status,
    )
