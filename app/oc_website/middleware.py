from zoneinfo import ZoneInfo

from django.urls import reverse
from django.utils import timezone


class TimezoneMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # The active time zone is per thread, and a worker's threads serve
        # many requests: set it on every request, or the admin's leaks
        # into the public pages served after it.
        if request.path.startswith(reverse("admin:index")):
            timezone.activate(ZoneInfo("Europe/Warsaw"))
        else:
            timezone.deactivate()
        return self.get_response(request)
