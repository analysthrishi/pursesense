import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from labelling.players import Matcher  # noqa: E402

PLAYERS = [
    {"player_id": "cameron-green", "name": "Cameron Green", "aliases": ["cam green"],
     "status": "In auction", "base_price": "2"},
    {"player_id": "rohit-sharma", "name": "Rohit Sharma", "aliases": ["rohit"],
     "team_code": "MI", "status": "Retained"},
    {"player_id": "nitish-kumar-reddy", "name": "Nitish Kumar Reddy", "aliases": [],
     "team_code": "SRH", "status": "Retained"},
    {"player_id": "nitish-rana", "name": "Nitish Rana", "aliases": [], "status": "In auction"},
]


@pytest.fixture
def players():
    return {p["player_id"]: p for p in PLAYERS}


@pytest.fixture
def matcher():
    return Matcher(PLAYERS)


class FakeTable:
    """Enough of a DynamoDB table for the quota and API tests."""

    def __init__(self, items=None, key="video_id"):
        self.key = key
        self.items = dict(items or {})

    def get_item(self, Key):
        item = self.items.get(Key[self.key])
        return {"Item": item} if item else {}

    def update_item(self, Key, ExpressionAttributeNames, ExpressionAttributeValues, **_):
        item = self.items.setdefault(Key[self.key], {})
        name = ExpressionAttributeNames["#a"]
        item[name] = item.get(name, 0) + ExpressionAttributeValues[":n"]
