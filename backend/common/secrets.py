"""The YouTube API key, read from AWS Secrets Manager. Never log it.

The secret may be the bare key or JSON with a single field. It is cached for
the life of the Lambda container, so a changed key is picked up on the next
cold start.
"""

import json
import os
from functools import lru_cache


def _client():
    import boto3

    return boto3.client("secretsmanager")


def _key_from(secret_string):
    try:
        value = json.loads(secret_string)
    except ValueError:
        value = secret_string
    if isinstance(value, dict):
        if len(value) != 1:
            raise ValueError("the YouTube key secret must hold exactly one field")
        value = next(iter(value.values()))
    key = value.strip() if isinstance(value, str) else ""
    if not key:
        raise ValueError("the YouTube key secret is empty or not text")
    return key


@lru_cache(maxsize=1)
def youtube_api_key():
    response = _client().get_secret_value(SecretId=os.environ["YOUTUBE_SECRET_ID"])
    return _key_from(response["SecretString"])
