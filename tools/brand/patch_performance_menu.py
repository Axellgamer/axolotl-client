#!/usr/bin/env python3
"""Add the in-game Performance button to the patched TitleScreen.

`build.py sources` writes the patched TitleScreen twin from patches/. This
script runs afterwards. It adds the button to the generated twin, then rebuilds
the TitleScreen patch edits from the raw source and updates the hashes in
patches/manifest.json. The mod engine checks those hashes, so they must match.
Running the script again does nothing.
"""
import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RAW = REPO / "build" / "raw" / "net" / "minecraft" / "client" / "gui" / "screens" / "TitleScreen.java"
MANIFEST = REPO / "patches" / "manifest.json"
CLASS = "net/minecraft/client/gui/screens/TitleScreen"
TWIN_PREFIX = "target_teavm_263/"
MARK = "AXOLOTL_PERFORMANCE_BUTTON"

sys.path.insert(0, str(REPO / "scripts"))
from source_edits import apply_edits, make_edits  # noqa: E402

FIELD_OLD = "   public static @Nullable Function<Screen, Screen> modsScreen;\n"
FIELD_NEW = (
    FIELD_OLD
    + "   public static @Nullable Function<Screen, Screen> performanceScreen =\n"
    + "      net.minecraft.client.web.mods.PerformanceMenuScreen::new;\n"
)

ANCHOR = (
    "      this.web263SyncUpdateButton();\n"
    "   }\n"
    "\n"
    "   private void web263SyncUpdateButton() {"
)

BUTTON = (
    "      this.web263SyncUpdateButton();\n"
    "      this.web263AddPerformanceButton();\n"
    "   }\n"
    "\n"
    "   // " + MARK + "\n"
    "   private void web263AddPerformanceButton() {\n"
    "      if (performanceScreen == null) {\n"
    "         return;\n"
    "      }\n"
    "      this.addRenderableWidget(\n"
    "         net.minecraft.client.gui.components.Button.builder(\n"
    "               Component.literal(\"Performance\"),\n"
    "               pressed -> this.minecraft.gui.setScreen(performanceScreen.apply(this))\n"
    "            )\n"
    "            .bounds(6, 6, 104, 20)\n"
    "            .build()\n"
    "      );\n"
    "   }\n"
    "\n"
    "   private void web263SyncUpdateButton() {"
)


def add_button(text):
    if MARK in text:
        return text
    if FIELD_OLD not in text or ANCHOR not in text:
        return None
    text = text.replace(FIELD_OLD, FIELD_NEW, 1)
    return text.replace(ANCHOR, BUTTON, 1)


def write_manifest(manifest):
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def main():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    outputs = manifest["classes"][CLASS]["outputs"]
    twin_out = next((o for o in outputs if o["path"].startswith(TWIN_PREFIX)), None)
    if twin_out is None:
        print("skip: no TitleScreen twin in the manifest")
        return
    twin = REPO / twin_out["path"]
    if not twin.is_file():
        print("skip: generated %s is missing" % twin.name)
        return
    text = twin.read_text(encoding="utf-8")
    if MARK in text:
        print("performance button already present")
        return
    desired = add_button(text)
    if desired is None:
        print("skip: title screen shape changed, performance button not added")
        return
    twin.write_text(desired, encoding="utf-8")
    if not RAW.is_file():
        twin_out["sha256"] = hashlib.sha256(desired.encode("utf-8")).hexdigest()
        write_manifest(manifest)
        print("added the in-game Performance button; raw source missing, hash only synced")
        return
    raw = RAW.read_text(encoding="utf-8")
    for output in outputs:
        if output["path"].startswith(TWIN_PREFIX):
            target = desired
        else:
            other = REPO / output["path"]
            if not other.is_file():
                continue
            target = other.read_text(encoding="utf-8")
        edits = make_edits(raw, target)
        if apply_edits(raw, edits) != target:
            raise SystemExit("edits do not reproduce %s" % output["path"])
        (REPO / "patches" / output["edits"]).write_text(
            json.dumps(edits, indent=2).replace("\n", "\r\n") + "\r\n", encoding="utf-8"
        )
        output["sha256"] = hashlib.sha256(target.encode("utf-8")).hexdigest()
        print("patched %s (%d edits)" % (output["path"], len(edits)))
    write_manifest(manifest)
    print("added the in-game Performance button and updated patches/manifest.json")


if __name__ == "__main__":
    main()
