from aggregate.build import ALL, build_views, in_window, timeline
from aggregate.phases import phase_at
from aggregate.scoring import buzz_score, quadrant, raw_buzz, value_approval_pct


def row(comment_id, player_id="cameron-green", tone="Positive", tag="NONE", likes=0,
        replies=0, teams=(), at="2026-12-16T06:00:00Z"):
    return {"comment_id": comment_id, "player_id": player_id, "video_id": "v", "text": "t",
            "tone": tone, "value_tag": tag, "like_count": likes, "reply_count": replies,
            "team_codes": list(teams), "timestamp": at}


def test_formulas_match_claude_md():
    assert raw_buzz(3, 10, 4) == 3 + 2 + 2
    assert buzz_score(7, 14) == 50
    assert buzz_score(0, 0) == 0
    assert value_approval_pct(3, 1) == 75
    assert value_approval_pct(0, 0) is None


def test_quadrants_count_fifty_as_high():
    assert quadrant(50, 50, 5) == "consensus_star"
    assert quadrant(50, 49.9, 5) == "overhyped"
    assert quadrant(49.9, 50, 5) == "hidden_gem"
    assert quadrant(10, 10, 5) == "low_priority"
    assert quadrant(90, 100, 4) == "low_signal"
    assert quadrant(90, None, 0) == "low_signal"


def test_team_filter_does_not_rescale_buzz(players):
    rows = [row("a", likes=45), row("b", "rohit-sharma", teams=["MI"])]
    views = build_views(rows, players)
    mi = views["MI"]["tones"]["all"]["players"]
    assert [p["name"] for p in mi] == ["Rohit Sharma"]
    assert mi[0]["buzz_score"] == 10.0


def test_tone_filter_changes_buzz_but_not_value(players):
    rows = [row("a", tag="WORTH_IT"), row("b", tone="Negative", tag="OVERHYPED")]
    tones = build_views(rows, players)[ALL]["tones"]
    assert tones["positive"]["players"][0]["mention_count"] == 1
    assert tones["positive"]["players"][0]["value_approval_pct"] == 50
    assert tones["negative"]["comment_count"] == 1


def test_one_comment_naming_two_players_counts_once_in_timeline_and_top(players):
    rows = [row("a", likes=9), row("a", "rohit-sharma", likes=9)]
    view = build_views(rows, players)[ALL]
    assert view["timeline"][0]["comment_volume"] == 1
    top = view["tones"]["all"]["top_liked"]
    assert len(top) == 1 and top[0]["players"] == ["Cameron Green", "Rohit Sharma"]


def test_evidence_skips_comments_naming_nobody(players):
    rows = [row("chat", "NONE", likes=99), row("team", "NONE", likes=2, teams=["MI"]), row("p")]
    top = build_views(rows, players)[ALL]["tones"]["all"]["top_liked"]
    assert [c["comment_id"] for c in top] == ["team", "p"]


def test_window_and_timeline_buckets():
    rows = [row("a", at="2026-12-16T03:29:59Z"), row("b", at="2026-12-16T05:44:00Z"),
            row("c", tone="Negative", at="2026-12-16T05:31:00Z")]
    kept = in_window(rows, "2026-12-16T03:30:00Z", "2026-12-16T18:30:00Z")
    assert [r["comment_id"] for r in kept] == ["b", "c"]
    point = timeline(kept)[0]
    assert point["timestamp"] == "2026-12-16T05:30:00Z"
    assert point["positive_pct"] == point["negative_pct"] == 50
    assert point["auction_milestone"] == "Marquee"  # 11:00 IST


def test_recorded_phase_start_overrides_the_plan():
    # Accelerated really began at 16:00 IST (10:30 UTC), an hour early
    started = {"Accelerated": "2026-12-16T10:30:00Z"}
    assert phase_at("2026-12-16T10:45:00Z", started) == "Accelerated"
    assert phase_at("2026-12-16T13:45:00Z", started) == "Wrap-up"
    # Capped started late: before it does, the earlier phase continues
    assert phase_at("2026-12-16T07:15:00Z", {"Capped": "2026-12-16T07:45:00Z"}) == "Marquee"
