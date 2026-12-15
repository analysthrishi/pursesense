"""Build the ready-to-serve dashboard data from comment rows. No AWS here."""

from collections import defaultdict

from common.models import (NEGATIVE, NEUTRAL, NO_PLAYER, OVERHYPED, POSITIVE, SOLD,
                           SQUAD_STATUSES, TEAMS, TONES, UNSOLD, WORTH_IT, parse_iso,
                           to_iso)

from .phases import phase_at
from .scoring import buzz_score, quadrant, raw_buzz, value_approval_pct

BUCKET_MINUTES = 15
TOP_N = 5
ALL = "ALL"


def in_window(rows, window_from, window_until):
    start, end = parse_iso(window_from), parse_iso(window_until)
    return [r for r in rows if start <= parse_iso(r["timestamp"]) < end]


def from_channels(rows, video_channels, channel_ids):
    """Keep rows on videos uploaded by the listed channels.

    video_channels maps video_id to channel_id. A video with no known channel is
    dropped. An empty channel list turns the filter off.
    """
    if not channel_ids:
        return rows
    allowed = set(channel_ids)
    return [r for r in rows if video_channels.get(r.get("video_id")) in allowed]


def unique_comments(rows):
    return list({r["comment_id"]: r for r in rows}.values())


def _totals(rows):
    """Per player: mentions, likes, replies, worth-it and overhyped counts."""
    totals = defaultdict(lambda: [0, 0, 0, 0, 0])
    for r in rows:
        if r["player_id"] == NO_PLAYER:
            continue
        t = totals[r["player_id"]]
        t[0] += 1
        t[1] += int(r["like_count"])
        t[2] += int(r["reply_count"])
        t[3] += r["value_tag"] == WORTH_IT
        t[4] += r["value_tag"] == OVERHYPED
    return totals


def in_contest(rows, players):
    """Drop rows about players already in a squad: they are not up for auction."""
    return [r for r in rows if players.get(r["player_id"], {}).get("status") not in SQUAD_STATUSES]


def judged_rows(rows, players):
    """Rows that count as price judgements.

    Before a player is sold, "worth it" is a prediction, not a verdict on the price,
    so a sold player's judgements start at the sale time. Timestamps share one ISO
    format, so comparing the strings compares the times.
    """
    def counts(r):
        player = players.get(r["player_id"], {})
        sold_at = player.get("outcome_at") if player.get("status") == SOLD else None
        return not sold_at or r["timestamp"] >= sold_at
    return [r for r in rows if counts(r)]


def player_metrics(rows, buzz_rows, players, max_raw):
    """rows: every tone (for value). buzz_rows: the tone-filtered rows."""
    value, buzz = _totals(judged_rows(rows, players)), _totals(buzz_rows)
    out = []
    for player_id, (mentions, likes, replies, _, _) in buzz.items():
        player = players.get(player_id)
        if not player or player.get("status") in SQUAD_STATUSES:
            continue
        unsold = player.get("status") == UNSOLD
        worth, over = (0, 0) if unsold else (value[player_id][3], value[player_id][4])
        score = buzz_score(raw_buzz(mentions, likes, replies), max_raw)
        pct = value_approval_pct(worth, over)
        out.append({
            "player_id": player_id,
            "name": player["name"],
            "role": player.get("role", ""),
            "team_code": player.get("team_code", ""),
            "status": player.get("status", ""),
            "base_price": float(player["base_price"]) if player.get("base_price") else None,
            "sold_price": float(player["sold_price"]) if player.get("sold_price") else None,
            "buzz_score": score,
            "value_approval_pct": pct,
            "value_comments": worth + over,
            "mention_count": mentions,
            "quadrant": quadrant(score, pct, worth + over, mentions if unsold else None),
        })
    return sorted(out, key=lambda p: (-p["buzz_score"], p["name"]))


