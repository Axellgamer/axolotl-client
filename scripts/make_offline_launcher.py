#!/usr/bin/env python3
"""Build the single-file download: the game, with a Features config menu inside it.

This is a thin wrapper around scripts/make_offline.py. It adds the launcher
markup, CSS and script (read from the staged index.html that
apply_stage_brand.py already prepared), embeds the launcher art, the bundled
AXOLOTCHISMP resource pack zips and the release changelog as data so the single
file also works offline.

In this one-file build the page boots straight into the game (no iframe and no
top bar). The native in-game Features button on the title screen and the pause
screen opens a config-style menu (home with logo, News with the changelog, mods,
resource packs, worlds, servers, screenshots, profiles, settings and
Axolothrinth) above the paused game; Done returns to the game. All
make_offline.py checks and options stay unchanged.

    python scripts/make_offline_launcher.py --web site --formats html \\
        --variants sound --profile fast --out dist/axolotl-client.html
"""
import base64
import json
import mimetypes
import os
import re
import sys
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import make_offline as mo  # noqa: E402

MODE_FLAG = ('<script>window.__axolotlLauncherMode = false;'
             'window.__axolotlFeaturesMode = true;</script>')

FEATURES_CSS = r"""
/* One-file build: in-game Features config menu (opened from the native in-game button) */
#ax-launcher.ax-config-open {
	background: rgba(6, 8, 10, 0.66);
	z-index: 100005;
}
#ax-launcher.ax-config-open .ax-fit {
	left: 0 !important; top: 0 !important; width: 100% !important; height: 100% !important;
	transform: none !important; background: transparent !important;
}
#ax-launcher.ax-config-open #ax-home-host, #ax-launcher.ax-config-open #ax-rail-host { display: none !important; }
#ax-launcher.ax-config-open #ax-panel-host { z-index: 50; }
#ax-launcher .ax-cfg-wrap {
	position: absolute; inset: 0; display: flex; align-items: center; justify-content: center;
	padding: 14px; background: rgba(4, 6, 8, 0.6);
}
#ax-launcher .ax-cfg {
	width: min(1080px, 100%); height: min(760px, 100%); display: flex; flex-direction: column;
	background: #1c1b20; border: 2px solid #060607; border-radius: 4px; overflow: hidden;
	box-shadow: 0 0 0 2px #3b3a42 inset, 0 18px 50px rgba(0, 0, 0, 0.65);
	color: #fff; font: 14px Roboto, Arial, sans-serif;
}
#ax-launcher .ax-cfg-head {
	display: flex; align-items: center; gap: 12px; padding: 10px 14px;
	background: #141318; border-bottom: 1px solid #2d2c34; flex: 0 0 auto;
}
#ax-launcher .ax-cfg-logo { height: 34px; width: auto; display: block; }
#ax-launcher .ax-cfg-title { font-size: 18px; font-weight: 700; }
#ax-launcher .ax-cfg-ver { color: #aaa; font-size: 12px; }
#ax-launcher .ax-cfg-done {
	margin-left: auto; padding: 7px 18px; background: #3a3a44; border: 1px solid #000;
	box-shadow: 0 2px 0 #000, 0 1px 0 #ffffff30 inset; color: #fff; font-weight: 700;
	border-radius: 2px; cursor: pointer;
}
#ax-launcher .ax-cfg-done:hover { background: #4a4a57; }
#ax-launcher .ax-cfg-body { flex: 1 1 auto; min-height: 0; display: flex; }
#ax-launcher .ax-cfg-nav {
	flex: 0 0 190px; width: 190px; padding: 12px 10px; background: #151419;
	border-right: 1px solid #2d2c34; overflow-y: auto; display: flex; flex-direction: column; gap: 6px;
}
#ax-launcher .ax-cfg-navbtn {
	display: flex; align-items: center; gap: 8px; width: 100%; padding: 8px 10px;
	border-radius: 3px; background: #2c2c35; border: 1px solid #0a0a0c;
	box-shadow: 0 1px 0 #ffffff1c inset; color: #e8e8ee; font-size: 13px; cursor: pointer; text-align: left;
}
#ax-launcher .ax-cfg-navbtn:hover { background: #3a3a46; color: #fff; }
#ax-launcher .ax-cfg-navbtn.on { background: #1de9b6; color: #06130b; font-weight: 700; }
#ax-launcher .ax-cfg-content {
	position: relative !important; left: auto !important; top: auto !important;
	width: auto !important; height: auto !important; flex: 1 1 auto; min-width: 0;
	overflow-y: auto; padding: 18px 22px 24px !important; background: #1c1b20 !important;
	border-radius: 0 !important; white-space: normal;
}
#ax-launcher .ax-cfg-home {
	display: flex; flex-direction: column; align-items: center; text-align: center;
	gap: 8px; padding: 8px 0 4px;
}
#ax-launcher .ax-cfg-home img { max-height: 84px; width: auto; max-width: 82%; object-fit: contain; }
#ax-launcher .ax-cfg-home h2 { margin: 4px 0 0; font-size: 22px; font-weight: 600; }
#ax-launcher .ax-cfg-sub { color: #bbb; font-size: 13px; }
#ax-launcher .ax-cfg-note { color: #bbb; font-size: 13px; margin: 2px 0 6px; white-space: normal; }
#ax-launcher .ax-cfg-grid {
	display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
	gap: 10px; width: 100%; margin-top: 10px;
}
#ax-launcher .ax-cfg-tile {
	display: flex; align-items: center; gap: 8px; padding: 10px 12px;
	background: #2c2c35; border: 1px solid #0a0a0c; border-radius: 3px;
	box-shadow: 0 1px 0 #ffffff1c inset; color: #e8e8ee; font-size: 13px; cursor: pointer; text-align: left;
}
#ax-launcher .ax-cfg-tile:hover { background: #3a3a46; color: #fff; }
@media (max-width: 640px) {
	#ax-launcher .ax-cfg-nav { flex-basis: 118px; width: 118px; padding: 8px 6px; }
	#ax-launcher .ax-cfg-navbtn { padding: 7px 6px; font-size: 12px; gap: 5px; }
	#ax-launcher .ax-cfg-content { padding: 12px 12px 18px !important; }
	#ax-launcher .ax-cfg-ver { display: none; }
}
"""

