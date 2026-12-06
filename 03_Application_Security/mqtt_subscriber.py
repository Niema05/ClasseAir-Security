#!/usr/bin/env python3
"""Receive validated MQTT measurements and persist them to InfluxDB."""

from __future__ import annotations

import json
import logging
import math
import os
import re
import sys
import threading
import time
from datetime import datetime, timezone
from numbers import Real
from pathlib import Path

import paho.mqtt.client as mqtt
from paho.mqtt.packettypes import PacketTypes
from paho.mqtt.properties import Properties
from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.exceptions import InfluxDBError
from influxdb_client.client.write_api import SYNCHRONOUS


ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR / "04_Availability"))

from sensor_validation import SensorValidator


LOGGER = logging.getLogger("classeair.mqtt_subscriber")
MEASUREMENT_TOPIC = "classeair/+/mesures"
MEASUREMENT_TOPIC_PATTERN = re.compile(
    r"classeair/(?:salletest/)?(salle[1-9][0-9]*)/mesures"
)
ALLOWED_TOPIC_FILTERS = {
    "classeair/+/mesures",
    "classeair/salletest/+/mesures",
}


def required_env(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def _is_finite_number(value: object) -> bool:
    if not isinstance(value, Real) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def parse_measurement(
    topic: str, payload: bytes, *, received_at: float | None = None
) -> dict[str, object]:
    match = MEASUREMENT_TOPIC_PATTERN.fullmatch(topic)
    if match is None:
        raise ValueError("unexpected measurement topic")

    try:
        decoded = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("payload must be valid UTF-8 JSON") from error
    if not isinstance(decoded, dict):
        raise ValueError("payload must be a JSON object")
    schema_version = decoded.get("schema_version")
    if (
        not isinstance(schema_version, int)
        or isinstance(schema_version, bool)
        or schema_version != 1
    ):
        raise ValueError("unsupported schema_version")

    room = match.group(1)
    if decoded.get("room") != room:
        raise ValueError("payload room does not match the MQTT topic")

    values = (decoded.get("co2"), decoded.get("temperature"), decoded.get("humidity"))
    valid, reason = SensorValidator().validate(*values)
    if not valid:
        raise ValueError(f"invalid sensor values: {reason}")

    received_at = time.time() if received_at is None else received_at
    if not _is_finite_number(received_at) or received_at < 0:
        raise ValueError("received_at must be a finite non-negative timestamp")

    measurement: dict[str, object] = {
        "room": room,
        "co2": float(values[0]),
        "temperature": float(values[1]),
        "humidity": float(values[2]),
        "received_at": float(received_at),
    }

    estimate = decoded.get("estimate")
    if estimate is not None:
        if not _is_finite_number(estimate) or not 0 < estimate <= 120:
            raise ValueError("estimate must be a finite value between 0 and 120")
        measurement["estimate"] = float(estimate)

    sequence = decoded.get("sequence")
    if sequence is not None:
        if not isinstance(sequence, int) or isinstance(sequence, bool) or sequence < 0:
            raise ValueError("sequence must be a non-negative integer")
        measurement["sequence"] = sequence

    return measurement


def measurement_point(measurement: dict[str, object]) -> Point:
    point = (
        Point("classeair_measurements")
        .tag("room", str(measurement["room"]))
        .field("co2", float(measurement["co2"]))
        .field("temperature", float(measurement["temperature"]))
        .field("humidity", float(measurement["humidity"]))
        .time(
            datetime.fromtimestamp(float(measurement["received_at"]), timezone.utc),
            WritePrecision.NS,
        )
    )
    if "estimate" in measurement:
        point = point.field("estimate", float(measurement["estimate"]))
    if "sequence" in measurement:
        point = point.field("sequence", int(measurement["sequence"]))
    return point


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    host = required_env("MQTT_HOST")
    ca_cert = required_env("MQTT_CA_CERT")
    username = os.environ.get("MQTT_PYTHON_USERNAME", "python_service")
    password = required_env("MQTT_PYTHON_PASSWORD")
    influx_url = os.environ.get("INFLUX_URL", "http://localhost:8086").rstrip("/")
    influx_org = required_env("INFLUX_ORG")
    influx_bucket = required_env("INFLUX_BUCKET")
    influx_token = required_env("INFLUX_WRITE_TOKEN")
    topic = os.environ.get("MQTT_MEASUREMENTS_TOPIC", MEASUREMENT_TOPIC)
    if topic not in ALLOWED_TOPIC_FILTERS:
        raise ValueError("MQTT_MEASUREMENTS_TOPIC is not an allowed filter")
    port = int(os.environ.get("MQTT_PORT", "8883"))
    if not 1 <= port <= 65535:
        raise ValueError("MQTT_PORT must be between 1 and 65535")

    with InfluxDBClient(url=influx_url, token=influx_token, org=influx_org) as influx:
        write_api = influx.write_api(write_options=SYNCHRONOUS)
        failure = threading.Event()
        client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id="classeair-python-subscriber",
            protocol=mqtt.MQTTv5,
            manual_ack=True,
        )
        client.tls_set(ca_certs=ca_cert)
        client.tls_insecure_set(False)
        client.username_pw_set(username, password)

        def on_connect(_client, _userdata, _flags, reason_code, _properties):
            if reason_code.is_failure:
                LOGGER.error("MQTT broker refused the subscriber connection")
                failure.set()
                client.disconnect()
                return
            result, _message_id = client.subscribe(topic, qos=1)
            if result != mqtt.MQTT_ERR_SUCCESS:
                LOGGER.error("Could not subscribe to %s (result %s)", topic, result)
                failure.set()
                client.disconnect()

        def on_subscribe(
            _client, _userdata, _message_id, reason_codes, _properties
        ):
            if any(reason_code.is_failure for reason_code in reason_codes):
                LOGGER.error("MQTT broker denied subscription to %s", topic)
                failure.set()
                client.disconnect()
            else:
                LOGGER.info("Subscribed to %s", topic)

        def on_message(_client, _userdata, message):
            try:
                measurement = parse_measurement(message.topic, message.payload)
            except ValueError as error:
                LOGGER.warning("Discarding invalid measurement: %s", error)
                if (
                    message.qos
                    and client.ack(message.mid, message.qos) != mqtt.MQTT_ERR_SUCCESS
                ):
                    LOGGER.error("Could not acknowledge invalid MQTT message")
                    failure.set()
                    client.disconnect()
                return
            try:
                write_api.write(
                    bucket=influx_bucket,
                    org=influx_org,
                    record=measurement_point(measurement),
                )
            except (InfluxDBError, OSError) as error:
                LOGGER.error("Could not store MQTT measurement in InfluxDB: %s", error)
                failure.set()
                client.disconnect()
                return
            if (
                message.qos
                and client.ack(message.mid, message.qos) != mqtt.MQTT_ERR_SUCCESS
            ):
                LOGGER.error("Could not acknowledge stored MQTT measurement")
                failure.set()
                client.disconnect()
                return
            LOGGER.info(
                "Stored measurement for %s (sequence %s)",
                measurement["room"],
                measurement.get("sequence", "unknown"),
            )

        client.on_connect = on_connect
        client.on_subscribe = on_subscribe
        client.on_message = on_message

        try:
            connect_properties = Properties(PacketTypes.CONNECT)
            connect_properties.SessionExpiryInterval = 86_400
            client.connect(
                host,
                port,
                keepalive=30,
                clean_start=False,
                properties=connect_properties,
            )
            loop_result = client.loop_forever()
            if failure.is_set():
                raise RuntimeError(
                    "subscriber stopped after a connection or storage error"
                )
            if loop_result != mqtt.MQTT_ERR_SUCCESS:
                raise RuntimeError(f"MQTT network loop stopped with code {loop_result}")
        finally:
            client.disconnect()
            write_api.close()
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (
        InfluxDBError,
        mqtt.MQTTException,
        OSError,
        RuntimeError,
        ValueError,
    ) as error:
        print(f"Subscriber stopped: {error}", file=sys.stderr)
        raise SystemExit(1) from error
