#!/usr/bin/env bash
# Verifica todas las instancias multiversión: archivos sembrados y arranque offline.
# Uso: verificar-versiones.sh [--check-only]
#   --check-only  no lanza el juego (útil sin DISPLAY)
set -uo pipefail

MC_HOME="${MC_HOME:-$HOME/minecraft}"
BIN="$MC_HOME/bin"
CHECK_ONLY=0
[ "${1:-}" = "--check-only" ] && CHECK_ONLY=1

# Los IDs pueden contener espacios ("Minecraft 1.21.8"). MC_VERSIONS admite
# una lista separada por '|'; por defecto se comprueban las tres instancias.
IDS_FILE=$(mktemp)
trap 'rm -f "$IDS_FILE"' EXIT
if [ -n "${MC_VERSIONS:-}" ]; then
    printf '%s\n' "$MC_VERSIONS" | tr '|' '\n' > "$IDS_FILE"
else
    printf '%s\n' 'Minecraft 1.21.8' '1.20.1' '26.3' > "$IDS_FILE"
fi

fail=0
while IFS= read -r ID; do
    [ -z "$ID" ] && continue
    echo "================ $ID"
    VERSION=$(python3 - "$MC_HOME" "$ID" <<'PY'
import json, os, sys
home, ident = sys.argv[1:3]
pack = os.path.join(home, "data", "instances", ident, "mmc-pack.json")
if not os.path.exists(pack):
    print("")
    raise SystemExit
for c in json.load(open(pack))["components"]:
    if c["uid"] == "net.minecraft":
        print(c["version"])
        break
PY
)
    if [ -z "$VERSION" ]; then
        echo "FALLO: no se encontró la versión de $ID"
        fail=$((fail + 1))
        continue
    fi
    echo "Versión: $VERSION"

    # pipefail está activo: un fallo del seeder se propaga aunque se use `tail`.
    if ! python3 "$BIN/seed-game-files.py" "$VERSION" | tail -3; then
        echo "FALLO: seed-game-files.py no pudo sembrar $VERSION"
        fail=$((fail + 1))
    fi
    if ! python3 "$BIN/seed-assets.py" "$VERSION" | tail -1; then
        echo "FALLO: seed-assets.py no pudo sembrar los assets de $VERSION"
        fail=$((fail + 1))
    fi

    if [ "$CHECK_ONLY" = "1" ]; then
        echo "Arranque omitido (--check-only)"
        continue
    fi
    if [ -z "${DISPLAY:-}" ]; then
        echo "FALLO: sin DISPLAY, no se puede verificar el arranque de $ID"
        fail=$((fail + 1))
        continue
    fi

    LOG="$MC_HOME/data/instances/$ID/.minecraft/logs/latest.log"
    OUT="/tmp/opencode/verificar-${ID// /_}.out"
    rm -f "$LOG"
    DISPLAY="$DISPLAY" timeout 90 "$BIN/jugar-instancia" "$ID" >"$OUT" 2>&1 &
    PID=$!
    for _ in $(seq 1 18); do
        sleep 5
        grep -aq 'Sound engine started' "$LOG" 2>/dev/null && break
        kill -0 "$PID" 2>/dev/null || break
    done
    sleep 3   # dar tiempo a que se mapee la ventana tras iniciar el sonido
    USER_LINE=$(grep -a 'Setting user:' "$LOG" 2>/dev/null | tail -1 || true)
    SOUND_LINE=$(grep -a 'Sound engine started' "$LOG" 2>/dev/null | tail -1 || true)
    WINDOWS=$(DISPLAY="$DISPLAY" xdotool search --name 'Minecraft' getwindowname %@ 2>/dev/null | tr '\n' '|' || true)
    echo "Jugador:   ${USER_LINE:-<no>}"
    echo "Sonido:    ${SOUND_LINE:-<no>}"
    echo "Ventanas:  ${WINDOWS:-<ninguna>}"
    echo "Meta remoto bloqueado: $(grep -ac 'meta.multimc.org' "$OUT" || true) intentos"
    kill "$PID" 2>/dev/null || true
    pkill -f '^/usr/bin/java' 2>/dev/null || true
    pkill -f "^$MC_HOME/java/" 2>/dev/null || true
    sleep 2
    if [ -z "$SOUND_LINE" ]; then
        echo "FALLO: $ID no llegó al menú"
        tail -5 "$OUT"
        fail=$((fail + 1))
    else
        echo "OK: $ID llegó al menú"
    fi
done < "$IDS_FILE"

echo "================ Resultado: $fail fallos"
exit "$fail"
