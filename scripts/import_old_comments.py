"""Copy comments from the earlier collector's table, labelled by PurseSense.

Used for rehearsal, so the dashboard has real comments before auction day.
Run after seed.py.  Usage: python scripts/import_old_comments.py [--region eu-west-2]
"""

import argparse
import sys
from pathlib import Path

import boto3

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from common.models import now_utc  # noqa: E402
from labelling.players import Matcher  # noqa: E402
from labelling.rows import comment_rows  # noqa: E402


def pages(table):
    kwargs = {}
    while True:
        page = table.scan(**kwargs)
        yield page.get("Items", [])
        if "LastEvaluatedKey" not in page:
            return
        kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--region", default="eu-west-2")
    parser.add_argument("--source", default="ipl-comments")
    args = parser.parse_args()
    dynamo = boto3.resource("dynamodb", region_name=args.region)

    players = [p for page in pages(dynamo.Table("pursesense-players")) for p in page]
    if not players:
        sys.exit("No players found. Run scripts/seed.py first.")
    matcher = Matcher(players)
    read = written = 0
    with dynamo.Table("pursesense-comments").batch_writer(
            overwrite_by_pkeys=["comment_id", "player_id"]) as batch:
        for page in pages(dynamo.Table(args.source)):
            for c in page:
                read += 1
                for row in comment_rows(
                        matcher, c["comment_id"], c.get("video_id", ""), c.get("text", ""),
                        c.get("likes", 0), c.get("replies", 0), c.get("published_at", ""),
                        now_utc()):
                    batch.put_item(Item=row)
                    written += 1
    print(f"read {read} comments, wrote {written} rows")


if __name__ == "__main__":
    main()
