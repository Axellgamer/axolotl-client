#!/usr/bin/env python3
"""Build the single-file download with the Axolotl Client launcher inside.

This is a thin wrapper around scripts/make_offline.py. It adds the launcher
markup, CSS and script (read from the staged index.html that
apply_stage_brand.py already prepared), and it boots the game only inside the
?game=1 frame. The launcher page itself stays idle until the player presses
LAUNCH. All make_offline.py checks and options stay unchanged.

    python scripts/make_offline_launcher.py --web site --formats html \\
        --variants sound --profile fast --out dist/axolotl-client.html
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import make_offline as mo  # noqa: E402

MODE_FLAG = ('<script>window.__axolotlLauncherMode = '
             '!/[?&]game=1(?:[&#]|$)/.test(location.search || "");</script>')

_launcher = {"css": None, "js": None, "logo": None}
_orig_page_parts = mo.page_parts
_orig_render = mo.render


def _gate_js(source):
    """Run a boot script only inside the game frame (?game=1), not on the launcher page."""
    m = re.match(r'\s*(["\'])use strict\1;', source)
    prefix, rest = "", source
    if m:
        prefix = source[:m.end()] + "\n"
        rest = source[m.end():]
    return prefix + "if (!window.__axolotlLauncherMode) {\n" + rest + "\n}"


def _collect_launcher(site):
    index_path = os.path.join(site, "index.html")
    if not os.path.isfile(index_path):
        return None
    with open(index_path, "r", encoding="utf-8") as handle:
        doc = handle.read()
    if 'id="ax-launcher"' not in doc:
        return None
    sm = re.search(r'<style id="ax-launcher-style">(.*?)</style>', doc, re.S)
    jm = re.search(r'<script id="ax-launcher-script">(.*?)</script>', doc, re.S)
    if not sm or not jm:
        return None
    return sm.group(1), jm.group(1)


def _inject(doc):
    css, js, logo = _launcher["css"], _launcher["js"], _launcher["logo"]
    if not css or not js:
        return doc
    css = css.replace('url("boot-bg.png")', 'url("%s")' % logo)
    js = js.replace('"boot-bg.png"', '"%s"' % logo)
    if "</style" in css.lower() or "</script" in js.lower():
        raise ValueError("launcher assets contain a forbidden HTML sequence")
    doc = doc.replace("<title>webcraft</title>", "<title>Axolotl Client</title>")
    doc = doc.replace('aria-label="Loading webcraft"', 'aria-label="Loading Axolotl Client"')
    doc = doc.replace('<meta name="author" content="chiikabu (github.com/chiikabu)" />',
                      '<meta name="author" content="AXOLOCHI (Axolotl Client)" />')
    if MODE_FLAG not in doc and "<head>" in doc:
        doc = doc.replace("<head>", "<head>\n" + MODE_FLAG, 1)
    if 'id="ax-launcher-style"' not in doc and "</head>" in doc:
        doc = doc.replace("</head>", '<style id="ax-launcher-style">\n' + css + "\n</style>\n</head>", 1)
    if 'id="ax-launcher"' not in doc and "<body>" in doc:
        doc = doc.replace("<body>", '<body>\n<div id="ax-launcher"></div>', 1)
    if 'id="ax-launcher-script"' not in doc and "</body>" in doc:
        doc = doc.replace("</body>", '<script id="ax-launcher-script">\n' + js + "\n</script>\n</body>", 1)
    return doc


def page_parts(*args, **kwargs):
    parts = _orig_page_parts(*args, **kwargs)
    _launcher.update(css=None, js=None, logo=parts.get("logo"))
    found = _collect_launcher(mo.SRC)
    if found:
        _launcher["css"], _launcher["js"] = found
    return parts


def render(*args, **kwargs):
    doc = _orig_render(*args, **kwargs)
    if isinstance(doc, str):
        doc = _inject(doc)
    return doc


def main():
    mo.BOOT_SHELL = _gate_js(mo.BOOT_SHELL)
    mo.P_BOOT_BOOTSTRAP = _gate_js(mo.P_BOOT_BOOTSTRAP)
    mo.page_parts = page_parts
    mo.render = render
    return mo.main()


if __name__ == "__main__":
    sys.exit(main())
