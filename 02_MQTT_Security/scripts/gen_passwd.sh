#!/bin/sh
set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
PASSWD_FILE="$SCRIPT_DIR/passwords"
: "${MQTT_ESP32_PASSWORD:?Set a local password for esp32_salle1}"
: "${MQTT_ESP32_SALLE2_PASSWORD:?Set a local password for esp32_salle2}"
: "${MQTT_PYTHON_PASSWORD:?Set a local password for python_service}"
: "${MQTT_STREAMLIT_PASSWORD:?Set a local password for streamlit_service}"

umask 077
rm -f "$PASSWD_FILE"
if command -v mosquitto_passwd >/dev/null 2>&1; then
  mosquitto_passwd -c -b "$PASSWD_FILE" esp32_salle1 "$MQTT_ESP32_PASSWORD"
  mosquitto_passwd -b "$PASSWD_FILE" esp32_salle2 "$MQTT_ESP32_SALLE2_PASSWORD"
  mosquitto_passwd -b "$PASSWD_FILE" python_service "$MQTT_PYTHON_PASSWORD"
  mosquitto_passwd -b "$PASSWD_FILE" streamlit_service "$MQTT_STREAMLIT_PASSWORD"
elif command -v docker >/dev/null 2>&1; then
  docker run --rm --user "$(id -u):$(id -g)" \
    --entrypoint /bin/sh \
    -e MQTT_ESP32_PASSWORD \
    -e MQTT_ESP32_SALLE2_PASSWORD \
    -e MQTT_PYTHON_PASSWORD \
    -e MQTT_STREAMLIT_PASSWORD \
    -v "$SCRIPT_DIR:/work" \
    eclipse-mosquitto:2 -c '
      set -eu
      umask 077
      mosquitto_passwd -c -b /work/passwords esp32_salle1 "$MQTT_ESP32_PASSWORD"
      mosquitto_passwd -b /work/passwords esp32_salle2 "$MQTT_ESP32_SALLE2_PASSWORD"
      mosquitto_passwd -b /work/passwords python_service "$MQTT_PYTHON_PASSWORD"
      mosquitto_passwd -b /work/passwords streamlit_service "$MQTT_STREAMLIT_PASSWORD"
    '
else
  echo "Install mosquitto_passwd or start Docker to generate broker passwords." >&2
  exit 1
fi
chmod 600 "$PASSWD_FILE"
printf 'Hashed broker password file created at ignored path: %s\n' "$PASSWD_FILE"
