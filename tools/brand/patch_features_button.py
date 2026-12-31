#!/usr/bin/env python3
"""Add the in-game Features button to the patched TitleScreen and PauseScreen.

Runs after build.py sources and tools/brand/patch_performance_menu.py. It edits
the generated Java files, rebuilds their patch edit files from the raw
decompiled source and updates the hashes in patches/manifest.json. The button
shows only when AxolotlFeatures.isAvailable() is true (the single-file offline
build), where clicking it opens the Features config menu in the page.
Running the script again does nothing.
"""
import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MANIFEST = REPO / "patches" / "manifest.json"
PART2 = REPO / "target_teavm_263" / "wasm-gc" / "launcher" / "part2.js.part"
MARK = "AXOLOTL_FEATURES_BUTTON"
TWIN_PREFIX = "target_teavm_263/"

sys.path.insert(0, str(REPO / "scripts"))
from source_edits import apply_edits, make_edits  # noqa: E402

TITLE = "net/minecraft/client/gui/screens/TitleScreen"
PAUSE = "net/minecraft/client/gui/screens/PauseScreen"

TITLE_FIELD_OLD = "   public static @Nullable Function<Screen, Screen> modsScreen;\n"
TITLE_FIELD_NEW = (
    TITLE_FIELD_OLD
    + "   public static Runnable axolotlFeaturesHook;\n"
)
TITLE_CALL_OLD = "      this.web263AddPerformanceButton();\n   }\n"
TITLE_CALL_NEW = (
    "      this.web263AddPerformanceButton();\n"
    "      this.axolotlAddFeaturesButton();\n"
    "   }\n"
)
TITLE_METHOD_ANCHOR = "   private void web263SyncUpdateButton() {"
TITLE_METHOD = (
    "   // " + MARK + "\n"
    "   private void axolotlAddFeaturesButton() {\n"
    "      if (axolotlFeaturesHook == null) {\n"
    "         return;\n"
    "      }\n"
    "      this.addRenderableWidget(\n"
    "         net.minecraft.client.gui.components.Button.builder(\n"
    "               Component.literal(\"Features\"),\n"
    "               button -> axolotlFeaturesHook.run()\n"
    "            )\n"
    "            .bounds(6, 30, 104, 20)\n"
    "            .build()\n"
    "      );\n"
    "   }\n"
    "\n"
)

PAUSE_FIELD_OLD = "   @Nullable\n   public static Function<Screen, Screen> modsScreen;\n"
PAUSE_FIELD_NEW = (
    PAUSE_FIELD_OLD
    + "   public static Runnable axolotlFeaturesHook;\n"
)
PAUSE_ANCHOR = "      boolean hasMods = modsScreen != null;\n"
PAUSE_INSERT = (
    "      boolean hasMods = modsScreen != null;\n"
    "      // " + MARK + "\n"
    "      if (axolotlFeaturesHook != null) {\n"
    "         this.addRenderableWidget(\n"
    "            Button.builder(\n"
    "                  Component.literal(\"Features\"),\n"
    "                  button -> axolotlFeaturesHook.run()\n"
    "               )\n"
    "               .bounds(6, 6, 104, 20)\n"
    "               .build()\n"
    "         );\n"
    "      }\n"
)


def add_title_button(text):
    if MARK in text:
        return text
    # Field: add the hook after a known static field, with flexible anchors.
    if "axolotlFeaturesHook" not in text:
        lines = text.splitlines(keepends=True)
        inserted = False
        for needle in ("performanceScreen", "modsScreen"):
            for i, line in enumerate(lines):
                if needle in line and ";" in line:
                    lines.insert(i + 1, "   public static Runnable axolotlFeaturesHook;\n")
                    inserted = True
                    break
            if inserted:
                break
        if not inserted:
            for i, line in enumerate(lines):
                if "class TitleScreen" in line and "{" in line:
                    lines.insert(i + 1, "\n   public static Runnable axolotlFeaturesHook;\n")
                    inserted = True
                    break
        if not inserted:
            print("skip: TitleScreen field anchor not found")
            return None
        text = "".join(lines)
    # Call: add the Features button right after the Performance button when possible.
    if "axolotlAddFeaturesButton();" not in text:
        lines = text.splitlines(keepends=True)
        for i, line in enumerate(lines):
            if "web263AddPerformanceButton();" in line:
                indent = line[: len(line) - len(line.lstrip())]
                lines.insert(i + 1, indent + "this.axolotlAddFeaturesButton();\n")
                text = "".join(lines)
                break
    # Method: insert before web263SyncUpdateButton when possible.
    if MARK not in text:
        anchor = "   private void web263SyncUpdateButton() {"
        if anchor in text:
            text = text.replace(anchor, TITLE_METHOD + anchor, 1)
        else:
            idx = text.rfind("}")
            if idx >= 0:
                text = text[:idx] + TITLE_METHOD + text[idx:]
    return text


