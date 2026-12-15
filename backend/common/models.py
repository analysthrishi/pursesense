"""Names and values shared by every function."""

from datetime import datetime, timedelta, timezone

TEAMS = ["CSK", "DC", "GT", "KKR", "LSG", "MI", "PBKS", "RR", "RCB", "SRH"]

TEAM_NAMES = {
    "chennai super kings": "CSK", "chennai": "CSK", "delhi capitals": "DC", "delhi": "DC",
    "gujarat titans": "GT", "gujarat": "GT", "kolkata knight riders": "KKR", "kolkata": "KKR",
    "lucknow super giants": "LSG", "lucknow": "LSG", "mumbai indians": "MI", "mumbai": "MI",
    "punjab kings": "PBKS", "punjab": "PBKS", "rajasthan royals": "RR", "rajasthan": "RR",
    "royal challengers bengaluru": "RCB", "royal challengers bangalore": "RCB",
    "sunrisers hyderabad": "SRH", "hyderabad": "SRH",
    **{code.lower(): code for code in TEAMS},
}

POSITIVE, NEUTRAL, NEGATIVE = "Positive", "Neutral", "Negative"
TONES = [POSITIVE, NEUTRAL, NEGATIVE]
WORTH_IT, OVERHYPED, NO_TAG = "WORTH_IT", "OVERHYPED", "NONE"
NO_PLAYER = "NONE"

# Player.status: in a squad before the auction, or the auction result so far
IN_AUCTION, SOLD, UNSOLD = "In auction", "Sold", "Unsold"
SQUAD_STATUSES = {"Retained", "Traded"}

IST = timedelta(hours=5, minutes=30)
ISO = "%Y-%m-%dT%H:%M:%SZ"


def now_utc():
    return datetime.now(timezone.utc)


def to_iso(moment):
    return moment.strftime(ISO)


def parse_iso(stamp):
    return datetime.fromisoformat(stamp.replace("Z", "+00:00"))
