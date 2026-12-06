#!/usr/bin/env python3
"""Verify MQTT 5 TLS and ACL behavior against an isolated test broker."""

import os
import sys
import threading
import uuid

import paho.mqtt.client as mqtt


TEST_ROOT = "classeair/salletest"


def required_env(name):
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def make_client(username=None, password=None, *, host=None, ca_file=None):
    host = required_env("MQTT_HOST") if host is None else host
    port = int(os.environ.get("MQTT_PORT", "8883"))
    ca_file = required_env("MQTT_CA_CERT") if ca_file is None else ca_file
    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=f"classeair-security-test-{uuid.uuid4().hex[:8]}",
        protocol=mqtt.MQTTv5,
    )
    client.tls_set(ca_certs=ca_file)
    client.tls_insecure_set(False)
    if username is not None:
        client.username_pw_set(username, password)

    connected = threading.Event()
    result = {}

    def on_connect(_client, _userdata, _flags, reason_code, _properties):
        result["reason_code"] = reason_code
        connected.set()

    client.on_connect = on_connect
    client.connect(host, port, keepalive=15)
    client.loop_start()
    if not connected.wait(timeout=10):
        client.loop_stop()
        raise RuntimeError("No MQTT CONNACK received (TLS or network failure)")
    return client, result["reason_code"]


def credentials(role):
    variables = {
        "esp32_salle1": ("MQTT_ESP32_USERNAME", "MQTT_ESP32_PASSWORD"),
        "esp32_salle2": ("MQTT_ESP32_SALLE2_USERNAME", "MQTT_ESP32_SALLE2_PASSWORD"),
        "python_service": ("MQTT_PYTHON_USERNAME", "MQTT_PYTHON_PASSWORD"),
        "streamlit_service": ("MQTT_STREAMLIT_USERNAME", "MQTT_STREAMLIT_PASSWORD"),
    }
    username_name, password_name = variables[role]
    username = os.environ.get(username_name, role)
    return username, required_env(password_name)


def close_client(client):
    client.disconnect()
    client.loop_stop()


def require_success(reason_code, description):
    if reason_code.is_failure:
        raise AssertionError(f"{description} was rejected: {reason_code}")


def assert_publish_denied(role, topic):
    username, password = credentials(role)
    client, reason_code = make_client(username, password)
    try:
        require_success(reason_code, f"{role} connection")
        acknowledged = threading.Event()
        result = {}

        def on_publish(_client, _userdata, _mid, puback_reason, _properties):
            result["reason_code"] = puback_reason
            acknowledged.set()

        client.on_publish = on_publish
        info = client.publish(topic, payload="acl-test-only", qos=1)
        if info.rc != mqtt.MQTT_ERR_SUCCESS:
            raise AssertionError(f"Publish could not be sent: {info.rc}")
        if not acknowledged.wait(timeout=10):
            raise RuntimeError("Timed out waiting for the MQTT 5 PUBACK")
        if not result["reason_code"].is_failure:
            raise AssertionError(f"{role} unexpectedly published to {topic}")
    finally:
        close_client(client)


def test_authorized_publish():
    username, password = credentials("esp32_salle1")
    client, reason_code = make_client(username, password)
    try:
        require_success(reason_code, "Authorized connection")
        info = client.publish(
            f"{TEST_ROOT}/salle1/co2", payload="security-test", qos=1
        )
        info.wait_for_publish(timeout=10)
        if not info.is_published() or info.rc != mqtt.MQTT_ERR_SUCCESS:
            raise AssertionError("Authorized test-topic publish did not complete")
    finally:
        close_client(client)


def test_forbidden_room_publish():
    assert_publish_denied("esp32_salle1", f"{TEST_ROOT}/salle2/co2")


def test_hash_subscription_cannot_read_other_rooms():
    username, password = credentials("esp32_salle1")
    subscriber, reason_code = make_client(username, password)
    require_success(reason_code, "ESP32 connection")
    received_topics = []
    received = threading.Event()
    subscribed = threading.Event()
    subscription = {}

    def on_message(_client, _userdata, message):
        received_topics.append(message.topic)
        received.set()

    def on_subscribe(_client, _userdata, _mid, reason_codes, _properties):
        subscription["reason_codes"] = reason_codes
        subscribed.set()

    subscriber.on_message = on_message
    subscriber.on_subscribe = on_subscribe
    try:
        subscriber.subscribe("#", qos=1)
        if not subscribed.wait(timeout=10):
            raise RuntimeError("Timed out waiting for SUBACK")
        if any(code.is_failure for code in subscription["reason_codes"]):
            return

        publisher_user, publisher_password = credentials("streamlit_service")
        publisher, publisher_reason = make_client(
            publisher_user, publisher_password
        )
        try:
            require_success(publisher_reason, "Streamlit connection")
            forbidden_topic = f"{TEST_ROOT}/salle2/commande"
            info = publisher.publish(
                forbidden_topic, payload="forbidden-room-test", qos=1
            )
            info.wait_for_publish(timeout=10)
            if not info.is_published():
                raise AssertionError("Cross-room control publish did not complete")
            if received.wait(timeout=1):
                raise AssertionError(
                    f"ESP32 received an unauthorized topic: {received_topics[-1]}"
                )

            allowed_topic = f"{TEST_ROOT}/salle1/commande"
            info = publisher.publish(
                allowed_topic, payload="authorized-room-test", qos=1
            )
            info.wait_for_publish(timeout=10)
            if not info.is_published():
                raise AssertionError("Authorized control publish did not complete")
            if not received.wait(timeout=5):
                raise AssertionError("ESP32 did not receive its authorized topic")
            if received_topics != [allowed_topic]:
                raise AssertionError(
                    f"Wildcard subscription exposed unauthorized topics: {received_topics}"
                )
        finally:
            close_client(publisher)
    finally:
        close_client(subscriber)