def kpis(metrics):
    def card(chosen):
        return {"count": len(chosen), "top": [p["name"] for p in chosen[:3]]}

    return {
        "buzzing": card([p for p in metrics if p["buzz_score"] >= 50]),
        "worth_it": card([p for p in metrics if p["quadrant"] == "consensus_star"]),
        "bargains": card([p for p in metrics if p["quadrant"] == "hidden_gem"]),
        "overhyped": card([p for p in metrics if p["quadrant"] == "overhyped"]),
    }


def top_comments(rows, field, players):
    names = defaultdict(list)
    for r in rows:
        if r["player_id"] in players:
            names[r["comment_id"]].append(players[r["player_id"]]["name"])
    ranked = sorted(unique_comments(rows),
                    key=lambda r: (-int(r[field]), r["timestamp"], r["comment_id"]))
    # evidence is about the auction: skip comments that name no player and no team
    ranked = [r for r in ranked if r["player_id"] != NO_PLAYER or r.get("team_codes")]
    return [{
        "comment_id": r["comment_id"],
        "video_id": r["video_id"],
        "text": r["text"][:500],
        "tone": r["tone"],
        "value_tag": r["value_tag"],
        "like_count": int(r["like_count"]),
        "reply_count": int(r["reply_count"]),
        "timestamp": r["timestamp"],
        "players": sorted(set(names[r["comment_id"]])),
    } for r in ranked[:TOP_N]]


def bucket_of(stamp):
    moment = parse_iso(stamp)
    return to_iso(moment.replace(minute=moment.minute - moment.minute % BUCKET_MINUTES,
                                 second=0, microsecond=0))


def timeline(rows, started=None):
    buckets = defaultdict(lambda: dict.fromkeys(TONES, 0))
    for r in unique_comments(rows):
        buckets[bucket_of(r["timestamp"])][r["tone"]] += 1
    out = []
    for stamp in sorted(buckets):
        counts = buckets[stamp]
        volume = sum(counts.values())
        out.append({
            "timestamp": stamp,
            "auction_milestone": phase_at(stamp, started),
            "positive_pct": round(counts[POSITIVE] / volume * 100, 1),
            "neutral_pct": round(counts[NEUTRAL] / volume * 100, 1),
            "negative_pct": round(counts[NEGATIVE] / volume * 100, 1),
            "comment_volume": volume,
        })
    return out


def build_views(rows, players, started=None):
    """{view id: payload}, for ALL and each team.

    Buzz is scaled against the busiest player across all teams for the chosen
    tone, so changing the team filter never rescales a point.
    """
    by_tone = {"all": rows, **{t.lower(): [r for r in rows if r["tone"] == t] for t in TONES}}
    max_raw = {
        tone: max((raw_buzz(t[0], t[1], t[2])
                   for t in _totals(in_contest(tone_rows, players)).values()), default=0)
        for tone, tone_rows in by_tone.items()
    }
    views = {}
    for team in [ALL, *TEAMS]:
        def mine(subset):
            return subset if team == ALL else [r for r in subset if team in r.get("team_codes", [])]

        team_rows = mine(rows)
        tones = {}
        for tone, tone_rows in by_tone.items():
            chosen = mine(tone_rows)
            metrics = player_metrics(team_rows, chosen, players, max_raw[tone])
            tones[tone] = {
                "comment_count": len(unique_comments(chosen)),
                "kpis": kpis(metrics),
                "players": metrics,
                "top_liked": top_comments(chosen, "like_count", players),
                "top_replied": top_comments(chosen, "reply_count", players),
            }
        views[team] = {"tones": tones, "timeline": timeline(team_rows, started)}
    return views


def hot_comments(rows, limit=100):
    """Comments whose likes and replies are worth re-reading: newest and top."""
    players = defaultdict(set)
    for r in rows:
        players[r["comment_id"]].add(r["player_id"])
    comments = unique_comments(rows)
    newest = sorted(comments, key=lambda r: r["timestamp"], reverse=True)[:limit // 2]
    top = sorted(comments, key=lambda r: -(int(r["like_count"]) + int(r["reply_count"])))[:limit // 2]
    return {r["comment_id"]: sorted(players[r["comment_id"]]) for r in [*newest, *top]}
