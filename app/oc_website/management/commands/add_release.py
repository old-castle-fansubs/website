import argparse
import base64
import json
import re
import sys
from datetime import datetime
from typing import Any

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from oc_website.models import (
    Language,
    Project,
    ProjectRelease,
    ProjectReleaseFile,
    ProjectReleaseLink,
)


def get_btihs(urls: list[str]) -> list[str]:
    return [match.group(1).lower() for url in urls if (match := re.search(r"btih:([0-9a-f]{40})", url, flags=re.I))]


def add_release(data: dict[str, Any]) -> tuple[ProjectRelease, bool]:
    """Create the release described by data, or add new links to it.

    Running it again for the same project and release date adds only the
    links the release doesn't have yet, so an upload that failed half way
    can be retried. A torrent the site already has under another release
    is refused, so nothing is released twice.

    A release dated in the future is scheduled: the site shows it from its
    date on, and publish_due posts its torrent to the trackers then.
    """
    try:
        project = Project.objects.get(title=data["project"])
    except Project.DoesNotExist:
        raise CommandError(f'no project titled "{data["project"]}"') from None

    release_date = datetime.fromisoformat(data["release_date"])
    for btih in get_btihs(data["links"]):
        if (
            existing := ProjectRelease.objects.filter(links__url__icontains=f"btih:{btih}")
            .exclude(project=project, release_date=release_date)
            .first()
        ):
            raise CommandError(f"the site already has this torrent: {existing} (#{existing.pk})")

    release, created = ProjectRelease.objects.get_or_create(
        project=project,
        release_date=release_date,
        defaults={"is_visible": True},
    )
    if data.get("torrent") and release.torrent is None:
        release.torrent = base64.b64decode(data["torrent"])
        release.save(update_fields=["torrent"])

    if created:
        for file in data["files"]:
            release_file = ProjectReleaseFile.objects.create(
                release=release,
                file_name=file["file_name"],
                file_version=file["file_version"],
                episode_number=file.get("episode_number"),
                episode_title=file.get("episode_title"),
            )
            release_file.languages.set(Language.objects.get_or_create(name=name)[0] for name in file["languages"])

    known_urls = set(release.links.values_list("url", flat=True))
    for url in data["links"]:
        if url not in known_urls:
            ProjectReleaseLink.objects.create(release=release, url=url)

    # A show's first release brings its page up; a scheduled one leaves
    # that to publish_due, when its time comes.
    if not project.is_visible and release.is_out:
        project.is_visible = True
        project.save()

    return release, created


class Command(BaseCommand):
    help = """Add a release, described by a JSON file (- for stdin):

    {
      "project": "Ai no Gakkou Cuore Monogatari",
      "release_date": "2026-12-14T18:00:00+01:00",
      "links": ["magnet:?xt=urn:btih:...", "https://nyaa.si/view/..."],
      "torrent": "<the .torrent, base64; publish_due posts it>",
      "files": [
        {
          "file_name": "[OldCastle] ... - 01 [14061001].mkv",
          "file_version": 1,
          "episode_number": 1,
          "episode_title": "...",
          "languages": ["en", "pl"]
        }
      ]
    }

The project is looked up by title. Running it again for the same project
and release date only adds the links the release doesn't have yet, and a
torrent the site already has under another release is refused. A release
dated in the future stays hidden until then; with a torrent, publish_due
posts it to the trackers at that time.

With --check nothing is saved: it only reports what it would do.
"""

    def create_parser(self, *args: Any, **kwargs: Any) -> Any:
        parser = super().create_parser(*args, **kwargs)
        parser.formatter_class = argparse.RawTextHelpFormatter
        return parser

    def add_arguments(self, parser: Any) -> None:
        parser.add_argument("path", help="the JSON file, or - for stdin")
        parser.add_argument(
            "--check",
            action="store_true",
            help="validate the release and roll back instead of saving it",
        )

    def handle(self, *_args: Any, **options: Any) -> None:
        if options["path"] == "-":
            data = json.load(sys.stdin)
        else:
            with open(options["path"], encoding="utf-8") as handle:
                data = json.load(handle)

        with transaction.atomic():
            release, created = add_release(data)
            if options["check"]:
                transaction.set_rollback(True)

        verb = "Added" if created else "Updated"
        if options["check"]:
            verb = f"Would have {verb.lower()}"
        self.stdout.write(f"{verb} {release} as #{release.pk}")
