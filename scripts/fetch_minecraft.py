#!/usr/bin/env python3
"""Fetch the Minecraft files the build needs from Mojang's public servers.

    python scripts/fetch_minecraft.py --minecraft-dir .minecraft

The repository holds no game code or assets. This script downloads the client
JAR, the libraries and the asset store for the version in port_version.json,
checks every SHA-1 and writes them in the launcher layout the build expects.
It does not need a Mojang account: these files are served publicly.
"""
import argparse
import hashlib
import json
import os
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MANIFEST = "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"
ASSETS = "https://resources.download.minecraft.net/%s/%s"
MAVEN = "https://repo1.maven.org/maven2/%s"
# Public builds of the official launcher also keep these next to the game libs.
EXTRA = [
    "https://repo1.maven.org/maven2/org/lwjgl/lwjgl-freetype/3.4.3/lwjgl-freetype-3.4.3.jar",
]
MIXIN_LIBS = [
    "https://repo1.maven.org/maven2/org/ow2/asm/asm/9.10.1/asm-9.10.1.jar",
    "https://repo1.maven.org/maven2/org/ow2/asm/asm-tree/9.10.1/asm-tree-9.10.1.jar",
    "https://repo1.maven.org/maven2/org/ow2/asm/asm-commons/9.10.1/asm-commons-9.10.1.jar",
    "https://repo1.maven.org/maven2/org/ow2/asm/asm-util/9.10.1/asm-util-9.10.1.jar",
    "https://repo1.maven.org/maven2/org/ow2/asm/asm-analysis/9.10.1/asm-analysis-9.10.1.jar",
    "https://maven.fabricmc.net/net/fabricmc/sponge-mixin/0.17.5+mixin.0.8.7/sponge-mixin-0.17.5+mixin.0.8.7.jar",
    "https://maven.fabricmc.net/io/github/llamalad7/mixinextras-fabric/0.5.5/mixinextras-fabric-0.5.5.jar",
]


def sha1(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def get(url, path, want_sha1=None, size=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_file() and (not size or path.stat().st_size == size) \
            and (not want_sha1 or sha1(path) == want_sha1):
        return "cached"
    part = path.with_name(path.name + ".part")
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=120) as r, open(part, "wb") as f:
                while True:
                    chunk = r.read(1 << 20)
                    if not chunk:
                        break
                    f.write(chunk)
            if size and part.stat().st_size != size:
                raise ValueError("size")
            if want_sha1 and sha1(part) != want_sha1:
                raise ValueError("sha1")
            os.replace(part, path)
            return "ok"
        except Exception as error:  # retry any download problem
            if attempt == 3:
                raise SystemExit("failed to download %s: %s" % (url, error))
    return "failed"


def maven_jar(rel):
    """Build a Maven Central URL and local path from a launcher library path."""
    parts = rel.split("/")
    name, version, artifact = parts[-1], parts[-2], parts[-3]
    group = ".".join(parts[:-3])
    url = MAVEN % "/".join([group.replace(".", "/"), artifact, version, name])
    return url, Path("libraries") / Path(rel)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--minecraft-dir", default=str(REPO / ".minecraft"))
    parser.add_argument("--version", default=None)
    parser.add_argument("--jobs", type=int, default=16)
    parser.add_argument("--mixin-libs", default=None,
                        help="also fetch the pinned ASM, Mixin and MixinExtras jars into this folder")
    parser.add_argument("--fabric-api", default=None, help="also fetch the pinned Fabric API jar to this path")
    args = parser.parse_args()

    version = args.version or json.loads((REPO / "port_version.json").read_text())["version"]
    root = Path(args.minecraft_dir).resolve()
    with urllib.request.urlopen(MANIFEST, timeout=120) as r:
        manifest = json.load(r)
    entry = next((v for v in manifest["versions"] if v["id"] == version), None)
    if entry is None:
        raise SystemExit("version %s is not in Mojang's manifest" % version)
    with urllib.request.urlopen(entry["url"], timeout=120) as r:
        meta = json.load(r)
    version_dir = root / "versions" / version
    version_dir.mkdir(parents=True, exist_ok=True)
    (version_dir / (version + ".json")).write_text(json.dumps(meta))

    client = meta["downloads"]["client"]
    print("client:", get(client["url"], version_dir / (version + ".jar"), client["sha1"], client["size"]), flush=True)

    jobs = []
    for lib in meta["libraries"]:
        artifact = lib.get("downloads", {}).get("artifact")
        if artifact:
            jobs.append((artifact["url"], root / "libraries" / artifact["path"],
                         artifact["sha1"], artifact["size"]))

    index = meta["assetIndex"]
    index_path = root / "assets" / "indexes" / (index["id"] + ".json")
    print("asset index:", get(index["url"], index_path, index["sha1"], index["size"]), flush=True)
    objects = json.loads(index_path.read_text())["objects"]
    for obj in objects.values():
        digest = obj["hash"]
        jobs.append((ASSETS % (digest[:2], digest), root / "assets" / "objects" / digest[:2] / digest,
                     digest, obj["size"]))
    print("downloads:", len(jobs), "files", flush=True)

    failures = []
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futures = [pool.submit(get, *job) for job in jobs]
        for i, future in enumerate(futures, 1):
            try:
                future.result()
            except SystemExit as error:
                failures.append(str(error))
            if i % 1000 == 0:
                print("  %d/%d" % (i, len(jobs)), flush=True)

    for rel in json.loads((REPO / "patches" / "manifest.json").read_text())["libraries"]:
        path = root / "libraries" / rel
        if path.is_file():
            continue
        url, _ = maven_jar(rel)
        print("extra library:", rel, flush=True)
        try:
            get(url, path)
        except SystemExit as error:
            failures.append(str(error))

    for url in EXTRA:
        name = url.rsplit("/", 1)[-1]
        version = name.split("-")[-1].replace(".jar", "")
        rel = "org/lwjgl/lwjgl-freetype/%s/%s" % (version, name)
        path = root / "libraries" / rel
        if not path.is_file():
            print("extra library:", rel, flush=True)
            try:
                get(url, path)
            except SystemExit as error:
                failures.append(str(error))

    if args.mixin_libs:
        for url in MIXIN_LIBS:
            get(url, Path(args.mixin_libs) / url.rsplit("/", 1)[-1])
        print("mixin libraries:", args.mixin_libs, flush=True)
    if args.fabric_api:
        api = json.loads((REPO / "scripts" / "mod_engine" / "fabric_api.json").read_text())
        get(api["url"], Path(args.fabric_api), api.get("sha1"), api.get("size"))
        print("fabric api:", args.fabric_api, flush=True)

    (root / "fetched.json").write_text(json.dumps(
        {"version": version, "clientSha1": client["sha1"], "assets": index["id"]}, indent=2))
    if failures:
        print("\n".join(failures), file=sys.stderr)
        raise SystemExit(1)
    print("done:", root, flush=True)


if __name__ == "__main__":
    main()
