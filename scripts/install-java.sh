#!/usr/bin/env bash
# Descarga un JDK portable dentro de $MC_HOME/java (sin sudo).
# Uso: install-java.sh [25]   (por defecto 25, necesario para Minecraft 26.x)
set -euo pipefail

MC_HOME="${MC_HOME:-$HOME/minecraft}"
VERSION="${1:-25}"
DEST="$MC_HOME/java"
mkdir -p "$DEST"

if compgen -G "$DEST/jdk-${VERSION}*/bin/java" >/dev/null 2>&1; then
    echo "JDK $VERSION ya instalado en $DEST"
    ls -d "$DEST"/jdk-${VERSION}*/bin/java | head -1
    exit 0
fi

command -v curl >/dev/null 2>&1 || { echo "Falta curl" >&2; exit 1; }
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
URL="https://api.adoptium.net/v3/binary/latest/${VERSION}/ga/linux/x64/jdk/hotspot/normal/eclipse"

echo "==> Descargando Temurin $VERSION ( aprox. 135 MB )"
curl -fL --retry 3 --max-time 900 -o "$TMP/jdk.tar.gz" "$URL"
mkdir -p "$TMP/extract"
tar -xzf "$TMP/jdk.tar.gz" -C "$TMP/extract"
for candidate in "$TMP"/extract/jdk-*; do
    [ -x "$candidate/bin/java" ] || continue
    mkdir -p "$DEST"
    cp -a "$candidate" "$DEST/"
    echo "==> JDK instalado: $DEST/$(basename "$candidate")/bin/java"
    "$DEST/$(basename "$candidate")/bin/java" -version 2>&1 | head -3
    exit 0
done
echo "No se encontró bin/java en el tarball" >&2
exit 1