LAUNCHER_ART = (
    "icon.png", "launcher-bg.jpg", "shots-card.jpg", "server-banner.png",
    "boot-bg.png", "title-logo.png",
    "menu/bg.mp4", "menu/logo.png", "menu/left_shade.png", "menu/bottom_bar.png",
    "menu/btn_singleplayer.png", "menu/btn_singleplayer_hover.png",
    "menu/btn_multiplayer.png", "menu/btn_multiplayer_hover.png",
    "menu/btn_mods.png", "menu/btn_mods_hover.png",
    "menu/btn_shaders.png", "menu/btn_shaders_hover.png",
    "menu/btn_options.png", "menu/btn_options_hover.png",
    "menu/btn_performance.png", "menu/btn_performance_hover.png",
    "menu/btn_features.png", "menu/btn_features_hover.png",
    "menu/btn_resource_packs.png", "menu/btn_resource_packs_hover.png",
    "profile/glass_panel.png", "profile/tab_account_active.png", "profile/tab_account_idle.png",
    "profile/tab_skin_active.png", "profile/tab_skin_idle.png",
    "profile/tab_relays_active.png", "profile/tab_relays_idle.png",
    "profile/tab_cosmetics_active.png", "profile/tab_cosmetics_idle.png",
    "profile/back_normal.png", "profile/back_hover.png",
    "profile/save_normal.png", "profile/save_hover.png",
    "profile/equip_normal.png", "profile/equip_hover.png",
    "profile/add_relay_normal.png", "profile/add_relay_hover.png",
    "profile/sign_in_with_microsoft_normal.png", "profile/sign_in_with_microsoft_hover.png",
    "profile/sign_out_normal.png", "profile/sign_out_hover.png",
    "profile/microsoft_connected_card.png",
)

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


