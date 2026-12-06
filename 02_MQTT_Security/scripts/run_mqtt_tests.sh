#!/bin/sh
set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
command -v docker >/dev/null 2>&1 || { echo "docker is required" >&2; exit 1; }
PYTHON=${PYTHON:-python3}

"$SCRIPT_DIR/scripts/gen_certs.sh"
"$SCRIPT_DIR/scripts/gen_passwd.sh"
CONTAINER_NAME=classeair-mosquitto-test
docker run -d --name "$CONTAINER_NAME" -p 8883:8883 \
  --user "$(id -u):$(id -g)" \
  -v "$SCRIPT_DIR:/mosquitto/config:ro" \
  -v "$SCRIPT_DIR/data:/mosquitto/data" \
  eclipse-mosquitto:2 \
  mosquitto -c /mosquitto/config/mosquitto.test.conf
started=1
cleanup() {
  if [ "${started:-0}" -eq 1 ]; then
    docker rm -f "$CONTAINER_NAME" >/dev/null 2>&1 || true
  fi
}
trap cleanup EXIT HUP INT TERM

ready=0
attempt=0
while [ "$attempt" -lt 30 ]; do
  if docker logs "$CONTAINER_NAME" 2>&1 | grep -q "Opening ipv4 listen socket on port 8883"; then
    ready=1
    break
  fi
  attempt=$((attempt + 1))
  sleep 1
done
if [ "$ready" -ne 1 ]; then
  docker logs "$CONTAINER_NAME" >&2
  echo "Test broker did not become ready" >&2
  exit 1
fi

export MQTT_HOST=localhost
export MQTT_PORT=8883
export MQTT_CA_CERT="$SCRIPT_DIR/certs/ca.crt"
export MQTT_WRONG_CA_CERT="$SCRIPT_DIR/certs/wrong-ca.crt"
"$PYTHON" "$SCRIPT_DIR/mqtt_test.py"
