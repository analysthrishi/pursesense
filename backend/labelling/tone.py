"""Positive, Neutral or Negative, from keywords and emoji.

Free and fast, but it cannot read sarcasm and only knows the words listed.
"""

import re

from common.models import NEGATIVE, NEUTRAL, POSITIVE

from . import lexicon

TOKEN = re.compile(r"[a-z']+")
SUGGESTION = re.compile(r"\b(?:%s)\b" % "|".join(lexicon.SUGGESTION_PHRASES))
NUMBERED_ITEM = re.compile(r"^\s*\d{1,2}\s*[.)]\s*[a-z]", re.MULTILINE)


def tone_score(text):
    lowered = text.lower().replace("\u2019", "'")
    tokens = TOKEN.findall(lowered)
    score = 0
    for i, word in enumerate(tokens):
        value = 1 if word in lexicon.POSITIVE_WORDS else -1 if word in lexicon.NEGATIVE_WORDS else 0
        if not value:
            continue
        negated = any(t in lexicon.NEGATIONS_BEFORE for t in tokens[max(0, i - 3):i])
        negated = negated or (i + 1 < len(tokens) and tokens[i + 1] in lexicon.NEGATIONS_AFTER)
        score += -value if negated else value
    # repeated emoji count once each, so a wall of hearts is one vote per kind
    present = set(text)
    score += len(present & lexicon.POSITIVE_EMOJI)
    score -= len(present & lexicon.NEGATIVE_EMOJI)
    # a wish list or a suggestion only decides comments nothing else has decided
    if not score and (SUGGESTION.search(lowered) or len(NUMBERED_ITEM.findall(lowered)) >= 2):
        score = 1
    return score


def tone_of(text):
    score = tone_score(text)
    return POSITIVE if score > 0 else NEGATIVE if score < 0 else NEUTRAL
