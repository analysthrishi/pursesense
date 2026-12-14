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


def test_dashboard_serves_the_stored_view(monkeypatch, players):
    payload = build_views([], players)["ALL"]
    payload.update(updated_at="now", window={})
    item = {"payload": gzip.compress(json.dumps(payload).encode())}
    monkeypatch.setattr(db, "table", lambda name: FakeTable({"ALL": item}, key="view_id"))
    status, body = call("GET /dashboard", {"tone": "Positive"})
    assert status == 200 and body["tone"] == "positive" and body["players"] == []
    assert call("GET /dashboard", {"team": "csk"})[1]["kpis"] is None
