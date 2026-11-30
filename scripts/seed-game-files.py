#!/usr/bin/env python3
"""Descarga/verifica el meta, JAR, librerías y asset index de una versión de Minecraft.

Uso: seed-game-files.py [VERSION]   (por defecto 1.21.8)

Hosts permitidos en este entorno: raw.githubusercontent.com (meta),
piston-meta.mojang.com (asset index), launcher.mojang.com (JAR) y
libraries.minecraft.net. meta.multimc.org está bloqueado.

También siembra los componentes exigidos por el meta (`requires`), por ejemplo
org.lwjgl3 en Minecraft 1.20.1; sin ellos el launcher intenta consultar
meta.multimc.org incluso en modo offline.
"""
import hashlib
import json
import os
import sys
import time
import urllib.request
from urllib.parse import urlparse

MC_HOME = os.environ.get("MC_HOME", os.path.expanduser("~/minecraft"))
DATA = os.path.join(MC_HOME, "data")
META_BASE = "https://raw.githubusercontent.com/MultiMC/meta-multimc/master"


def sha1(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def path_for(artifact_meta, name):
    """Ruta en data/libraries, aunque el meta no traiga el campo `path`.

    El launcher resuelve las librerías por coordenada Maven, no por la URL de
    descarga: para el client.jar de launcher.mojang.com la URL termina en
    `v1/objects/<sha1>/client.jar`, pero el launcher espera
    `com/mojang/minecraft/<version>/minecraft-<version>-client.jar`.
    Los archivos sin extensión .jar (por ejemplo ForgeWrapper-mmc6) se toman
    directamente de la URL.
    """
    if artifact_meta.get("path"):
        return artifact_meta["path"]
    url = artifact_meta.get("url", "")
    url_path = urlparse(url).path.lstrip("/") if url else ""
    if url_path and not url_path.endswith(".jar"):
        return url_path
    parts = name.split(":")
    if len(parts) >= 3:
        group, artifact, version = parts[:3]
        classifier = parts[3] if len(parts) > 3 else None
        suffix = "-" + classifier if classifier else ""
        return "%s/%s/%s/%s-%s%s.jar" % (
            group.replace(".", "/"), artifact, version, artifact, version, suffix)
    return url_path or None


def fetch(url, dest, expected_sha1=None, retries=3):
    if os.path.exists(dest) and (not expected_sha1 or sha1(dest) == expected_sha1):
        return "cached"
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    last = None
    for attempt in range(retries):
        tmp = dest + ".part"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "ultimmc-portable/1.0"})
            with urllib.request.urlopen(req, timeout=60) as response, open(tmp, "wb") as out:
                while True:
                    chunk = response.read(1 << 20)
                    if not chunk:
                        break
                    out.write(chunk)
            if expected_sha1 and sha1(tmp) != expected_sha1:
                raise ValueError("SHA1 mismatch: %s" % url)
            os.replace(tmp, dest)
            return "downloaded"
        except Exception as exc:
            last = exc
            if os.path.exists(tmp):
                os.unlink(tmp)
            time.sleep(1 + attempt)
    raise RuntimeError("failed %s: %s" % (url, last))


def ensure_meta(uid, version):
    """Baja el meta de un componente desde GitHub y parchea URLs bloqueadas."""
    folder = os.path.join(DATA, "meta", uid)
    os.makedirs(folder, exist_ok=True)
    files = [("index.json", META_BASE + "/" + uid + "/index.json"),
             (version + ".json", META_BASE + "/" + uid + "/" + version + ".json")]
    if uid == "net.minecraft":
        files.append((os.path.join(DATA, "meta", "index.json"), META_BASE + "/index.json"))
    for name, url in files:
        dest = name if os.path.isabs(name) else os.path.join(folder, name)
        if not os.path.exists(dest):
            print("meta:", uid + "/" + name, fetch(url, dest))

    path = os.path.join(folder, version + ".json")
    with open(path, encoding="utf-8") as f:
        meta = json.load(f)
    candidates = []
    main = meta.get("mainJar", {}).get("downloads", {}).get("artifact")
    if main:
        candidates.append(main)
    for library in meta.get("libraries", []):
        downloads = library.get("downloads", {})
        if downloads.get("artifact"):
            candidates.append(downloads["artifact"])
        candidates.extend(downloads.get("classifiers", {}).values())
    changed = False
    for artifact_meta in candidates:
        url = artifact_meta.get("url", "")
        if "piston-data.mojang.com" in url:
            artifact_meta["url"] = url.replace("https://piston-data.mojang.com/",
                                               "https://launcher.mojang.com/")
            changed = True
    if changed:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(meta, f, indent=4, ensure_ascii=False)
        print("meta: URLs parcheadas a launcher.mojang.com")
    return meta


