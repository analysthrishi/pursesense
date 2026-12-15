"""Buzz and Value formulas, exactly as written in CLAUDE.md."""

# fewer Worth It + Overhyped comments than this is not enough to plot a player
MIN_VALUE_SIGNAL = 5
# an unsold player is plotted only when this many comments name him (start value)
MIN_UNSOLD_MENTIONS = 10


def raw_buzz(mentions, likes, replies):
    return mentions + 0.2 * likes + 0.5 * replies


def buzz_score(player_raw, max_raw):
    return round(player_raw / max_raw * 100, 1) if max_raw > 0 else 0.0


def value_approval_pct(worth_it, overhyped):
    """None when nobody has judged the price either way."""
    judged = worth_it + overhyped
    return round(worth_it / judged * 100, 1) if judged else None


def quadrant(buzz, value_pct, judged, unsold_mentions=None):
    """50 counts as high on both axes.

    Pass unsold_mentions for a player nobody bought: he has no price to judge, so he
    is "unsold" once enough people mention him and "low_signal" before that.
    """
    if unsold_mentions is not None:
        return "unsold" if unsold_mentions >= MIN_UNSOLD_MENTIONS else "low_signal"
    if value_pct is None or judged < MIN_VALUE_SIGNAL:
        return "low_signal"
    if value_pct >= 50:
        return "consensus_star" if buzz >= 50 else "hidden_gem"
    return "overhyped" if buzz >= 50 else "low_priority"
