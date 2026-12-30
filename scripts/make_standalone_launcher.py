#!/usr/bin/env python3
"""Build a standalone Axolotl Client launcher HTML (no game engine).

Reads the tracked launcher CSS/JS parts and community configs and writes a
self-contained launcher.html that opens the game in a separate tab (game.html).
"""
import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
import apply_stage_brand as asb  # noqa: E402

LAUNCHER_DIR = REPO / "target_teavm_263" / "wasm-gc" / "launcher"
LAUNCHER_CSS = REPO / "target_teavm_263" / "wasm-gc" / "minecraft-web-launcher.css"
OUT = REPO / "launcher.html"


def main():
    css = LAUNCHER_CSS.read_text(encoding="utf-8")
    js = asb.community_configs_js() + "".join(
        p.read_text(encoding="utf-8") for p in sorted(LAUNCHER_DIR.glob("part*.js.part"))
    )
    if "</style" in css.lower():
        raise SystemExit("launcher css contains </style")
    if "</script" in js.lower():
        raise SystemExit("launcher js contains </script")

    # Embed community configs URL meta if available.
    meta_tags = ""
    community_url = "https://axolotl-community-configs.axellrodriguez310.workers.dev"
    meta_tags = '<meta name="axolotl-community-configs" content="%s" />' % community_url

    doc = """<!DOCTYPE html>
<html lang="en" style="width:100%;height:100%;background:#0a1428;">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no,viewport-fit=cover" />
<title>Axolotl Client</title>
<meta name="theme-color" content="#ef323d" />
""" + meta_tags + """
<script>window.__axolotlLauncherMode = true;</script>
<script>window.__axolotlStandaloneLauncher = true;</script>
<style id="ax-launcher-style">
""" + css + """
</style>
</head>
<body>
<div id="ax-launcher"></div>
<script id="ax-launcher-script">
""" + js + """
</script>
</body>
</html>
"""
    OUT.write_text(doc, encoding="utf-8")
    print("wrote", OUT, len(doc), "bytes")


if __name__ == "__main__":
    main()
