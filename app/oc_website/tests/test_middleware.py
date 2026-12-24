from django.test import RequestFactory
from django.utils import timezone

from oc_website.middleware import TimezoneMiddleware


def test_admin_time_zone_does_not_leak_into_the_next_request() -> None:
    zones: list[str] = []

    def get_response(_request: object) -> None:
        zones.append(timezone.get_current_timezone_name())

    middleware = TimezoneMiddleware(get_response)
    factory = RequestFactory()

    middleware(factory.get("/admin/"))
    middleware(factory.get("/news/"))

    assert zones == ["Europe/Warsaw", "UTC"]
