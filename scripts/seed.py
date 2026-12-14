"""Load data/franchises.json and data/players.json into DynamoDB.

Usage: python scripts/seed.py [--region eu-west-2]
"""

import argparse
import json
from decimal import Decimal
from pathlib import Path

import boto3

DATA = Path(__file__).resolve().parents[1] / "data"


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"), parse_float=Decimal)


def write(table, items):
    with table.batch_writer() as batch:
        for item in items:
            batch.put_item(Item=item)
    print(f"{table.name}: {len(items)} items")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--region", default="eu-west-2")
    args = parser.parse_args()
    dynamo = boto3.resource("dynamodb", region_name=args.region)
    write(dynamo.Table("pursesense-franchises"), load("franchises.json"))
    write(dynamo.Table("pursesense-players"), load("players.json"))


if __name__ == "__main__":
    main()
