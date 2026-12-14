import json

import pytest

from common import secrets


class FakeClient:
    def __init__(self, secret_string):
        self.secret_string = secret_string
        self.asked = []

    def get_secret_value(self, SecretId):
        self.asked.append(SecretId)
        return {"SecretString": self.secret_string}


@pytest.fixture
def stored(monkeypatch):
    def store(secret_string):
        client = FakeClient(secret_string)
        monkeypatch.setattr(secrets, "_client", lambda: client)
        monkeypatch.setenv("YOUTUBE_SECRET_ID", "test-secret")
        secrets.youtube_api_key.cache_clear()
        return client

    yield store
    secrets.youtube_api_key.cache_clear()


@pytest.mark.parametrize("secret_string", [
    "not-a-real-key",
    " not-a-real-key\n",
    json.dumps({"anyName": "not-a-real-key"}),
])
def test_reads_plain_or_one_field_json(stored, secret_string):
    stored(secret_string)
    assert secrets.youtube_api_key() == "not-a-real-key"


def test_reads_the_secret_once(stored):
    client = stored("not-a-real-key")
    secrets.youtube_api_key()
    secrets.youtube_api_key()
    assert client.asked == ["test-secret"]


@pytest.mark.parametrize("secret_string", ["", json.dumps({"a": "x", "b": "y"}), json.dumps({"a": 1})])
def test_rejects_unusable_secrets(stored, secret_string):
    stored(secret_string)
    with pytest.raises(ValueError):
        secrets.youtube_api_key()
