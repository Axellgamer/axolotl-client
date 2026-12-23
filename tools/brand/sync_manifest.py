#!/usr/bin/env python3
"""Keep the TitleScreen patch hash in step with the committed browser source."""
import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MANIFEST = REPO / "patches" / "manifest.json"
CLASS = "net/minecraft/client/gui/screens/TitleScreen"


def main():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    changed = False
    for output in manifest["classes"][CLASS]["outputs"]:
        if not output["path"].startswith("target_teavm_263/"):
            continue
        digest = hashlib.sha256((REPO / output["path"]).read_bytes()).hexdigest()
        if output["sha256"] != digest:
            output["sha256"] = digest
            changed = True
    if changed:
        MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("manifest %s" % ("updated" if changed else "already current"))


if __name__ == "__main__":
    main()
