#!/usr/bin/env python3
"""Check authorized and unauthorized InfluxDB bucket access."""

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request


def required_env(name):
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def query_status(base_url, organization, bucket_name, token):
    query = (
        f"from(bucket: {json.dumps(bucket_name)})"
        ' |> range(start: -1h)'
        " |> limit(n: 1)"
    )
    url = (
        f"{base_url}/api/v2/query?"
        f"{urllib.parse.urlencode({'org': organization})}"
    )
    request = urllib.request.Request(
        url,
        data=query.encode("utf-8"),
        headers={
            "Authorization": f"Token {token}",
            "Accept": "application/csv",
            "Content-Type": "application/vnd.flux",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status
    except urllib.error.HTTPError as error:
        return error.code


def main():
    base_url = os.environ.get("INFLUX_URL", "http://localhost:8086").rstrip("/")
    organization = required_env("INFLUX_ORG")
    bucket_name = required_env("INFLUX_BUCKET")
    service_token = required_env("INFLUX_SERVICE_TOKEN")
    denied_token = required_env("INFLUX_DENIED_TOKEN")

    service_status = query_status(
        base_url, organization, bucket_name, service_token
    )
    if service_status != 200:
        raise AssertionError(
            f"Service token should query its bucket; got HTTP {service_status}"
        )
    print("PASS: service token can query the configured bucket")

    denied_status = query_status(base_url, organization, bucket_name, denied_token)
    if denied_status not in (401, 403, 404):
        raise AssertionError(
            f"Unauthorized token should be denied; got HTTP {denied_status}"
        )
    print(f"PASS: unauthorized token was denied (HTTP {denied_status})")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"FAIL: {error}", file=sys.stderr)
        sys.exit(1)
