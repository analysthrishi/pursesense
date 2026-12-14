"""Compare the keyword tone rules with hand-marked comments.

Usage: python scripts/eval_labels.py PATH_TO/answer_sheet.csv [--misses]
"""

import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from labelling.tone import tone_of  # noqa: E402

HUMAN = {"positive": "Positive", "neutral": "Neutral", "negative": "Negative"}


def evaluate(path):
    with open(path, encoding="utf-8-sig", newline="") as handle:
        rows = [r for r in csv.DictReader(handle) if r["my_sentiment"].strip().lower() in HUMAN]
    pairs = [(HUMAN[r["my_sentiment"].strip().lower()], tone_of(r["comment"]), r["comment"])
             for r in rows]
    return pairs


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("sheet")
    parser.add_argument("--misses", action="store_true")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    pairs = evaluate(args.sheet)
    right = sum(human == ours for human, ours, _ in pairs)
    print(f"tone agreement: {right}/{len(pairs)} = {right / len(pairs):.0%}")
    common = Counter(human for human, _, _ in pairs).most_common(1)[0]
    print(f"always guessing {common[0]} would score {common[1] / len(pairs):.0%}")
    for (human, ours), count in sorted(Counter((h, o) for h, o, _ in pairs).items()):
        print(f"  marked {human:8} labelled {ours:8} {count}")
    if args.misses:
        for human, ours, text in pairs:
            if human != ours:
                print(f"[{human} -> {ours}] {' '.join(text.split())[:140]}")


if __name__ == "__main__":
    main()
