"""Runs every 3 minutes: find auction videos, read new comments, label and save.

Adapted from the earlier collector. No usernames are stored.
"""

import json
import logging
import os

from common import config, db, secrets
from common.models import now_utc, parse_iso, to_iso
from labelling.players import Matcher
from labelling.rows import comment_rows

from .quota import Quota, QuotaStop
from .youtube import YouTube, YouTubeError

log = logging.getLogger()
log.setLevel(logging.INFO)


def _list(name, default, separator):
    return [v.strip() for v in os.environ.get(name, default).split(separator) if v.strip()]


SEARCH_QUERIES = _list("SEARCH_QUERIES", "IPL 2027 auction|IPL auction 2027 live", "|")
TEAM_QUERIES = _list("TEAM_QUERIES", "|".join(
    f"{t} auction 2027" for t in ["RCB", "CSK", "MI", "KKR", "SRH", "RR", "DC", "PBKS", "GT", "LSG"]), "|")
CHANNEL_IDS = _list("CHANNEL_IDS", "", ",")
TITLE_WORDS = _list("TITLE_WORDS", "auction|squad|retain|signing|sold", "|")
PUBLISHED_AFTER = os.environ.get("PUBLISHED_AFTER", "2026-12-01T00:00:00Z")
SEARCH_EVERY_HOURS = float(os.environ.get("SEARCH_EVERY_HOURS", "1"))
TEAM_SEARCH_EVERY_HOURS = float(os.environ.get("TEAM_SEARCH_EVERY_HOURS", "6"))
CHANNEL_EVERY_HOURS = float(os.environ.get("CHANNEL_EVERY_HOURS", "1"))
RUN_COMMENT_UNITS = int(os.environ.get("RUN_COMMENT_UNITS", "16"))
PAGES_PER_VIDEO = int(os.environ.get("PAGES_PER_VIDEO", "2"))
ACTIVE_DAYS = int(os.environ.get("ACTIVE_DAYS", "10"))
AGGREGATE_FUNCTION = os.environ.get("AGGREGATE_FUNCTION", "")
STOP_MS_LEFT = 20000


def hours_since(stamp):
    return (now_utc() - parse_iso(stamp)).total_seconds() / 3600 if stamp else float("inf")


def add_video(videos, known, video_id, snippet):
    if video_id in known:
        channel_id = snippet.get("channelId", "")
        if channel_id and not known[video_id].get("channel_id"):
            # videos saved before channel filtering existed get their channel now
            videos.update_item(Key={"video_id": video_id},
                               UpdateExpression="SET channel_id = :c",
                               ExpressionAttributeValues={":c": channel_id})
            known[video_id]["channel_id"] = channel_id
        return 0
    item = {
        "video_id": video_id,
        "title": snippet.get("title", ""),
        "published_at": snippet.get("publishedAt", ""),
        "channel_id": snippet.get("channelId", ""),
        "added_at": to_iso(now_utc()),
    }
    videos.put_item(Item=item)
    known[video_id] = item
    return 1


def search_videos(youtube, videos, known, queries):
    added = 0
    for query in queries:
        data = youtube.get("search", {
            "part": "snippet", "q": query, "type": "video", "order": "relevance",
            "publishedAfter": PUBLISHED_AFTER, "maxResults": 25, "regionCode": "IN",
        }, "search")
        for item in data.get("items", []):
            added += add_video(videos, known, item["id"]["videoId"], item["snippet"])
    return added


def channel_videos(youtube, videos, known):
    added = 0
    data = youtube.get("channels", {"part": "contentDetails", "id": ",".join(CHANNEL_IDS[:50])})
    for channel in data.get("items", []):
        uploads = channel["contentDetails"]["relatedPlaylists"]["uploads"]
        page = youtube.get("playlistItems",
                           {"part": "snippet", "playlistId": uploads, "maxResults": 25})
        for item in page.get("items", []):
            snippet = item["snippet"]
            title = snippet.get("title", "").lower()
            if snippet.get("publishedAt", "") < PUBLISHED_AFTER:
                continue
            if TITLE_WORDS and not any(word in title for word in TITLE_WORDS):
                continue
            added += add_video(videos, known, snippet["resourceId"]["videoId"], snippet)
    return added


def rows_from_thread(matcher, video_id, thread, now):
    top = thread["snippet"]["topLevelComment"]
    snippet = top["snippet"]
    return comment_rows(
        matcher, top["id"], video_id,
        snippet.get("textOriginal") or snippet.get("textDisplay") or "",
        snippet.get("likeCount", 0), thread["snippet"].get("totalReplyCount", 0),
        snippet.get("publishedAt", ""), now)


def read_video(youtube, matcher, video, comments, videos):
    """Save comments newer than the last visit; resume if cut short."""
    video_id = video["video_id"]
    seen = video.get("newest_comment_at", "")
    token = video.get("new_token") or None
    newest = (video.get("new_newest") if token else "") or seen
    saved, done = 0, False
    try:
        with comments.batch_writer(overwrite_by_pkeys=["comment_id", "player_id"]) as batch:
            for _ in range(PAGES_PER_VIDEO):
                params = {"part": "snippet", "videoId": video_id, "maxResults": 100,
                          "order": "time", "textFormat": "plainText"}
                if token:
                    params["pageToken"] = token
                data = youtube.get("commentThreads", params, "comments")
                reached_old = False
                for thread in data.get("items", []):
                    published = thread["snippet"]["topLevelComment"]["snippet"].get("publishedAt", "")
                    if seen and published < seen:
                        reached_old = True
                        break
                    for row in rows_from_thread(matcher, video_id, thread, now_utc()):
                        batch.put_item(Item=row)
                    saved += 1
                    newest = max(newest, published)
                token = data.get("nextPageToken")
                if reached_old or not token:
                    token, done = None, True
                    break
    finally:
        # A first visit keeps only the newest pages. Later visits move the mark
        # up only when there is no gap below it.
        if not seen:
            token, done = None, True
        videos.update_item(
            Key={"video_id": video_id},
            UpdateExpression=("SET last_checked = :t, newest_comment_at = :n, "
                              "new_token = :nt, new_newest = :nn, last_new = :c"),
            ExpressionAttributeValues={
                ":t": to_iso(now_utc()), ":n": newest if done else seen,
                ":nt": token or "", ":nn": newest if token else "", ":c": saved,
            },
        )
    return saved


