from datetime import datetime, timezone

import pytest

from labelling.rows import comment_rows
from labelling.tone import tone_of
from labelling.value import value_tag

NOW = datetime(2026, 12, 16, tzinfo=timezone.utc)


@pytest.mark.parametrize("text,tone", [
    ("Great buy, love it", "Positive"),
    ("LSG Fan ❤❤❤", "Positive"),
    ("What a waste, pathetic", "Negative"),
    ("not good at all", "Negative"),
    ("accha nahi hai", "Negative"),
    ("When does the test match start?", "Neutral"),
])
def test_tone(text, tone):
    assert tone_of(text) == tone


@pytest.mark.parametrize("text,tag", [
    ("Total steal for CSK", "WORTH_IT"),
    ("Paisa vasool signing", "WORTH_IT"),
    ("Not worth it at all", "OVERHYPED"),
    ("Hugely overpriced", "OVERHYPED"),
    ("11 cr for Aavesh Khan is bullshit", "OVERHYPED"),
    ("not a steal", "NONE"),
    ("he is not overpriced", "NONE"),
    ("Who will buy him?", "NONE"),
])
def test_value_tag(text, tag):
    assert value_tag(text) == tag


def test_longest_name_wins_and_both_nitishes_are_distinct(matcher):
    assert matcher.players_in("Nitish Kumar Reddy and Nitish Rana!") == [
        "nitish-kumar-reddy", "nitish-rana"]
    assert matcher.players_in("greenery") == []


def test_rows_per_player_with_team_from_text_first(matcher):
    rows = comment_rows(matcher, "c1", "v1", "CSK must buy Cam Green, not Rohit", 3, 1,
                        "2026-12-16T06:00:00Z", NOW)
    assert [(r["player_id"], r["team_code"]) for r in rows] == [
        ("cameron-green", "CSK"), ("rohit-sharma", "CSK")]
    own_team = comment_rows(matcher, "c2", "v1", "rohit", 0, 0, "2026-12-16T06:00:00Z", NOW)
    assert own_team[0]["team_code"] == "MI"
    no_player = comment_rows(matcher, "c3", "v1", "what a day", 0, 0, "2026-12-16T06:00:00Z", NOW)
    assert no_player[0]["player_id"] == "NONE" and no_player[0]["team_codes"] == []