def test_streamlit_cannot_publish_measurements():
    assert_publish_denied(
        "streamlit_service", f"{TEST_ROOT}/salle1/co2"
    )


def test_python_cannot_publish_commands():
    assert_publish_denied(
        "python_service", f"{TEST_ROOT}/salle1/commande"
    )


def _expect_tls_rejection(host, ca_file):
    username, password = credentials("esp32_salle1")
    client = None
    try:
        client, reason_code = make_client(
            username, password, host=host, ca_file=ca_file
        )
        if not reason_code.is_failure:
            raise AssertionError("TLS connection unexpectedly succeeded")
    except (OSError, RuntimeError):
        return
    finally:
        if client is not None:
            close_client(client)


def test_bad_hostname_rejected():
    _expect_tls_rejection("127.0.0.1", required_env("MQTT_CA_CERT"))


def test_bad_ca_rejected():
    _expect_tls_rejection(
        required_env("MQTT_HOST"), required_env("MQTT_WRONG_CA_CERT")
    )


def test_streamlit_command_reaches_only_its_room():
    room1_user, room1_password = credentials("esp32_salle1")
    room2_user, room2_password = credentials("esp32_salle2")
    streamlit_user, streamlit_password = credentials("streamlit_service")
    room1, room1_connack = make_client(room1_user, room1_password)
    room2, room2_connack = make_client(room2_user, room2_password)
    streamlit, streamlit_connack = make_client(streamlit_user, streamlit_password)
    received_room1 = threading.Event()
    received_room2 = threading.Event()
    topic1 = f"{TEST_ROOT}/salle1/commande"
    topic2 = f"{TEST_ROOT}/salle2/commande"
    try:
        require_success(room1_connack, "Salle 1 ESP32 connection")
        require_success(room2_connack, "Salle 2 ESP32 connection")
        require_success(streamlit_connack, "Streamlit connection")
        room1.message_callback_add(
            topic1, lambda _client, _userdata, _message: received_room1.set()
        )
        room2.message_callback_add(
            topic2, lambda _client, _userdata, _message: received_room2.set()
        )
        acknowledgements = {}

        def subscribe_callback(name):
            def on_subscribe(_client, _userdata, _mid, reason_codes, _properties):
                acknowledgements[name] = reason_codes
                acknowledgements[f"{name}_event"].set()
            return on_subscribe

        for name, client, topic in (
            ("room1", room1, topic1),
            ("room2", room2, topic2),
        ):
            acknowledgements[f"{name}_event"] = threading.Event()
            client.on_subscribe = subscribe_callback(name)
            client.subscribe(topic, qos=1)
        for name in ("room1", "room2"):
            if not acknowledgements[f"{name}_event"].wait(timeout=10):
                raise RuntimeError(f"Timed out subscribing {name}")
            if any(code.is_failure for code in acknowledgements[name]):
                raise AssertionError(f"Subscription rejected for {name}")

        info = streamlit.publish(topic1, payload="test-command", qos=1)
        info.wait_for_publish(timeout=10)
        if not info.is_published():
            raise AssertionError("Streamlit command publish did not complete")
        if not received_room1.wait(timeout=5):
            raise AssertionError("Salle 1 did not receive its command")
        if received_room2.wait(timeout=1):
            raise AssertionError("Salle 2 received Salle 1's command")
    finally:
        close_client(room1)
        close_client(room2)
        close_client(streamlit)


def test_anonymous_connection_rejected():
    client, reason_code = make_client()
    try:
        if not reason_code.is_failure:
            raise AssertionError("Anonymous connection was unexpectedly accepted")
    finally:
        close_client(client)


def main():
    tests = (
        ("authorized test-topic publish", test_authorized_publish),
        ("cross-room publish rejected", test_forbidden_room_publish),
        (
            "wildcard subscription cannot read other rooms",
            test_hash_subscription_cannot_read_other_rooms,
        ),
        ("Streamlit measurement publish rejected", test_streamlit_cannot_publish_measurements),
        ("Python command publish rejected", test_python_cannot_publish_commands),
        ("wrong TLS hostname rejected", test_bad_hostname_rejected),
        ("wrong CA rejected", test_bad_ca_rejected),
        ("command delivered only to the intended room", test_streamlit_command_reaches_only_its_room),
        ("anonymous connection rejected", test_anonymous_connection_rejected),
    )
    failures = 0
    for description, test in tests:
        try:
            test()
        except Exception as error:
            failures += 1
            print(f"FAIL: {description}: {error}", file=sys.stderr)
        else:
            print(f"PASS: {description}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
