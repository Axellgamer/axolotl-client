#!/usr/bin/env python3
"""Add the touch movement layout choice to the launcher settings page.

Runs after tools/brand/patch_launcher.py and before the site is staged. The
choice is saved in browser storage, where the in-game touch controls read it.
"""
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PART4 = REPO / "target_teavm_263" / "wasm-gc" / "launcher" / "part4.js.part"

ANCHOR = '\t\tvar gfxSel = h("select", { "aria-label": "Graphics API" }, ['

SELECT = '''\t\tvar layoutSel = h("select", { id: "ax-set-touch-layout", "aria-label": "Touch movement layout" }, [
\t\t\th("option", { value: "dpad", text: "D-pad" }),
\t\t\th("option", { value: "joystick", text: "Joystick" })
\t\t]);
\t\tlayoutSel.value = lsGet("axolotl.touch.layout") === "joystick" ? "joystick" : "dpad";
\t\tlayoutSel.addEventListener("change", function () {
\t\t\tlsSet("axolotl.touch.layout", layoutSel.value);
\t\t\ttoast("Touch layout saved: " + (layoutSel.value === "joystick" ? "Joystick" : "D-pad") + ".");
\t\t});
'''

FIELD_ANCHOR = "\t\t\tcNoWarm.el,\n\t\t\tcNoMods.el,\n\t\t\tcTouch.el\n\t\t]));"

FIELD = ('\t\t\tcNoWarm.el,\n\t\t\tcNoMods.el,\n\t\t\tcTouch.el,\n'
         '\t\t\th("div", { class: "ax-field" }, [\n'
         '\t\t\t\th("label", { for: "ax-set-touch-layout", text: "Touch movement layout" }),\n'
         '\t\t\t\tlayoutSel,\n'
         '\t\t\t\th("small", { text: "D-pad for four arrows, or Joystick for an analog stick. The game reads this at launch." })\n'
         '\t\t\t])\n\t\t]));')


def main():
    text = PART4.read_text(encoding="utf-8")
    if "ax-set-touch-layout" in text:
        print("touch layout already in the launcher")
        return
    if ANCHOR not in text:
        raise SystemExit("patch_launcher_touch: settings anchor missing")
    text = text.replace(ANCHOR, SELECT + ANCHOR, 1)
    if FIELD_ANCHOR not in text:
        raise SystemExit("patch_launcher_touch: settings form anchor missing")
    text = text.replace(FIELD_ANCHOR, FIELD, 1)
    PART4.write_text(text, encoding="utf-8")
    print("added the touch layout option to the launcher")


if __name__ == "__main__":
    main()
