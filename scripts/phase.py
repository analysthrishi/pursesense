"""Record that an auction phase has started (or clear it).

Usage: python scripts/phase.py Accelerated
       python scripts/phase.py Accelerated --clear
"""

import argparse
import sys
from pathlib import Path

import boto3

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from aggregate.phases import NAMES  # noqa: E402
from common.models import now_utc, to_iso  # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=NAMES)
    parser.add_argument("--clear", action="store_true")
    parser.add_argument("--region", default="eu-west-2")
    args = parser.parse_args()
    table = boto3.resource("dynamodb", region_name=args.region).Table("pursesense-videos")
    key = {"video_id": "__phase__"}
    started = table.get_item(Key=key).get("Item", {}).get("started", {})
    if args.clear:
        started.pop(args.phase, None)
    else:
        started[args.phase] = to_iso(now_utc())
    table.put_item(Item={**key, "started": started})
    print("recorded phase starts:", started or "none")


if __name__ == "__main__":
    main()
