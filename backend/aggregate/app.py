"""Recalculate every dashboard view. Invoked by ingest after each run."""

import gzip
import json
import logging

from common import config, db
from common.models import now_utc, to_iso

from .build import (ALL, build_views, from_channels, hot_comments, in_window,
                    without_repeats)

log = logging.getLogger()
log.setLevel(logging.INFO)


def handler(event, context):
    players = {p["player_id"]: p for p in db.scan_all(config.PLAYERS_TABLE)}
    rows = in_window(list(db.scan_all(config.COMMENTS_TABLE)),
                     config.WINDOW_FROM, config.WINDOW_UNTIL)
    videos = db.table(config.VIDEOS_TABLE)
    started = videos.get_item(Key={"video_id": "__phase__"}).get("Item", {}).get("started", {})
    if config.CHANNEL_IDS:
        video_channels = {v["video_id"]: v.get("channel_id", "")
                          for v in db.scan_all(config.VIDEOS_TABLE)}
        rows = from_channels(rows, video_channels, config.CHANNEL_IDS)
    stored = len(rows)
    rows = without_repeats(rows)

    views = build_views(rows, players, started)
    stamp = to_iso(now_utc())
    with db.table(config.VIEWS_TABLE).batch_writer() as batch:
        for view_id, payload in views.items():
            payload.update(updated_at=stamp, window={"from": config.WINDOW_FROM,
                                                     "until": config.WINDOW_UNTIL})
            body = gzip.compress(json.dumps(payload, ensure_ascii=False).encode())
            batch.put_item(Item={"view_id": view_id, "payload": body})

    with db.table(config.SNAPSHOTS_TABLE).batch_writer() as batch:
        for point in views[ALL]["timeline"]:
            item = {k: str(v) if isinstance(v, float) else v for k, v in point.items()}
            batch.put_item(Item={"series": "auction", **item})

    videos.put_item(Item={"video_id": "__hot__", "comments": hot_comments(rows)})

    summary = {"rows_in_window": stored, "repeat_rows_dropped": stored - len(rows),
               "players_seen": len(
        views[ALL]["tones"]["all"]["players"]), "updated_at": stamp}
    log.info(json.dumps(summary))
    return summary