def collect_artifacts(meta):
    """Devuelve {ruta: artifact_meta} de librerías, classifiers y mavenFiles.

    También acepta el formato antiguo de MultiMC (`name` + `url` de repositorio),
    usado por Quilt y algunos loaders.
    """
    artifacts = {}
    entries = list(meta.get("libraries", [])) + list(meta.get("mavenFiles", []))
    for library in entries:
        downloads = library.get("downloads", {})
        candidates = [(library.get("name", ""), downloads.get("artifact"))]
        for classifier, artifact_meta in downloads.get("classifiers", {}).items():
            candidates.append((library.get("name", "") + ":" + classifier, artifact_meta))
        if not any(meta for _name, meta in candidates) and library.get("url") and library.get("name"):
            # formato legacy puro: name + URL base del repositorio
            path = path_for({}, library["name"])
            if path:
                candidates.append((library["name"], {
                    "url": library["url"].rstrip("/") + "/" + path,
                }))
        for name, artifact_meta in candidates:
            if not artifact_meta:
                continue
            if not artifact_meta.get("url") and library.get("url") and name:
                # formato legacy: repositorio + coordenada Maven
                path = path_for({}, name)
                if path:
                    artifact_meta = dict(artifact_meta)
                    artifact_meta["url"] = library["url"].rstrip("/") + "/" + path
            path = path_for(artifact_meta, name)
            if path:
                artifacts[path] = artifact_meta
    return artifacts


def resolve_version(uid, req, mc_version):
    """Resuelve la versión de una dependencia sin versión explícita."""
    for key in ("equals", "suggests", "atLeast"):
        if req.get(key):
            return req[key]
    index = os.path.join(DATA, "meta", uid, "index.json")
    if not os.path.exists(index):
        try:
            fetch("%s/%s/index.json" % (META_BASE, uid), index)
        except Exception as exc:
            print("AVISO: no se pudo resolver %s: %s" % (uid, exc), file=sys.stderr)
            return None
    with open(index, encoding="utf-8") as f:
        versions = json.load(f).get("versions", [])
    for entry in versions:
        if any(r.get("uid") == "net.minecraft" and r.get("equals") == mc_version
               for r in entry.get("requires", [])):
            return entry["version"]
    for entry in versions:
        if entry.get("recommended"):
            return entry["version"]
    return None


def main():
    version = sys.argv[1] if len(sys.argv) > 1 else "1.21.8"
    meta = ensure_meta("net.minecraft", version)
    print("== Minecraft", version)

    jar = meta["mainJar"]["downloads"]["artifact"]
    jar_path = path_for(jar, meta["mainJar"]["name"])
    results = [("client.jar", fetch(jar["url"], os.path.join(DATA, "libraries", jar_path),
                                    jar.get("sha1")))]

    artifacts = collect_artifacts(meta)
    queue = list(meta.get("requires", []))
    # Componentes extra (loaders): seed-game-files.py <version> uid:version ...
    for extra in sys.argv[2:]:
        if ":" in extra:
            uid, dep_version = extra.split(":", 1)
            queue.append({"uid": uid, "equals": dep_version})
    seen = set()
    while queue:
        req = queue.pop(0)
        uid = req.get("uid")
        dep_version = resolve_version(uid, req, version) if uid else None
        if not uid or not dep_version or (uid, dep_version) in seen:
            continue
        seen.add((uid, dep_version))
        print("== componente", uid, dep_version)
        sub = ensure_meta(uid, dep_version)
        artifacts.update(collect_artifacts(sub))
        queue.extend(sub.get("requires", []))

    ok = bad = 0
    for path, artifact_meta in artifacts.items():
        try:
            fetch(artifact_meta["url"], os.path.join(DATA, "libraries", path),
                  artifact_meta.get("sha1"))
            ok += 1
        except Exception as exc:
            bad += 1
            print("ERROR library", path, exc, file=sys.stderr)
    results.append(("librerías: %d ok, %d fallidas" % (ok, bad), "done"))

    idx = meta["assetIndex"]
    idx_path = os.path.join(DATA, "assets", "indexes", idx["id"] + ".json")
    results.append(("asset index " + idx["id"], fetch(idx["url"], idx_path, idx["sha1"])))
    for label, status in results:
        print("%-40s %s" % (label, status))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
