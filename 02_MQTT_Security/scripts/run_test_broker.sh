#!/bin/sh
set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
CONTAINER_NAME=classeair-mosquitto-test
docker run --rm --name "$CONTAINER_NAME" -p 8883:8883 \
  --user "$(id -u):$(id -g)" \
  -v "$SCRIPT_DIR:/mosquitto/config:ro" \
  -v "$SCRIPT_DIR/data:/mosquitto/data" \
  eclipse-mosquitto:2 \
  mosquitto -c /mosquitto/config/mosquitto.test.conf
