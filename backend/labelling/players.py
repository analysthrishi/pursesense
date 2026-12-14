"""Find which players and teams a comment names."""

import re

from common.models import TEAM_NAMES


def normalise(text):
    """Lower case, with everything but Latin letters turned into single spaces."""
    return " ".join(re.sub(r"[^a-z]+", " ", text.lower()).split())


class Matcher:
    def __init__(self, players):
        """players: items with player_id, name, team_code and optional aliases."""
        self.players = {p["player_id"]: p for p in players}
        self.aliases = {}
        for p in players:
            for spelling in [p["name"], *p.get("aliases", [])]:
                key = normalise(spelling)
                if key:
                    self.aliases[key] = p["player_id"]
        self.player_re = self._pattern(self.aliases)
        self.team_re = self._pattern(TEAM_NAMES)

    @staticmethod
    def _pattern(names):
        if not names:
            return None
        # longest first, so "nitish kumar reddy" wins over a shorter spelling
        ordered = sorted(names, key=len, reverse=True)
        return re.compile(r"\b(?:%s)\b" % "|".join(map(re.escape, ordered)))

    def players_in(self, text):
        if not self.player_re:
            return []
        found = self.player_re.findall(normalise(text))
        return list(dict.fromkeys(self.aliases[name] for name in found))

    def teams_in(self, text):
        found = self.team_re.findall(normalise(text))
        return list(dict.fromkeys(TEAM_NAMES[name] for name in found))
