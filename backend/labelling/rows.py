"""Turn one YouTube comment into the rows stored in the comments table."""

from common.config import COMMENT_TTL_DAYS
from common.models import NO_PLAYER, parse_iso

from .tone import tone_of
from .value import value_tag


def comment_rows(matcher, comment_id, video_id, text, likes, replies, published_at, now):
    """One row per player named, or a single NONE row. No usernames are kept."""
    text = text.strip()[:2000]
    if not text or not published_at:
        return []
    named_teams = matcher.teams_in(text)
    base = {
        "comment_id": comment_id,
        "video_id": video_id,
        "text": text,
        "tone": tone_of(text),
        "value_tag": value_tag(text),
        "like_count": int(likes),
        "reply_count": int(replies),
        "timestamp": published_at,
        "ttl": int(max(now, parse_iso(published_at)).timestamp()) + COMMENT_TTL_DAYS * 86400,
    }
    rows = []
    for player_id in matcher.players_in(text) or [NO_PLAYER]:
        # a team named in the text wins; otherwise the player's own team
        own = matcher.players.get(player_id, {}).get("team_code", "")
        teams = named_teams or ([own] if own else [])
        rows.append({**base, "player_id": player_id, "team_codes": teams,
                     "team_code": teams[0] if teams else ""})
    return rows
