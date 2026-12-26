#!/usr/bin/env python3
"""Add the touch control settings to the launcher settings page.

Runs before tools/brand/patch_launcher.py, which joins the launcher parts.
The choices are saved in browser storage, where the in-game touch controls
read them: the button size, and a flag that opens the controls editor.
"""
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PART4 = REPO / "target_teavm_263" / "wasm-gc" / "launcher" / "part4.js.part"

# The line after the Graphics API select. New settings go under it.
ANCHOR = '\t\tgfxSel.value = cur.forceWebgl ? "webgl2" : "auto";\n'

SCRIPT = '''\t\tvar touchSizeSel = h("select", { id: "ax-set-touch-size", "aria-label": "Touch button size" }, [
\t\t\th("option", { value: "small", text: "Small" }),
\t\t\th("option", { value: "normal", text: "Normal" }),
\t\t\th("option", { value: "large", text: "Large" })
\t\t]);
\t\tvar savedTouchSize = lsGet("axolotl.touch.size");
\t\ttouchSizeSel.value = savedTouchSize === "small" || savedTouchSize === "large" ? savedTouchSize : "normal";
\t\ttouchSizeSel.addEventListener("change", function () {
\t\t\tlsSet("axolotl.touch.size", touchSizeSel.value);
\t\t\ttoast("Touch button size saved: " + touchSizeSel.value + ".");
\t\t});
\t\tvar touchEditBtn = h("button", { type: "button", class: "btn", onclick: function () {
\t\t\tlsSet("axolotl.touch.editor", "1");
\t\t\ttoast("Open the game and the controls editor starts. Drag and resize the buttons, then tap Done.");
\t\t} }, ["Open controls editor in game"]);
'''

FIELD_ANCHOR = "\t\t\tcNoWarm.el,\n\t\t\tcNoMods.el,\n\t\t\tcTouch.el\n\t\t]));"

FIELD = ('\t\t\tcNoWarm.el,\n\t\t\tcNoMods.el,\n\t\t\tcTouch.el,\n'
         '\t\t\th("div", { class: "ax-field" }, [\n'
         '\t\t\t\th("label", { for: "ax-set-touch-size", text: "Touch button size" }),\n'
         '\t\t\t\ttouchSizeSel,\n'
         '\t\t\t\th("small", { text: "How big the Bedrock buttons draw on a phone or tablet." }),\n'
         '\t\t\t\ttouchEditBtn\n'
         '\t\t\t])\n\t\t]));')


def main():
    text = PART4.read_text(encoding="utf-8")
    if "ax-set-touch-size" in text:
        print("touch settings already in the launcher")
        return
    if ANCHOR not in text:
        raise SystemExit("patch_launcher_touch: settings anchor missing")
    text = text.replace(ANCHOR, ANCHOR + SCRIPT, 1)
    if FIELD_ANCHOR not in text:
        raise SystemExit("patch_launcher_touch: settings form anchor missing")
    text = text.replace(FIELD_ANCHOR, FIELD, 1)
    PART4.write_text(text, encoding="utf-8")
    print("added the touch settings to the launcher")


if __name__ == "__main__":
    main()
