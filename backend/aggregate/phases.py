"""Auction phases, used to label the sentiment timeline."""

from common.models import IST, parse_iso

# Planned start times in IST. These are estimates; scripts/phase.py records the
# real start of a phase on the day.
PLANNED = [
    ("Pre-auction", "00:00"),
    ("Marquee", "11:00"),
    ("Capped", "12:30"),
    ("Uncapped", "15:00"),
    ("Accelerated", "17:00"),
    ("Wrap-up", "19:00"),
]
NAMES = [name for name, _ in PLANNED]


def phase_at(stamp, started=None):
    """The phase at a UTC time. started: {phase name: actual UTC start}."""
    started = started or {}
    local = (parse_iso(stamp) + IST).strftime("%H:%M")
    current = PLANNED[0][0]
    for name, planned in PLANNED:
        if name in started:
            if started[name] <= stamp:
                current = name
        elif planned <= local:
            # once a later phase has really started, earlier plans do not override it
            later_started = any(started.get(n, "9999") <= stamp
                                for n in NAMES[NAMES.index(name) + 1:])
            if not later_started:
                current = name
    return current
