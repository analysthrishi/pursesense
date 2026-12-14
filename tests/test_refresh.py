from ingest.app import refresh_counts


class FakeYouTube:
    def __init__(self):
        self.sizes = []

    def get(self, endpoint, params):
        self.sizes.append(len(params["id"].split(",")))
        return {"items": []}


def test_asks_for_at_most_50_ids_at_a_time():
    youtube = FakeYouTube()
    refresh_counts(youtube, {f"id{n}": ["p"] for n in range(120)}, None)
    assert youtube.sizes == [50, 50]


def test_no_hot_comments_means_no_request():
    youtube = FakeYouTube()
    assert refresh_counts(youtube, {}, None) == 0
    assert youtube.sizes == []
