#!/bin/sh
set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
CERT_DIR="$SCRIPT_DIR/certs"
umask 077
mkdir -p "$CERT_DIR"

openssl genrsa -out "$CERT_DIR/ca.key" 3072
openssl req -x509 -new -nodes -key "$CERT_DIR/ca.key" -sha256 -days 3650 \
  -subj "/CN=ClasseAir Local Test CA" -out "$CERT_DIR/ca.crt"
openssl genrsa -out "$CERT_DIR/server.key" 2048
openssl req -new -key "$CERT_DIR/server.key" \
  -subj "/CN=localhost" -out "$CERT_DIR/server.csr"
cat > "$CERT_DIR/server.ext" <<'EOF'
subjectAltName=DNS:localhost,DNS:mosquitto
extendedKeyUsage=serverAuth
keyUsage=digitalSignature,keyEncipherment
EOF
openssl x509 -req -in "$CERT_DIR/server.csr" -CA "$CERT_DIR/ca.crt" \
  -CAkey "$CERT_DIR/ca.key" -CAcreateserial -out "$CERT_DIR/server.crt" \
  -days 825 -sha256 -extfile "$CERT_DIR/server.ext"
openssl genrsa -out "$CERT_DIR/wrong-ca.key" 2048
openssl req -x509 -new -nodes -key "$CERT_DIR/wrong-ca.key" -sha256 -days 30 \
  -subj "/CN=Wrong ClasseAir Test CA" -out "$CERT_DIR/wrong-ca.crt"
rm -f "$CERT_DIR/server.csr" "$CERT_DIR/server.ext" "$CERT_DIR/ca.srl"
printf 'Certificates generated in ignored path: %s\n' "$CERT_DIR"
