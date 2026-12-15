import gzip
import json

from conftest import FakeTable

from aggregate.build import build_views
from api import app
from common import db


def call(route, params=None):
    response = app.handler({"routeKey": route, "queryStringParameters": params}, None)
    return response["statusCode"], json.loads(response["body"])


def test_bad_filters_are_rejected_before_any_read(monkeypatch):
    monkeypatch.setattr(db, "table", lambda name: pytest_fail())
    assert call("GET /dashboard", {"team": "XYZ"})[0] == 400
    assert call("GET /dashboard", {"tone": "angry"})[0] == 400
    assert call("GET /nothing")[0] == 404


def pytest_fail():
    raise AssertionError("table should not be read")


def test_squads_lists_only_squad_players_with_their_price(monkeypatch):
    from decimal import Decimal

    tables = {
        "pursesense-franchises": [{"team_code": "MI", "name": "Mumbai Indians",
                                   "remaining_purse": Decimal("30.25")}],
        "pursesense-players": [
            {"player_id": "a", "name": "Jasprit Bumrah", "team_code": "MI",
             "status": "Retained", "role": "Bowler", "squad_price": Decimal("18")},
            {"player_id": "b", "name": "Still In Auction", "status": "In auction"},
        ],
    }
    monkeypatch.setattr(db, "scan_all", lambda table: iter(tables[table]))
    status, body = call("GET /squads")
    assert status == 200
    assert [p["name"] for p in body["players"]] == ["Jasprit Bumrah"]
    assert body["players"][0]["squad_price"] == 18
    assert body["franchises"][0]["remaining_purse"] == 30.25


def test_dashboard_serves_the_stored_view(monkeypatch, players):
    payload = build_views([], players)["ALL"]
    payload.update(updated_at="now", window={})
    item = {"payload": gzip.compress(json.dumps(payload).encode())}
    monkeypatch.setattr(db, "table", lambda name: FakeTable({"ALL": item}, key="view_id"))
    status, body = call("GET /dashboard", {"tone": "Positive"})
    assert status == 200 and body["tone"] == "positive" and body["players"] == []
    assert call("GET /dashboard", {"team": "csk"})[1]["kpis"] is None