def reading_order(videos):
    """Alternate between the busiest videos and the ones waiting longest."""
    # With channels configured, read only videos uploaded by those channels
    active = [v for v in videos
              if not v.get("disabled")
              and (not CHANNEL_IDS or v.get("channel_id") in CHANNEL_IDS)
              and hours_since(v.get("published_at") or v.get("added_at")) <= ACTIVE_DAYS * 24]
    waiting = sorted(active, key=lambda v: v.get("last_checked", ""))
    busy = sorted((v for v in active if v.get("last_new")),
                  key=lambda v: (-int(v["last_new"]), v.get("last_checked", "")))
    ordered, used = [], set()
    for pair in zip(busy + [None] * len(waiting), waiting):
        for video in pair:
            if video and video["video_id"] not in used:
                used.add(video["video_id"])
                ordered.append(video)
    return ordered


def refresh_counts(youtube, hot, comments):
    """Update likes and replies: a first read usually sees both near zero."""
    ids = list(hot)[:100]
    updated = 0
    threads = []
    for start in range(0, len(ids), 50):  # 50 ids is the most one request takes
        data = youtube.get("commentThreads", {
            "part": "snippet", "id": ",".join(ids[start:start + 50]), "textFormat": "plainText"})
        threads += data.get("items", [])
    for thread in threads:
        top = thread["snippet"]["topLevelComment"]
        for player_id in hot.get(top["id"], []):
            comments.update_item(
                Key={"comment_id": top["id"], "player_id": player_id},
                UpdateExpression="SET like_count = :l, reply_count = :r",
                ExpressionAttributeValues={
                    ":l": int(top["snippet"].get("likeCount", 0)),
                    ":r": int(thread["snippet"].get("totalReplyCount", 0)),
                },
            )
        updated += 1
    return updated


def handler(event, context):
    videos = db.table(config.VIDEOS_TABLE)
    comments = db.table(config.COMMENTS_TABLE)
    matcher = Matcher(list(db.scan_all(config.PLAYERS_TABLE)))
    items = {i["video_id"]: i for i in db.scan_all(config.VIDEOS_TABLE)}
    state = items.get("__state__", {"video_id": "__state__"})
    known = {k: v for k, v in items.items() if not k.startswith("__")}
    quota = Quota(videos, RUN_COMMENT_UNITS)
    youtube = YouTube(secrets.youtube_api_key, quota)
    summary = {"new_videos": 0, "videos_checked": 0, "comments_saved": 0,
               "refreshed": 0, "stopped": None}

    try:
        if hours_since(state.get("last_search_at")) >= SEARCH_EVERY_HOURS:
            state["last_search_at"] = to_iso(now_utc())
            summary["new_videos"] += search_videos(youtube, videos, known, SEARCH_QUERIES)
        if TEAM_QUERIES and hours_since(state.get("last_team_search_at")) >= TEAM_SEARCH_EVERY_HOURS:
            state["last_team_search_at"] = to_iso(now_utc())
            summary["new_videos"] += search_videos(youtube, videos, known, TEAM_QUERIES)
        if CHANNEL_IDS and hours_since(state.get("last_channel_at")) >= CHANNEL_EVERY_HOURS:
            state["last_channel_at"] = to_iso(now_utc())
            summary["new_videos"] += channel_videos(youtube, videos, known)
    except QuotaStop as stop:
        summary["stopped"] = str(stop)
    finally:
        videos.put_item(Item=state)

    try:
        try:
            summary["refreshed"] = refresh_counts(
                youtube, items.get("__hot__", {}).get("comments", {}), comments)
        except YouTubeError as error:  # stale counts must not stop new comments
            log.warning("counts not refreshed: %s", error)
        for video in reading_order(known.values()):
            if context and context.get_remaining_time_in_millis() < STOP_MS_LEFT:
                summary["stopped"] = "Lambda time nearly up"
                break
            try:
                summary["comments_saved"] += read_video(youtube, matcher, video, comments, videos)
                summary["videos_checked"] += 1
            except YouTubeError as error:
                if error.reason in ("commentsDisabled", "videoNotFound", "forbidden") or error.status == 404:
                    videos.update_item(
                        Key={"video_id": video["video_id"]},
                        UpdateExpression="SET disabled = :r",
                        ExpressionAttributeValues={":r": error.reason or str(error.status)})
                elif error.reason == "invalidPageToken":
                    videos.update_item(
                        Key={"video_id": video["video_id"]},
                        UpdateExpression="SET new_token = :e",
                        ExpressionAttributeValues={":e": ""})
                else:
                    log.warning("skipped %s: %s", video["video_id"], error)
    except QuotaStop as stop:
        summary["stopped"] = str(stop)

    summary.update(units_this_run=quota.used_this_run, units_today=quota.used_today,
                   searches_today=quota.searches_today)
    log.info(json.dumps(summary))

    if AGGREGATE_FUNCTION:
        import boto3

        boto3.client("lambda").invoke(FunctionName=AGGREGATE_FUNCTION, InvocationType="Event")
    return summary
