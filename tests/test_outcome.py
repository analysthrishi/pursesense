import sys
from decimal import Decimal
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from outcome import find_player, record_sold, record_unsold  # noqa: E402

AT = "2026-12-16T06:00:00Z"


def fresh():
    player = {"player_id": "bevon-jacobs", "name": "Bevon Jacobs", "aliases": ["b jacobs"],
              "status": "In auction"}
    franchises = {
        "KKR": {"team_code": "KKR", "remaining_purse": Decimal("41.65"), "slots_left": Decimal(8)},
        "MI": {"team_code": "MI", "remaining_purse": Decimal("30.25"), "slots_left": Decimal(9)},
    }
    return player, franchises


def test_a_sale_charges_the_buyer_and_puts_the_player_in_the_squad():
    player, teams = fresh()
    record_sold(player, teams, "KKR", "7.5", AT)
    assert (player["status"], player["team_code"], player["outcome_at"]) == ("Sold", "KKR", AT)
    assert player["sold_price"] == player["squad_price"] == Decimal("7.5")
    assert teams["KKR"]["remaining_purse"] == Decimal("34.15") and teams["KKR"]["slots_left"] == 7
    assert teams["MI"]["remaining_purse"] == Decimal("30.25")


def test_unsold_then_picked_later_needs_no_force():
    player, teams = fresh()
    record_unsold(player, teams, AT)
    assert player["status"] == "Unsold" and "team_code" not in player
    record_sold(player, teams, "MI", "0.3", "2026-12-16T10:00:00Z")
    assert player["status"] == "Sold" and player["outcome_at"] == "2026-12-16T10:00:00Z"
    assert teams["MI"]["remaining_purse"] == Decimal("29.95")


def test_correcting_a_sale_refunds_the_first_buyer():
    player, teams = fresh()
    record_sold(player, teams, "KKR", "7.5", AT)
    with pytest.raises(SystemExit, match="already sold"):
        record_sold(player, teams, "MI", "7.5", AT)
    record_sold(player, teams, "MI", "6", AT, force=True)
    assert teams["KKR"]["remaining_purse"] == Decimal("41.65") and teams["KKR"]["slots_left"] == 8
    assert teams["MI"]["remaining_purse"] == Decimal("24.25") and player["team_code"] == "MI"


def test_marking_a_sold_player_unsold_gives_the_money_back():
    player, teams = fresh()
    record_sold(player, teams, "KKR", "7.5", AT)
    with pytest.raises(SystemExit):
        record_unsold(player, teams, AT)
    record_unsold(player, teams, AT, force=True)
    assert teams["KKR"]["remaining_purse"] == Decimal("41.65")
    assert player["status"] == "Unsold" and "sold_price" not in player


def test_bad_sales_are_refused_and_change_nothing():
    player, teams = fresh()
    for team, price in [("XYZ", "1"), ("KKR", "0"), ("KKR", "50")]:
        with pytest.raises(SystemExit):
            record_sold(player, teams, team, price, AT)
    teams["MI"]["slots_left"] = Decimal(0)
    with pytest.raises(SystemExit, match="slots"):
        record_sold(player, teams, "MI", "1", AT)
    assert player["status"] == "In auction" and teams["KKR"]["remaining_purse"] == Decimal("41.65")
    squad = {"player_id": "x", "name": "X", "status": "Retained", "team_code": "MI"}
    with pytest.raises(SystemExit, match="not in the auction"):
        record_unsold(squad, teams, AT)


def test_find_player_by_name_alias_or_id_and_refuses_guesses():
    player, _ = fresh()
    other = {"player_id": "nitish-rana", "name": "Nitish Rana", "aliases": []}
    people = [player, other]
    assert find_player(people, "bevon jacobs") is player
    assert find_player(people, "B. Jacobs") is player
    assert find_player(people, "nitish-rana") is other
    with pytest.raises(SystemExit, match="0 players"):
        find_player(people, "Jacobs")
