#!/usr/bin/env bash
# Crea una instancia con mod loader (Fabric, Forge, Quilt o NeoForge) y la siembra.
# Uso: add-modded-instance.sh <fabric|forge|quilt|neoforge> <version> [nombre]
# El nombre por defecto es "<loader>-<version>" (sin espacios).
set -euo pipefail

MC_HOME="${MC_HOME:-$HOME/minecraft}"
BIN="$MC_HOME/bin"
LOADER="${1:?Uso: add-modded-instance.sh <fabric|forge|quilt|neoforge> <version> [nombre]}"
VERSION="${2:?Falta la versión de Minecraft}"
NAME="${3:-$LOADER-$VERSION}"
INST="$MC_HOME/data/instances/$NAME"
PACK="$INST/mmc-pack.json"
META_BASE="https://raw.githubusercontent.com/MultiMC/meta-multimc/master"

# Elegir uid y versión del loader desde el índice local (o bajarlo de GitHub).
PAIR=$(python3 - "$MC_HOME" "$LOADER" "$VERSION" "$META_BASE" <<'PY'
import json, os, sys, urllib.request

home, loader, mc_version, base = sys.argv[1:5]
uids = {
    "fabric": "net.fabricmc.fabric-loader",
    "forge": "net.minecraftforge",
    "quilt": "org.quiltmc.quilt-loader",
    "neoforge": "net.neoforged",
}
if loader not in uids:
    sys.exit("Loader desconocido: %s (usa fabric, forge, quilt o neoforge)" % loader)
uid = uids[loader]
folder = os.path.join(home, "data", "meta", uid)
os.makedirs(folder, exist_ok=True)
index = os.path.join(folder, "index.json")
if not os.path.exists(index):
    url = "%s/%s/index.json" % (base, uid)
    req = urllib.request.Request(url, headers={"User-Agent": "ultimmc-portable/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r, open(index + ".part", "wb") as out:
        out.write(r.read())
    os.replace(index + ".part", index)
versions = json.load(open(index, encoding="utf-8"))["versions"]
chosen = None
if loader in ("forge", "neoforge"):
    for entry in versions:
        if any(r.get("uid") == "net.minecraft" and r.get("equals") == mc_version
               for r in entry.get("requires", [])):
            chosen = entry["version"]
            if entry.get("recommended"):
                break
else:
    for entry in versions:
        if entry.get("recommended") and entry.get("type") == "release":
            chosen = entry["version"]
            break
if not chosen:
    sys.exit("No hay versión de %s para Minecraft %s" % (loader, mc_version))
print("%s:%s" % (uid, chosen))
PY
)
LUID="${PAIR%%:*}"
LVER="${PAIR#*:}"
echo "==> $LOADER $LVER para Minecraft $VERSION ($LUID)"

# Primero la instancia vanilla (meta, JAR, librerías, assets y Java correcto).
bash "$BIN/add-instance.sh" "$VERSION" "$NAME"

# Luego el loader y todas sus dependencias.
python3 "$BIN/seed-game-files.py" "$VERSION" "$LUID:$LVER"

# Añadir el loader y sus dependencias (`dependencyOnly`) al pack de la instancia.
python3 - "$PACK" "$MC_HOME" "$VERSION" "$LUID" "$LVER" "$LOADER" <<'PY'
import json, os, sys

path, home, mc_version, loader_uid, loader_version, loader = sys.argv[1:7]
meta_dir = os.path.join(home, "data", "meta")
deps = {}
for uid, ver in (("net.minecraft", mc_version), (loader_uid, loader_version)):
    meta_path = os.path.join(meta_dir, uid, ver + ".json")
    if not os.path.exists(meta_path):
        continue
    with open(meta_path, encoding="utf-8") as f:
        meta = json.load(f)
    for req in meta.get("requires", []):
        dep_uid = req.get("uid")
        dep_ver = req.get("equals") or req.get("suggests") or req.get("atLeast")
        if not dep_ver and dep_uid:
            index = os.path.join(meta_dir, dep_uid, "index.json")
            if os.path.exists(index):
                with open(index, encoding="utf-8") as f:
                    versions = json.load(f).get("versions", [])
                for entry in versions:
                    if any(r.get("uid") == "net.minecraft" and r.get("equals") == mc_version
                           for r in entry.get("requires", [])):
                        dep_ver = entry["version"]
                        break
        if dep_uid and dep_ver and dep_uid not in ("net.minecraft", loader_uid):
            deps[dep_uid] = dep_ver

with open(path, encoding="utf-8") as f:
    pack = json.load(f)
components = [c for c in pack["components"] if c.get("uid") != loader_uid]
loader_component = {
    "cachedName": loader.capitalize() + " Loader",
    "cachedVersion": loader_version,
    "important": True,
    "uid": loader_uid,
    "version": loader_version,
}
dependency_components = [
    {"dependencyOnly": True, "uid": uid, "version": ver}
    for uid, ver in sorted(deps.items())
    if not any(c.get("uid") == uid for c in components)
]
minecraft = [c for c in components if c.get("uid") == "net.minecraft"]
other = [c for c in components if c.get("uid") not in ("net.minecraft",)]
pack["components"] = [loader_component] + dependency_components + minecraft + [
    c for c in other if c.get("uid") != "net.minecraft"
]
with open(path, "w", encoding="utf-8") as f:
    json.dump(pack, f, indent=4)
PY

echo "==> Listo. Lanza con: $BIN/jugar-instancia \"$NAME\""
