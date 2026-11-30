#!/usr/bin/env bash
# Crea una instancia de Minecraft para CUALQUIER versión y siembra sus archivos.
# Uso: add-instance.sh <version> [nombre]   (por defecto "Minecraft <version>")
set -euo pipefail

MC_HOME="${MC_HOME:-$HOME/minecraft}"
VERSION="${1:?Uso: add-instance.sh <version> [nombre]}"
NAME="${2:-Minecraft $VERSION}"
ID="$NAME"
INST="$MC_HOME/data/instances/$ID"
BIN="$MC_HOME/bin"

mkdir -p "$INST/.minecraft"/{mods,saves,resourcepacks,logs,crash-reports,natives}
ICON="$MC_HOME/data/instances/Minecraft 1.21.8/.minecraft/icon.png"
[ -f "$ICON" ] || ICON="$MC_HOME/icons/icon.png"
[ -f "$ICON" ] && cp -f "$ICON" "$INST/.minecraft/icon.png"

python3 - "$INST" "$NAME" "$VERSION" <<'PY'
import json, os, sys

inst, name, version = sys.argv[1:4]
cfg_path = os.path.join(inst, "instance.cfg")
if not os.path.exists(cfg_path):
    cfg = f"""InstanceType=OneSix
iconKey=default
JoinServerOnLaunch=false
JoinServerOnLaunchAddress=
JoinWorldOnLaunch=false
MCLaunchMethod=LauncherPart
ManagedPack=false
OverrideJava=false
OverrideMemory=false
name={name}
"""
    with open(cfg_path, "w", encoding="utf-8") as f:
        f.write(cfg)
pack_path = os.path.join(inst, "mmc-pack.json")
if not os.path.exists(pack_path):
    pack = {
        "components": [{
            "cachedName": "Minecraft",
            "cachedVersion": version,
            "important": True,
            "uid": "net.minecraft",
            "version": version,
        }],
        "formatVersion": 1,
    }
    with open(pack_path, "w", encoding="utf-8") as f:
        json.dump(pack, f, indent=4)
PY

echo "==> Instancia creada: $ID"
python3 "$BIN/seed-game-files.py" "$VERSION"
if [ "${SKIP_ASSETS:-0}" = "1" ]; then
    echo "AVISO: SKIP_ASSETS=1; no se descargaron los assets de $VERSION" >&2
else
    python3 "$BIN/seed-assets.py" "$VERSION"
fi
# Las versiones nuevas (por ejemplo 26.3) usan bytecode de Java 25; el sistema
# suele tener solo Java 21. Si hace falta, se instala un JDK portable y se fija
# en la instancia.
JAVA_MAJOR=$(python3 - "$MC_HOME" "$VERSION" <<'PY'
import glob, os, sys, zipfile

home, version = sys.argv[1:3]
jars = glob.glob(os.path.join(home, "data", "libraries", "com", "mojang",
                              "minecraft", version, "*.jar"))
if not jars:
    print(0)
    raise SystemExit
with zipfile.ZipFile(jars[0]) as z:
    names = sorted(n for n in z.namelist()
                   if n.endswith("Main.class") and "client" in n)
    if not names:
        print(0)
        raise SystemExit
    data = z.read(names[0])[:8]
print(int.from_bytes(data[6:8], "big") if data[:4] == b"\xca\xfe\xba\xbe" else 0)
PY
)
if [ "${JAVA_MAJOR:-0}" -gt 65 ]; then
    JDK=$(find "$MC_HOME/java" -maxdepth 3 -type f -path '*/bin/java' 2>/dev/null | sort | tail -1)
    if [ -z "$JDK" ]; then
        echo "==> $VERSION necesita Java $JAVA_MAJOR; descargando JDK 25 portable"
        bash "$BIN/install-java.sh" 25
        JDK=$(find "$MC_HOME/java" -maxdepth 3 -type f -path '*/bin/java' 2>/dev/null | sort | tail -1)
    fi
    if [ -n "$JDK" ]; then
        python3 - "$INST/instance.cfg" "$JDK" <<'PY'
import sys
path, java = sys.argv[1:3]
lines = open(path, encoding="utf-8").read().splitlines()
keys = {"JavaPath": java, "OverrideJava": "true", "OverrideJavaLocation": "true"}
out, seen = [], set()
for line in lines:
    key = line.split("=", 1)[0]
    if key in keys:
        out.append("%s=%s" % (key, keys.pop(key)))
        seen.add(key)
    else:
        out.append(line)
for key, value in keys.items():
    out.append("%s=%s" % (key, value))
open(path, "w", encoding="utf-8").write("\n".join(out) + "\n")
PY
        echo "==> Java de la instancia: $JDK"
    else
        echo "AVISO: no se pudo instalar Java 25; $VERSION no arrancará" >&2
    fi
fi

echo "==> Listo. Lanza con: $BIN/jugar-instancia \"$ID\""
