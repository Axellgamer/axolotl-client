#!/usr/bin/env python3
"""Add the in-game Performance button to the generated title screen.

`build.py sources` writes the patched TitleScreen twin from patches/. This
script runs afterwards and adds the button to that generated file, so the edit
hashes in patches/manifest.json stay valid. Running it again does nothing.
"""
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
TWIN = REPO / "target_teavm_263" / "src" / "main" / "java" / "net" / "minecraft" / "client" / "gui" / "screens" / "TitleScreen.java"
MARK = "AXOLOTL_PERFORMANCE_BUTTON"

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


def main():
    if not TWIN.is_file():
        print("skip: generated %s is missing" % TWIN.name)
        return
    text = TWIN.read_text(encoding="utf-8")
    if MARK in text:
        print("performance button already present")
        return
    if FIELD_OLD not in text or ANCHOR not in text:
        print("skip: title screen shape changed, performance button not added")
        return
    text = text.replace(FIELD_OLD, FIELD_NEW, 1)
    text = text.replace(ANCHOR, BUTTON, 1)
    TWIN.write_text(text, encoding="utf-8")
    print("added the in-game Performance button")


if __name__ == "__main__":
    main()
