from datetime import datetime, timezone

import pytest
from conftest import FakeTable

from ingest.quota import Quota, QuotaStop


def at(hour, day=16):
    return datetime(2026, 12, day, hour, tzinfo=timezone.utc)


def test_run_budget_stops_comment_reads_only():
    quota = Quota(FakeTable(), 2, now=at(10))
    quota.spend(1, "comments")
    quota.spend(1, "comments")
    with pytest.raises(QuotaStop):
        quota.spend(1, "comments")
    quota.spend(1)
    assert quota.used_today == 3


def test_daily_cap_and_separate_search_bucket():
    table = FakeTable()
    quota = Quota(table, 10, daily_unit_cap=1, daily_search_cap=1, now=at(10))
    quota.spend(kind="search")
    assert quota.used_today == 0
    with pytest.raises(QuotaStop):
        quota.spend(kind="search")
    quota.spend(1)
    with pytest.raises(QuotaStop):
        quota.spend(1)


def test_day_rolls_over_at_midnight_pacific():
    assert Quota(FakeTable(), 1, now=at(7)).day == "2026-12-15"
    assert Quota(FakeTable(), 1, now=at(8)).day == "2026-12-16"
