"""Minimal YouTube Data API v3 client on the standard library."""

import json
import urllib.error
import urllib.parse
import urllib.request

from .quota import QuotaStop

API = "https://www.googleapis.com/youtube/v3/"


class YouTubeError(Exception):
    def __init__(self, status, reason):
        # the response body and URL are left out, as the URL carries the key
        super().__init__(f"{status} {reason}")
        self.status = status
        self.reason = reason


class YouTube:
    def __init__(self, key_provider, quota):
        self.key_provider = key_provider
        self.quota = quota

    def get(self, endpoint, params, kind="other"):
        self.quota.spend(1, kind)
        query = urllib.parse.urlencode(params)
        request = urllib.request.Request(
            API + endpoint + "?" + query,
            headers={"Accept": "application/json", "X-Goog-Api-Key": self.key_provider()})
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                return json.loads(response.read())
        except urllib.error.HTTPError as error:
            reason = ""
            try:
                reason = json.loads(error.read())["error"]["errors"][0]["reason"]
            except (ValueError, KeyError, IndexError):
                pass  # an unreadable error body still raises below with its status
            if reason in ("quotaExceeded", "dailyLimitExceeded", "rateLimitExceeded"):
                raise QuotaStop(f"YouTube says {reason}") from None
            raise YouTubeError(error.code, reason) from None
