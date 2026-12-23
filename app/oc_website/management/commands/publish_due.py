from datetime import timedelta
from typing import Any

import requests
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from oc_website import nyaa
from oc_website.models import ProjectRelease, ProjectReleaseLink

# A release nyaa.si still refuses this long after its date is left to a
# person, rather than tried again every minute for good.
GIVE_UP_AFTER = timedelta(days=3)


def nyaa_name(release: ProjectRelease) -> str:
    """The torrent's name as nyaa.si lists it: no .mkv on a single file."""
    return release.name.removesuffix(".mkv")


class Command(BaseCommand):
    help = """Post the releases whose time has come to nyaa.si.

A release is due once its release date has passed, if it has a torrent
(add_release stores it) and no nyaa.si link yet. Each one is posted, and
the link it gets there is added to the release, so it is posted once. Its
show's page comes up with it, if it was still hidden. A release nyaa.si
turns away is tried again on the next run, for three days.

nebula runs this every minute (oldcastle-publish.timer), as the account in
NYAA_SI_USER and NYAA_SI_PASS. It exits non-zero if a post failed.
"""

    def add_arguments(self, parser: Any) -> None:
        parser.add_argument("-n", "--dry-run", action="store_true", help="print what is due, post nothing")

    def handle(self, *_args: Any, **options: Any) -> None:
        due = (
            ProjectRelease.objects.due()
            .filter(release_date__gte=timezone.now() - GIVE_UP_AFTER)
            .select_related("project")
            .distinct()
            .order_by("release_date")
        )
        failed = []
        for release in due:
            name = nyaa_name(release)
            if options["dry_run"]:
                self.stdout.write(f"due: {name}")
                continue

            project = release.project
            if not project.is_visible:
                project.is_visible = True
                project.save(update_fields=["is_visible"])
                self.stdout.write(f"{project}: page is up")

            try:
                url = nyaa.post(name, bytes(release.torrent), is_batch=release.files.count() > 1)
            except (requests.RequestException, RuntimeError, KeyError) as ex:
                self.stderr.write(f"{name}: {ex}")
                failed.append(name)
                continue
            ProjectReleaseLink.objects.create(release=release, url=url)
            self.stdout.write(f"{name}: {url}")

        if failed:
            raise CommandError(f"not posted: {', '.join(failed)}")
