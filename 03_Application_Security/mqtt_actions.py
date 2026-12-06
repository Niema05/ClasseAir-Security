import json
import os
import re
import threading
import time
import uuid

import paho.mqtt.client as mqtt


def _required_env(name):
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def send_led_command(state):
    if state not in ("on", "off"):
        raise ValueError("state must be 'on' or 'off'")
    room = os.environ.get("MQTT_ROOM", "salle1")
    if not re.fullmatch(r"[a-z0-9_-]+", room):
        raise ValueError("MQTT_ROOM contains unsupported characters")

    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=f"classeair-streamlit-{uuid.uuid4().hex[:8]}",
        protocol=mqtt.MQTTv5,
    )
    client.tls_set(ca_certs=_required_env("MQTT_CA_CERT"))
    client.tls_insecure_set(False)
    client.username_pw_set(
        os.environ.get("MQTT_STREAMLIT_USERNAME", "streamlit_service"),
        _required_env("MQTT_STREAMLIT_PASSWORD"),
    )

    connected = threading.Event()
    result = {}

    def on_connect(_client, _userdata, _flags, reason_code, _properties):
        result["reason_code"] = reason_code
        connected.set()

    client.on_connect = on_connect
    loop_started = False
    try:
        client.connect(
            _required_env("MQTT_HOST"),
            int(os.environ.get("MQTT_PORT", "8883")),
            keepalive=15,
        )
        client.loop_start()
        loop_started = True
        if not connected.wait(timeout=10):
            raise RuntimeError("Timed out connecting to MQTT broker")
        if result["reason_code"].is_failure:
            raise RuntimeError("MQTT broker refused the connection")
        command = {
            "id": uuid.uuid4().hex,
            "timestamp": time.time(),
            "origin": "manual_remote",
            "state": state,
        }
        info = client.publish(
            f"classeair/{room}/commande",
            payload=json.dumps(command),
            qos=1,
        )
        if info.rc != mqtt.MQTT_ERR_SUCCESS:
            raise RuntimeError("MQTT command could not be sent")
        info.wait_for_publish(timeout=10)
        if not info.is_published():
            raise RuntimeError("MQTT command publish was not acknowledged")
    except (OSError, mqtt.MQTTException) as error:
        raise RuntimeError("MQTT command connection or publish failed") from error
    finally:
        if loop_started:
            client.disconnect()
            client.loop_stop()
