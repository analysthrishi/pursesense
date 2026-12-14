"""YouTube quota accounting, ported from the earlier collector.

Two daily limits, both resetting at midnight Pacific time: 10,000 units shared
by most methods, and a separate 100 calls for search.list.
"""

from datetime import timedelta

from common.models import now_utc


class QuotaStop(Exception):
    """This run's or today's budget is used up."""


class Quota:
    def __init__(self, table, run_comment_units, daily_unit_cap=9500, daily_search_cap=90,
                 now=None):
        self.table = table
        self.daily_unit_cap = daily_unit_cap
        self.daily_search_cap = daily_search_cap
        # December is PST (UTC-8); a fixed offset keeps this dependency-free.
        self.day = ((now or now_utc()) - timedelta(hours=8)).strftime("%Y-%m-%d")
        self.key = f"__quota__#{self.day}"
        item = table.get_item(Key={"video_id": self.key}).get("Item") or {}
        self.used_today = int(item.get("units", 0))
        self.searches_today = int(item.get("searches", 0))
        self.comment_units_left = run_comment_units
        self.used_this_run = 0

    def _add(self, attribute, amount):
        self.table.update_item(
            Key={"video_id": self.key},
            UpdateExpression="ADD #a :n",
            ExpressionAttributeNames={"#a": attribute},
            ExpressionAttributeValues={":n": amount},
        )

    def spend(self, units=1, kind="other"):
        if kind == "search":
            if self.searches_today + 1 > self.daily_search_cap:
                raise QuotaStop("daily search cap reached")
            self._add("searches", 1)
            self.searches_today += 1
            return
        if self.used_today + units > self.daily_unit_cap:
            raise QuotaStop(f"daily cap reached ({self.used_today}/{self.daily_unit_cap})")
        if kind == "comments":
            if units > self.comment_units_left:
                raise QuotaStop("run budget for comments used")
            self.comment_units_left -= units
        self._add("units", units)
        self.used_today += units
        self.used_this_run += units
