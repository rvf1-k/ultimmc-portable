#!/usr/bin/env python3
"""Descarga y verifica los assets de una versión de Minecraft.

Uso: seed-assets.py [VERSION]   (por defecto 1.21.8)

Lee el asset index del meta de esa versión. Primero intenta la descarga directa
desde resources.download.minecraft.net; si la red la bloquea, usa el workflow
`fetch-assets.yml` de este repositorio mediante `gh` y recoge los artefactos.
"""
import datetime
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

MC_HOME = os.environ.get("MC_HOME", os.path.expanduser("~/minecraft"))
DATA = os.path.join(MC_HOME, "data")
WORKFLOW = "fetch-assets.yml"
OBJECTS = os.path.join(DATA, "assets", "objects")
BASE = "https://resources.download.minecraft.net"


def assets_repo():
    """Repo con el workflow: variable de entorno > configuración > valor por defecto."""
    if os.environ.get("MC_ASSETS_REPO"):
        return os.environ["MC_ASSETS_REPO"].strip()
    cfg = os.path.join(DATA, "assets-repo")
    if os.path.exists(cfg):
        with open(cfg, encoding="utf-8") as f:
            value = f.read().strip()
        if value:
            return value
    return "rvf1-k/ultimmc-portable"


REPO = assets_repo()


def gh(*args):
    return subprocess.run(["gh", *args, "--repo", REPO], check=True,
                          capture_output=True, text=True).stdout.strip()


def sha1(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def asset_index(version):
    meta_path = os.path.join(DATA, "meta", "net.minecraft", version + ".json")
    if not os.path.exists(meta_path):
        sys.exit("Falta el meta de %s; ejecuta primero seed-game-files.py %s" % (version, version))
    with open(meta_path, encoding="utf-8") as f:
        idx = json.load(f)["assetIndex"]
    path = os.path.join(DATA, "assets", "indexes", idx["id"] + ".json")
    if not os.path.exists(path):
        sys.exit("Falta el asset index %s; ejecuta primero seed-game-files.py %s" % (idx["id"], version))
    return idx["id"], idx["sha1"], path


def missing_objects(objects):
    return [(name, meta) for name, meta in objects.items()
            if not os.path.exists(os.path.join(OBJECTS, meta["hash"][:2], meta["hash"]))
            or sha1(os.path.join(OBJECTS, meta["hash"][:2], meta["hash"])) != meta["hash"]]


def direct_download(items):
    def one(item):
        _name, meta = item
        digest = meta["hash"]
        dest = os.path.join(OBJECTS, digest[:2], digest)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        try:
            req = urllib.request.Request("%s/%s/%s" % (BASE, digest[:2], digest),
                                         headers={"User-Agent": "ultimmc-portable/1.0"})
            with urllib.request.urlopen(req, timeout=60) as r, open(dest + ".part", "wb") as out:
                shutil.copyfileobj(r, out)
            if sha1(dest + ".part") != digest:
                raise ValueError("sha1 mismatch")
            os.replace(dest + ".part", dest)
            return True
        except Exception:
            return False

    with ThreadPoolExecutor(max_workers=16) as pool:
        futures = [pool.submit(one, item) for item in items]
        return sum(bool(f.result()) for f in as_completed(futures))


def via_workflow(index_id, index_sha1):
    # `gh workflow run` no devuelve el ID: hay que esperar a que aparezca un run
    # NUEVO. Usar el más reciente puede seleccionar un run anterior ya terminado.
    started = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(seconds=5)
    subprocess.run(["gh", "workflow", "run", WORKFLOW, "--repo", REPO,
                    "-f", "mode=full", "-f", "index_name=" + index_id,
                    "-f", "index_sha1=" + index_sha1], check=True)
    run_id = None
    for _ in range(60):
        runs = json.loads(gh("run", "list", "--workflow", WORKFLOW, "--limit", "5",
                             "--json", "databaseId,createdAt"))
        for run in runs:
            created = datetime.datetime.fromisoformat(run["createdAt"].replace("Z", "+00:00"))
            if created >= started:
                run_id = str(run["databaseId"])
                break
        if run_id:
            break
        time.sleep(2)
    if not run_id:
        sys.exit("No apareció un run nuevo de %s; revisa: gh run list --repo %s"
                 % (WORKFLOW, REPO))
    print("workflow", run_id, "en curso")
    for _ in range(120):
        info = json.loads(gh("run", "view", run_id, "--json", "status,conclusion"))
        if info["status"] == "completed":
            if info["conclusion"] != "success":
                sys.exit("El workflow %s terminó con %s" % (run_id, info["conclusion"]))
            break
        time.sleep(5)
    else:
        sys.exit("El workflow %s no terminó a tiempo; revisa: gh run view %s --repo %s"
                 % (run_id, run_id, REPO))
    print("workflow", run_id, "completado")
    with tempfile.TemporaryDirectory(prefix="mc-assets-") as tmp:
        subprocess.run(["gh", "run", "download", run_id, "--repo", REPO,
                        "--dir", tmp], check=True)
        os.makedirs(OBJECTS, exist_ok=True)
        for group in ("assets-core", "assets-sounds"):
            src = os.path.join(tmp, group)
            if os.path.isdir(src):
                shutil.copytree(src, OBJECTS, dirs_exist_ok=True)


def main():
    version = sys.argv[1] if len(sys.argv) > 1 else "1.21.8"
    index_id, index_sha1, index_path = asset_index(version)
    with open(index_path, encoding="utf-8") as f:
        objects = json.load(f)["objects"]
    print("Versión %s: asset index %s (%d objetos)" % (version, index_id, len(objects)))

    missing = missing_objects(objects)
    if not missing:
        print("assets verificados: %d/%d" % (len(objects), len(objects)))
        return 0

    sample = list(objects.values())[0]["hash"]
    try:
        with urllib.request.urlopen("%s/%s/%s" % (BASE, sample[:2], sample), timeout=10) as r:
            r.read(16)
        direct_ok = True
    except Exception:
        direct_ok = False

    if direct_ok:
        print("descarga directa disponible:", len(missing), "objetos")
        direct_download(missing)
    else:
        print("descarga directa bloqueada; usando GitHub Actions en", REPO)
        if subprocess.run(["gh", "auth", "status"], capture_output=True).returncode != 0:
            sys.exit("Necesitas `gh auth login` para usar el workflow de assets")
        via_workflow(index_id, index_sha1)

    bad = missing_objects(objects)
    print("assets verificados: %d/%d" % (len(objects) - len(bad), len(objects)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
