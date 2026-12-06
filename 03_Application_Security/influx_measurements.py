#!/usr/bin/env python3
"""Read the latest validated measurement from the configured InfluxDB bucket."""

from __future__ import annotations

import json
import os
from datetime import datetime
from typing import Any

from influxdb_client import InfluxDBClient


MEASUREMENT_NAME = "classeair_measurements"


def _required_env(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def measurement_from_record(record: Any) -> dict[str, object]:
    values = record.values
    timestamp = record.get_time()
    required_fields = ("co2", "temperature", "humidity")
    if timestamp is None or any(values.get(field) is None for field in required_fields):
        raise ValueError("InfluxDB returned an incomplete measurement")

    measurement: dict[str, object] = {
        "room": values.get("room"),
        "co2": values["co2"],
        "temperature": values["temperature"],
        "humidity": values["humidity"],
        "received_at": timestamp.timestamp(),
    }
    if values.get("estimate") is not None:
        measurement["estimate"] = values["estimate"]
    return measurement


def read_latest_measurement() -> dict[str, object] | None:
    url = os.environ.get("INFLUX_URL", "http://localhost:8086").rstrip("/")
    organization = _required_env("INFLUX_ORG")
    bucket = _required_env("INFLUX_BUCKET")
    token = os.environ.get("INFLUX_READ_TOKEN") or _required_env(
        "INFLUX_SERVICE_TOKEN"
    )
    query = (
        f"from(bucket: {json.dumps(bucket)})"
        " |> range(start: -24h)"
        f' |> filter(fn: (r) => r._measurement == "{MEASUREMENT_NAME}")'
        ' |> filter(fn: (r) => r._field == "co2" or r._field == "temperature"'
        ' or r._field == "humidity" or r._field == "estimate")'
        ' |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")'
        " |> group(columns: [])"
        ' |> sort(columns: ["_time"], desc: true)'
        " |> limit(n: 1)"
    )

    with InfluxDBClient(url=url, token=token, org=organization) as client:
        tables = client.query_api().query(query=query, org=organization)
        records = [record for table in tables for record in table.records]
    if not records:
        return None
    return measurement_from_record(records[0])
