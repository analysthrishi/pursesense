from aggregate.build import from_channels

ROWS = [
    {"comment_id": "a", "video_id": "v1"},
    {"comment_id": "b", "video_id": "v2"},
    {"comment_id": "c", "video_id": "v3"},
    {"comment_id": "d", "video_id": "unknown"},
]
CHANNELS = {"v1": "UC_LISTED", "v2": "UC_OTHER", "v3": ""}


def ids(rows):
    return [r["comment_id"] for r in rows]


def test_keeps_only_listed_channels():
    assert ids(from_channels(ROWS, CHANNELS, ["UC_LISTED"])) == ["a"]


def test_drops_videos_with_no_known_channel():
    kept = ids(from_channels(ROWS, CHANNELS, ["UC_LISTED", "UC_OTHER"]))
    assert kept == ["a", "b"]


def test_empty_list_turns_filter_off():
    assert from_channels(ROWS, CHANNELS, []) == ROWS
