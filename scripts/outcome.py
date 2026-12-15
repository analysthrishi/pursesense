"""Record an auction result: a player sold to a team, or went unsold.

Usage: python scripts/outcome.py sold "Cameron Green" KKR 25.2
       python scripts/outcome.py unsold "Bevon Jacobs"
       python scripts/outcome.py sold "Bevon Jacobs" MI 0.3     (re-picked later: no flag needed)
       python scripts/outcome.py sold "Cameron Green" CSK 25.2 --force   (correct a recorded sale)

The price is in crore. A sale takes the price off the buyer's remaining purse and one
open slot, sets the player's team and squad price (so the Squad page shows him) and
stamps the time, which the dashboard uses to count only comments posted since the sale.
The dashboard refreshes with the next ingest run, so changes show within about 3 minutes.
Add --at 2026-12-16T06:12:00Z when entering a result late, and --dry-run to preview.
Re-running seed.py wipes recorded results.
"""

import argparse
import re
import sys
from decimal import Decimal
from pathlib import Path

import boto3

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from common.models import (SOLD, SQUAD_STATUSES, TEAMS, UNSOLD, now_utc,  # noqa: E402
                           parse_iso, to_iso)


def scan_all(table):
    page = table.scan()
    items = page["Items"]
    while "LastEvaluatedKey" in page:
        page = table.scan(ExclusiveStartKey=page["LastEvaluatedKey"])
        items += page["Items"]
    return items


def normal(text):
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def find_player(players, query):
    """The one player whose id, name or alias is the query."""
    wanted = normal(query)
    hits = [p for p in players
            if wanted in {normal(p["player_id"]), normal(p["name"]),
                          *(normal(a) for a in p.get("aliases", []))}]
    if len(hits) != 1:
        names = ", ".join(f'{p["name"]} ({p.get("status", "")})' for p in hits)
        raise SystemExit(f'"{query}" matches {len(hits)} players' + (f": {names}" if hits else ""))
    return hits[0]


def _release(player, franchises):
    """Undo a recorded sale: give the price and the slot back to the buyer."""
    team = franchises.get(player.get("team_code"))
    if team:
        team["remaining_purse"] += Decimal(str(player["sold_price"]))
        team["slots_left"] += 1
    for field in ("team_code", "sold_price", "squad_price"):
        player.pop(field, None)


def _check_open(player, force):
    if player.get("status") in SQUAD_STATUSES:
        raise SystemExit(f'{player["name"]} is {player["status"]} in a squad, not in the auction')
    if player.get("status") == SOLD and not force:
        raise SystemExit(f'{player["name"]} is already sold to {player.get("team_code")} for '
                         f'{player.get("sold_price")} cr. Use --force to correct it.')


def record_sold(player, franchises, team, price, at, force=False):
    """Mark the player sold. Edits player and franchises (a dict by team code) in place."""
    _check_open(player, force)
    if team not in TEAMS or team not in franchises:
        raise SystemExit(f"unknown team {team}; use one of {', '.join(TEAMS)}")
    price = Decimal(str(price))
    if price <= 0:
        raise SystemExit("the price must be more than 0 crore")
    if player.get("status") == SOLD:
        _release(player, franchises)
    buyer = franchises[team]
    if not force and (buyer["remaining_purse"] < price or buyer["slots_left"] < 1):
        raise SystemExit(f'{team} has {buyer["remaining_purse"]} cr and {buyer["slots_left"]} '
                         "slots left, so it cannot take this sale. Use --force to override.")
    buyer["remaining_purse"] -= price
    buyer["slots_left"] -= 1
    player.update(status=SOLD, team_code=team, sold_price=price, squad_price=price,
                  outcome_at=at)


def record_unsold(player, franchises, at, force=False):
    _check_open(player, force)
    if player.get("status") == SOLD:
        _release(player, franchises)
    player.update(status=UNSOLD, outcome_at=at)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--region", default="eu-west-2")
    parser.add_argument("--at", help="when it happened, ISO UTC like 2026-12-16T06:12:00Z")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    kinds = parser.add_subparsers(dest="kind", required=True)
    sold = kinds.add_parser("sold")
    sold.add_argument("player")
    sold.add_argument("team", type=str.upper)
    sold.add_argument("price", help="in crore, e.g. 7.5")
    kinds.add_parser("unsold").add_argument("player")
    args = parser.parse_args()

    at = to_iso(parse_iso(args.at)) if args.at else to_iso(now_utc())
    dynamo = boto3.resource("dynamodb", region_name=args.region)
    players_table = dynamo.Table("pursesense-players")
    franchises_table = dynamo.Table("pursesense-franchises")
    players = scan_all(players_table)
    franchises = {f["team_code"]: f for f in scan_all(franchises_table)}
    before = {code: (f["remaining_purse"], f["slots_left"]) for code, f in franchises.items()}

    player = find_player(players, args.player)
    if args.kind == "sold":
        record_sold(player, franchises, args.team, args.price, at, args.force)
    else:
        record_unsold(player, franchises, at, args.force)

    print(f'{player["name"]}: {player["status"]}'
          + (f' to {player["team_code"]} for {player["sold_price"]} cr' if args.kind == "sold" else "")
          + f" at {at}")
    for code, f in franchises.items():
        if before[code] != (f["remaining_purse"], f["slots_left"]):
            print(f'{code}: purse {before[code][0]} -> {f["remaining_purse"]}, '
                  f'slots {before[code][1]} -> {f["slots_left"]}')
    if args.dry_run:
        print("dry run: nothing written")
        return
    players_table.put_item(Item=player)
    for code, f in franchises.items():
        if before[code] != (f["remaining_purse"], f["slots_left"]):
            franchises_table.put_item(Item=f)
    print("saved")


if __name__ == "__main__":
    main()
