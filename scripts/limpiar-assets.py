#!/usr/bin/env python3
"""Limpia objetos de assets que ya no usa ninguna versión instalada.

Uso:
  limpiar-assets.py                 # simulación: muestra cuánto se liberaría
  limpiar-assets.py --apply         # borra los huérfanos de verdad
  limpiar-assets.py --version 1.20.1 --apply
                                    # borra solo los objetos exclusivos de esa
                                    # versión (útil si vas a desinstalarla)

Nunca toca `assets/indexes/` ni `assets/objects/` de las versiones que siguen
instaladas: todo se calcula por hash SHA-1, que es como el launcher guarda los
objetos. `assets/virtual/` se regenera automáticamente al lanzar.
"""
import argparse
import glob
import json
import os
import shutil
import sys

MC_HOME = os.environ.get("MC_HOME", os.path.expanduser("~/minecraft"))
DATA = os.path.join(MC_HOME, "data")
OBJECTS = os.path.join(DATA, "assets", "objects")
INDEXES = os.path.join(DATA, "assets", "indexes")
VIRTUAL = os.path.join(DATA, "assets", "virtual")
META_DIR = os.path.join(DATA, "meta", "net.minecraft")


def hashes_from(paths):
    used = set()
    for path in paths:
        with open(path, encoding="utf-8") as f:
            for meta in json.load(f).get("objects", {}).values():
                used.add(meta["hash"])
    return used


def index_for_version(version):
    meta_path = os.path.join(META_DIR, version + ".json")
    if not os.path.exists(meta_path):
        sys.exit("Falta el meta de %s; ejecuta seed-game-files.py %s" % (version, version))
    with open(meta_path, encoding="utf-8") as f:
        return json.load(f)["assetIndex"]["id"]


def find_candidates(version):
    all_indexes = sorted(glob.glob(os.path.join(INDEXES, "*.json")))
    if version:
        idx = index_for_version(version)
        target = os.path.join(INDEXES, idx + ".json")
        if not os.path.exists(target):
            sys.exit("Falta el asset index %s" % idx)
        others = [p for p in all_indexes if os.path.abspath(p) != os.path.abspath(target)]
        hashes = hashes_from([target]) - hashes_from(others)
        virtuals = [os.path.join(VIRTUAL, idx)]
    else:
        used = hashes_from(all_indexes)
        hashes = None
        virtuals = sorted(p for p in glob.glob(os.path.join(VIRTUAL, "*"))
                          if os.path.isdir(p))

    files = []
    for group in os.scandir(OBJECTS):
        if not group.is_dir():
            continue
        for obj in os.scandir(group.path):
            if not obj.is_file():
                continue
            if (version and obj.name in hashes) or (not version and obj.name not in used):
                files.append(obj.path)
    return files, [p for p in virtuals if os.path.exists(p)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", help="limpiar solo los objetos exclusivos de esta versión")
    parser.add_argument("--apply", action="store_true", help="borrar de verdad (por defecto es simulación)")
    args = parser.parse_args()

    files, virtuals = find_candidates(args.version)
    size = sum(os.path.getsize(p) for p in files)
    virtual_size = sum(sum(os.path.getsize(os.path.join(root, name))
                           for root, _dirs, names in os.walk(p) for name in names)
                       for p in virtuals)
    mode = "versión " + args.version if args.version else "huérfanos"
    print("Modo: %s" % mode)
    print("Objetos: %d (%.1f MB)" % (len(files), size / 1024 / 1024))
    print("Vistas virtuales: %d (%.1f MB)" % (len(virtuals), virtual_size / 1024 / 1024))
    if not args.apply:
        print("Simulación: añade --apply para borrar.")
        return 0

    for path in files:
        os.unlink(path)
    for path in virtuals:
        shutil.rmtree(path)
    for group in os.scandir(OBJECTS):
        if group.is_dir():
            try:
                os.rmdir(group.path)
            except OSError:
                pass
    print("Liberado: %.1f MB" % ((size + virtual_size) / 1024 / 1024))
    return 0


if __name__ == "__main__":
    sys.exit(main())
