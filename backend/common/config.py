"""Settings, read from environment variables set in template.yaml."""

import os

FRANCHISES_TABLE = os.environ.get("FRANCHISES_TABLE", "pursesense-franchises")
PLAYERS_TABLE = os.environ.get("PLAYERS_TABLE", "pursesense-players")
COMMENTS_TABLE = os.environ.get("COMMENTS_TABLE", "pursesense-comments")
SNAPSHOTS_TABLE = os.environ.get("SNAPSHOTS_TABLE", "pursesense-snapshots")
VIDEOS_TABLE = os.environ.get("VIDEOS_TABLE", "pursesense-videos")
VIEWS_TABLE = os.environ.get("VIEWS_TABLE", "pursesense-views")

# The comments that the dashboard measures (UTC). Default: 09:00 to 24:00 IST
# on auction day.
WINDOW_FROM = os.environ.get("WINDOW_FROM", "2026-12-16T03:30:00Z")
WINDOW_UNTIL = os.environ.get("WINDOW_UNTIL", "2026-12-16T18:30:00Z")

# Only comments on videos uploaded by these channels are measured. Empty means
# no channel filter.
CHANNEL_IDS = [c.strip() for c in os.environ.get("CHANNEL_IDS", "").split(",") if c.strip()]

# YouTube API data must not be kept longer than 30 days without a refresh.
COMMENT_TTL_DAYS = int(os.environ.get("COMMENT_TTL_DAYS", "30"))
