"""One Atom feed with both news posts and releases, newest first."""

import re
from dataclasses import dataclass
from datetime import datetime

from django.contrib.syndication.views import Feed
from django.http import HttpRequest
from django.template.defaultfilters import filesizeformat
from django.urls import reverse
from django.utils import timezone
from django.utils.feedgenerator import Atom1Feed
from django.utils.html import escape

from oc_website.models import News, ProjectRelease

FEED_SIZE = 30

# src='/uploads/…' and href='/project/…' in a post would point at the
# feed reader's own host; feeds need absolute addresses.
ROOT_RELATIVE = re.compile(r"""((?:src|href)=['"])/(?!/)""")


@dataclass
class Entry:
    title: str
    link: str
    guid: str
    date: datetime
    author: str
    body: str


def _news_entry(request: HttpRequest, news: News) -> Entry:
    link = request.build_absolute_uri(reverse("news", args=[news.id]))
    root = request.build_absolute_uri("/")
    return Entry(
        title=news.title,
        link=link,
        guid=link,
        date=news.publication_date,
        author=news.author,
        body=ROOT_RELATIVE.sub(lambda match: match.group(1) + root, news.content),
    )


def _release_entry(request: HttpRequest, release: ProjectRelease) -> Entry:
    project = release.project
    lines = [f"{escape(project.title)} {escape(release.episodes)}".strip()]
    if release.size:
        lines.append(escape(filesizeformat(release.size)))
    if not project.takedown_request:
        lines.append(
            " · ".join(f"<a href='{escape(link.url)}'>{escape(link.label)}</a>" for link in release.live_links)
        )
    return Entry(
        title=f"Release: {release.name}",
        link=request.build_absolute_uri(reverse("project", args=[project.slug])),
        guid=request.build_absolute_uri(f"{reverse('releases')}#release-{release.id}"),
        date=release.release_date,
        author="Old Castle",
        body="<br/>".join(line for line in lines if line),
    )


class LatestFeed(Feed):
    feed_type = Atom1Feed
    title = "Old Castle"
    subtitle = "News and releases from Old Castle, anime fansubs."

    def get_object(self, request: HttpRequest, *args, **kwargs) -> HttpRequest:
        # Entries need the request for absolute links; hand it on as the
        # feed's object instead of keeping it on the shared Feed instance.
        return request

    def link(self, request: HttpRequest) -> str:
        return request.build_absolute_uri("/")

    def items(self, request: HttpRequest) -> list[Entry]:
        now = timezone.now()
        news = News.objects.filter(publication_date__lte=now)[:FEED_SIZE]
        releases = (
            ProjectRelease.objects.filter(project__is_visible=True, is_visible=True, release_date__lte=now)
            # Drafts left in the admin with nothing to download are not releases.
            .filter(links__isnull=False)
            .distinct()
            .select_related("project")
            .prefetch_related("files", "links")
            .order_by("-release_date")[:FEED_SIZE]
        )
        entries = [_news_entry(request, item) for item in news]
        entries += [_release_entry(request, item) for item in releases]
        return sorted(entries, key=lambda entry: entry.date, reverse=True)[:FEED_SIZE]

    def item_title(self, item: Entry) -> str:
        return item.title

    def item_link(self, item: Entry) -> str:
        return item.link

    def item_guid(self, item: Entry) -> str:
        return item.guid

    item_guid_is_permalink = False

    def item_pubdate(self, item: Entry) -> datetime:
        return item.date

    def item_author_name(self, item: Entry) -> str:
        return item.author

    def item_description(self, item: Entry) -> str:
        return item.body
