#!/usr/bin/env bash
# Generates local self-signed development certificates for Traefik TLS termination
set -euo pipefail

CERT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../docker/traefik/certs" && pwd)"
mkdir -p "$CERT_DIR"

KEY_FILE="$CERT_DIR/vantar.key"
CRT_FILE="$CERT_DIR/vantar.crt"

if [ -f "$KEY_FILE" ] && [ -f "$CRT_FILE" ]; then
    echo "Development TLS certificates already exist at $CERT_DIR"
    exit 0
fi

echo "Generating local development TLS certificate..."
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
    -keyout "$KEY_FILE" \
    -out "$CRT_FILE" \
    -subj "/CN=localhost/O=Vantar Dev/C=IN" \
    -addext "subjectAltName=DNS:localhost,IP:127.0.0.1"

chmod 600 "$KEY_FILE" 2>/dev/null || true
chmod 644 "$CRT_FILE" 2>/dev/null || true
echo "Development TLS certificate generated successfully in $CERT_DIR"
