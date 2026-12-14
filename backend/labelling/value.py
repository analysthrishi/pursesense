"""Does a comment call a player worth the price, or overhyped?"""

import re

from common.models import NO_TAG, OVERHYPED, WORTH_IT

from . import lexicon

WORTH = re.compile(r"\b(?:%s)\b" % "|".join(lexicon.WORTH_IT_PHRASES))
OVER = re.compile(r"\b(?:%s)\b" % "|".join(lexicon.OVERHYPED_PHRASES))
NEGATED = re.compile(r"\b(?:not|no|never|isnt|isn't)\s+(?:a\s+|an\s+)?$")


def _hits(pattern, text):
    """Matches that are not directly negated ("not a steal", "not overpriced")."""
    return sum(1 for m in pattern.finditer(text) if not NEGATED.search(text[:m.start()]))


def value_tag(text):
    cleaned = " ".join(re.sub(r"[^a-z0-9']+", " ", text.lower().replace("\u2019", "'")).split())
    over = _hits(OVER, cleaned)
    # "not worth it" is an overpay, so those words must not also count as worth it
    worth = _hits(WORTH, OVER.sub(" | ", cleaned))
    if worth > over:
        return WORTH_IT
    if over > worth:
        return OVERHYPED
    return NO_TAG