def _data_uri(path):
    raw = Path(path).read_bytes()
    mime = mimetypes.guess_type(str(path))[0] or "application/octet-stream"
    return "data:%s;base64,%s" % (mime, base64.b64encode(raw).decode("ascii"))


def _embed_art(source, site):
    """Replace launcher asset file names with data URIs from the staged site."""
    if not source:
        return source
    for name in LAUNCHER_ART:
        path = os.path.join(site, name)
        if not os.path.isfile(path):
            continue
        uri = _data_uri(path)
        source = source.replace('"%s"' % name, '"%s"' % uri)
        source = source.replace("'%s'" % name, "'%s'" % uri)
        source = source.replace("url(%s)" % name, "url(%s)" % uri)
    return source


def _packs_script(site):
    """Bundled pack zips as data URIs, so Add/ensureBundledPacks works from one file."""
    packs_dir = os.path.join(site, "packs")
    if not os.path.isdir(packs_dir):
        return ""
    packs = {}
    for entry in sorted(os.listdir(packs_dir)):
        if not entry.lower().endswith(".zip"):
            continue
        packs[entry] = _data_uri(os.path.join(packs_dir, entry))
    if not packs:
        return ""
    payload = json.dumps(packs, separators=(",", ":")).replace("</", "<\\/")
    return "<script>window.__AXOLOTL_BUNDLED_PACK_URLS=" + payload + ";</script>\n"


def _version_script(site):
    """Release changelog for the launcher News page, so it works from file:// too."""
    path = os.path.join(site, "webcraft-version.json")
    if not os.path.isfile(path):
        return ""
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return ""
    if not isinstance(data, dict) or not isinstance(data.get("releases"), list):
        return ""
    payload = {
        "version": data.get("version", ""),
        "minecraftVersion": data.get("minecraftVersion", ""),
        "releaseDate": data.get("releaseDate", ""),
        "releases": data.get("releases", []),
    }
    raw = json.dumps(payload, separators=(",", ":"), ensure_ascii=True).replace("</", "<\\/")
    return "<script>window.__AXOLOTL_VERSION_DATA=" + raw + ";</script>\n"


def _meta_tags(site):
    """Copy the public proxy/store URL meta tags from the staged site (never an API key)."""
    index_path = os.path.join(site, "index.html")
    if not os.path.isfile(index_path):
        return ""
    with open(index_path, "r", encoding="utf-8") as handle:
        doc = handle.read()
    found = []
    for name in ("axolotl-curseforge-proxy", "axolotl-layout-store", "axolotl-mod-reports", "axolotl-community-configs"):
        m = re.search(r'<meta name="' + re.escape(name) + r'" content="[^"]*"\s*/?>', doc)
        if m:
            found.append(m.group(0))
    return "\n".join(found)


def _inject(doc):
    css, js, logo = _launcher["css"], _launcher["js"], _launcher["logo"]
    if not css or not js:
        return doc
    meta_tags = _meta_tags(mo.SRC)
    if meta_tags and "</head>" in doc:
        add = [tag for tag in meta_tags.split("\n") if tag and ('name="' + tag.split('name="', 1)[1].split('"', 1)[0] + '"') not in doc]
        if add:
            doc = doc.replace("</head>", "\n".join(add) + "\n</head>", 1)
    css = _embed_art(css, mo.SRC) + FEATURES_CSS
    js = _embed_art(js, mo.SRC)
    if "boot-bg.png" in css and logo:
        css = css.replace('url("boot-bg.png")', 'url("%s")' % logo)
    if '"boot-bg.png"' in js and logo:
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
        packs_js = _packs_script(mo.SRC)
        version_js = _version_script(mo.SRC)
        doc = doc.replace("</body>", packs_js + version_js + '<script id="ax-launcher-script">\n' + js + "\n</script>\n</body>", 1)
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
