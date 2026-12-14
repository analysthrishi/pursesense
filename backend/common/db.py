"""DynamoDB helpers. boto3 is imported lazily so pure logic tests need no AWS."""

_resource = None


def table(name):
    global _resource
    if _resource is None:
        import boto3
        from botocore.config import Config

        _resource = boto3.resource(
            "dynamodb", config=Config(retries={"total_max_attempts": 8, "mode": "adaptive"}))
    return _resource.Table(name)


def scan_all(name, **kwargs):
    """Every item in a table, across all pages."""
    target = table(name)
    while True:
        page = target.scan(**kwargs)
        yield from page.get("Items", [])
        if "LastEvaluatedKey" not in page:
            return
        kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]
