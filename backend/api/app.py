"""Read-only HTTP API: GET /dashboard?team=&tone= and GET /squads."""

import gzip
import json
import logging

from common import config, db
from common.models import TEAMS

log = logging.getLogger()
log.setLevel(logging.INFO)

TONE_KEYS = ["all", "positive", "neutral", "negative"]


def reply(status, body, max_age=0):
    cache = f"public, max-age={max_age}" if max_age else "no-store"
    return {
        "statusCode": status,
        "headers": {"content-type": "application/json", "cache-control": cache},
        "body": json.dumps(body, ensure_ascii=False, default=float),
    }


def dashboard(params):
    team = (params.get("team") or "ALL").upper()
    tone = (params.get("tone") or "all").lower()
    if team not in ["ALL", *TEAMS] or tone not in TONE_KEYS:
        return reply(400, {"error": "unknown team or tone"})
    item = db.table(config.VIEWS_TABLE).get_item(Key={"view_id": team}).get("Item")
    if not item:
        return reply(200, {"team": team, "tone": tone, "updated_at": None,
                           "comment_count": 0, "kpis": None, "players": [],
                           "timeline": [], "top_liked": [], "top_replied": []}, 30)
    payload = json.loads(gzip.decompress(bytes(item["payload"])))
    return reply(200, {"team": team, "tone": tone, "updated_at": payload["updated_at"],
                       "window": payload["window"], "timeline": payload["timeline"],
                       **payload["tones"][tone]}, 30)


def squads():
    franchises = sorted(db.scan_all(config.FRANCHISES_TABLE), key=lambda f: f["team_code"])
    players = [p for p in db.scan_all(config.PLAYERS_TABLE) if p.get("team_code")]
    fields = ("player_id", "name", "role", "team_code", "status")
    rows = ({**{k: p.get(k, "") for k in fields}, "squad_price": p.get("squad_price")}
            for p in players)  # squad_price: crore, as listed on the official teams page
    return reply(200, {
        "franchises": franchises,
        "players": sorted(rows, key=lambda p: (p["team_code"], p["name"])),
    }, 300)


def handler(event, context):
    route = event.get("routeKey", "")
    if route == "GET /dashboard":
        return dashboard(event.get("queryStringParameters") or {})
    if route == "GET /squads":
        return squads()
    return reply(404, {"error": "not found"})
