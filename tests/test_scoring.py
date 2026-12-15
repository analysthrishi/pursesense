from aggregate.build import ALL, build_views, in_window, timeline, without_repeats
from aggregate.phases import phase_at
from aggregate.scoring import buzz_score, quadrant, raw_buzz, value_approval_pct


def row(comment_id, player_id="cameron-green", tone="Positive", tag="NONE", likes=0,
        replies=0, teams=(), at="2026-12-16T06:00:00Z", text="t", video="v"):
    return {"comment_id": comment_id, "player_id": player_id, "video_id": video, "text": text,
            "tone": tone, "value_tag": tag, "like_count": likes, "reply_count": replies,
            "team_codes": list(teams), "timestamp": at}


def test_formulas_match_claude_md():
    assert raw_buzz(3, 10, 4) == 3 + 2 + 2
    assert buzz_score(7, 14) == 50
    assert buzz_score(0, 0) == 0
    assert value_approval_pct(3, 1) == 75
    assert value_approval_pct(0, 0) is None


def test_quadrants_count_fifty_as_high():
    assert quadrant(50, 50) == "consensus_star"
    assert quadrant(50, 49.9) == "overhyped"
    assert quadrant(49.9, 50) == "hidden_gem"
    assert quadrant(10, 10) == "low_priority"
    assert quadrant(90, 100) == "consensus_star"   # one Positive comment is enough to plot
    assert quadrant(90, None) == "low_signal"      # no Positive or Negative comment at all


def test_team_filter_does_not_rescale_buzz(players):
    rows = [row("a", likes=45), row("b", "nitish-rana", teams=["MI"])]
    views = build_views(rows, players)
    mi = views["MI"]["tones"]["all"]["players"]
    assert [p["name"] for p in mi] == ["Nitish Rana"]
    assert mi[0]["buzz_score"] == 10.0


def test_squad_players_are_not_scored_and_do_not_set_the_buzz_scale(players):
    # Rohit Sharma is Retained: not up for auction, so no point, no card, no scale
    rows = [row("a"), row("b", "rohit-sharma", likes=1000)]
    view = build_views(rows, players)[ALL]
    everyone = view["tones"]["all"]
    assert [p["name"] for p in everyone["players"]] == ["Cameron Green"]
    assert everyone["players"][0]["buzz_score"] == 100
    assert everyone["kpis"]["worth_it"] == {"count": 1, "top": ["Cameron Green"]}
    # the comments themselves still count and still show as evidence
    assert everyone["comment_count"] == 2
    assert [c["comment_id"] for c in everyone["top_liked"]] == ["b", "a"]
    assert view["timeline"][0]["comment_volume"] == 2


def test_unsold_player_has_no_value_and_needs_enough_mentions(players):
    unsold = {**players, "cameron-green": {**players["cameron-green"], "status": "Unsold"}}
    # nobody paid for an unsold player, so his comments give him no Value
    rows = [row(f"u{i}") for i in range(12)]
    green = build_views(rows, unsold)[ALL]["tones"]["all"]["players"][0]
    assert green["quadrant"] == "unsold" and green["status"] == "Unsold"
    assert green["value_approval_pct"] is None and green["value_comments"] == 0
    few = build_views(rows[:9], unsold)[ALL]["tones"]["all"]["players"][0]
    assert few["quadrant"] == "low_signal"


def test_a_sold_players_value_starts_at_the_sale(players):
    sold = {**players, "cameron-green": {
        **players["cameron-green"], "status": "Sold", "team_code": "KKR",
        "sold_price": 25.2, "outcome_at": "2026-12-16T06:00:00Z"}}
    before = [row(f"b{i}", at="2026-12-16T05:00:00Z") for i in range(5)]               # Positive
    after = [row(f"a{i}", tone="Negative", at="2026-12-16T06:00:00Z") for i in range(5)]
    green = build_views(before + after, sold)[ALL]["tones"]["all"]["players"][0]
    assert green["mention_count"] == 10          # buzz still counts every mention
    assert green["value_comments"] == 5 and green["value_approval_pct"] == 0
    assert green["quadrant"] == "overhyped" and green["sold_price"] == 25.2
    # nothing Positive or Negative since the sale yet: no Value, so not plotted
    waiting = build_views(before, sold)[ALL]["tones"]["all"]["players"][0]
    assert waiting["value_approval_pct"] is None and waiting["quadrant"] == "low_signal"


def test_value_is_positive_share_of_positive_and_negative_with_no_minimum(players):
    # 3 Positive, 1 Negative, 5 Neutral: Neutral is left out, so 3 / (3 + 1)
    rows = ([row(f"p{i}") for i in range(3)] + [row("n", tone="Negative")]
            + [row(f"u{i}", tone="Neutral") for i in range(5)])
    green = build_views(rows, players)[ALL]["tones"]["all"]["players"][0]
    assert green["value_approval_pct"] == 75 and green["value_comments"] == 4
    assert green["quadrant"] == "consensus_star"
    # a single Negative comment is enough to plot, at 0%
    one = build_views([row("x", "nitish-rana", tone="Negative")], players)[ALL]
    assert one["tones"]["all"]["players"][0]["value_approval_pct"] == 0
    # only Neutral comments: nothing to measure
    flat = build_views([row("y", "nitish-rana", tone="Neutral")], players)[ALL]
    quiet = flat["tones"]["all"]["players"][0]
    assert quiet["value_approval_pct"] is None and quiet["quadrant"] == "low_signal"


def test_a_repeated_long_comment_counts_once_per_video():
    said = "Lsg really good pick Satyanarayana Ben stokes Pathirana"
    rows = [row("first", text=said, at="2026-12-12T14:11:30Z"),
            row("first", "ben-stokes", text=said, at="2026-12-12T14:11:30Z"),   # same comment, 2nd player
            row("again", text=said + " \U0001F525", at="2026-12-12T14:12:14Z"),  # copy: emoji, same words
            row("again", "ben-stokes", text=said, at="2026-12-12T14:12:14Z"),
            row("other-video", text=said, video="w", at="2026-12-12T14:13:00Z")]
    kept = {r["comment_id"] for r in without_repeats(rows)}
    assert kept == {"first", "other-video"}
    assert len(without_repeats(rows)) == 3       # both rows of the first comment stay


def test_short_or_different_comments_are_never_repeats():
    rows = [row("a", text="Ben stokes", at="2026-12-08T08:00:00Z"),
            row("b", text="ben stokes!", at="2026-12-08T08:01:00Z"),
            row("c", text="Please auction Tushar Deshpande", at="2026-12-08T08:02:00Z"),
            row("d", text="Please auction Tushar Deshpande too", at="2026-12-08T08:03:00Z")]
    assert [r["comment_id"] for r in without_repeats(rows)] == ["a", "b", "c", "d"]


def test_tone_filter_changes_buzz_but_not_value(players):
    rows = [row("a"), row("b", tone="Negative")]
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