def add_pause_button(text):
    if MARK in text:
        return text
    if PAUSE_FIELD_OLD not in text or PAUSE_ANCHOR not in text:
        return None
    text = text.replace(PAUSE_FIELD_OLD, PAUSE_FIELD_NEW, 1)
    return text.replace(PAUSE_ANCHOR, PAUSE_INSERT, 1)


def patch_class(manifest, class_name, transform, label):
    entry = manifest["classes"].get(class_name)
    if not entry:
        print("skip: %s is not in the manifest" % class_name)
        return
    outputs = entry["outputs"]
    raw = REPO / "build" / "raw" / (class_name + ".java")
    changed = False
    for output in outputs:
        path = REPO / output["path"]
        if not path.is_file():
            print("skip: generated %s is missing" % output["path"])
            return
        text = path.read_text(encoding="utf-8")
        desired = transform(text)
        if desired is None:
            print("skip: %s shape changed, %s button not added" % (class_name, label))
            return
        if desired == text and MARK in text:
            continue
        path.write_text(desired, encoding="utf-8")
        changed = True
        if not raw.is_file():
            output["sha256"] = hashlib.sha256(desired.encode("utf-8")).hexdigest()
            continue
        raw_text = raw.read_text(encoding="utf-8")
        edits = make_edits(raw_text, desired)
        if apply_edits(raw_text, edits) != desired:
            raise SystemExit("edits do not reproduce %s" % output["path"])
        (REPO / "patches" / output["edits"]).write_text(
            json.dumps(edits, indent=2).replace("\n", "\r\n") + "\r\n", encoding="utf-8"
        )
        output["sha256"] = hashlib.sha256(desired.encode("utf-8")).hexdigest()
        print("patched %s (%d edits)" % (output["path"], len(edits)))
    if raw.is_file() and not changed:
        print("%s button already present" % label)
    elif not raw.is_file():
        print("added the %s button; raw source missing, hash only synced" % label)


def patch_part2_bar():
    text = PART2.read_text(encoding="utf-8")
    changed = False
    old_bar = '''\t\tgameStage = h("div", { id: "ax-game-stage", hidden: true });
\t\tvar barButtons = [
\t\t\th("button", { type: "button", title: "Refresh: relaunch the game without reloading the page", onclick: function () { refreshGame(); } }, [iconEl("refresh"), "Refresh"]),
\t\t\th("button", { type: "button", title: "Close the game and return to the launcher", onclick: function () { exitToLauncher(); } }, [iconEl("back"), "Launcher"])
\t\t];
\t\tgameBar = h("div", { id: "ax-game-bar", hidden: true }, barButtons);
\t\tdoc.body.appendChild(gameStage);
\t\tdoc.body.appendChild(gameBar);'''
    new_bar = '''\t\tgameStage = h("div", { id: "ax-game-stage", hidden: true });
\t\t// No on-screen bar in the one-file build: Refresh/Launcher/Features live in the game UI.
\t\tgameBar = null;
\t\tdoc.body.appendChild(gameStage);'''
    if old_bar in text:
        text = text.replace(old_bar, new_bar, 1)
        changed = True
    old_hide = '''\t\tgameStage.hidden = false;
\t\tgameBar.hidden = false;
\t\tgameActive = true;'''
    new_hide = '''\t\tgameStage.hidden = false;
\t\tif (gameBar) { gameBar.hidden = false; }
\t\tgameActive = true;'''
    if old_hide in text:
        text = text.replace(old_hide, new_hide, 1)
        changed = True
    if changed:
        PART2.write_text(text, encoding="utf-8")
        print("removed the floating game bar from part2.js.part")
    else:
        print("game bar already removed or shape changed")


def main():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    patch_class(manifest, TITLE, add_title_button, "TitleScreen Features")
    patch_class(manifest, PAUSE, add_pause_button, "PauseScreen Features")
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    patch_part2_bar()


if __name__ == "__main__":
    main()
