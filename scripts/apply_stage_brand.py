#!/usr/bin/env python3
"""Apply the Axolotl Client branding to a staged site folder."""
import argparse
import html as html_lib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
BRAND = REPO / "brand"
PAGES = "https://axellgamer.github.io/axolotl-client/"
FEED = "https://raw.githubusercontent.com/Axellgamer/axolotl-client/main/webcraft-version.json"
OFFLINE = "https://github.com/Axellgamer/axolotl-client/releases/latest/download/axolotl-client.html"

CSS = """
/* Axolotl Client theme: dark starry boot screen */
:root { --mojang-red: #0a1428; }
html, body { background: #0a1428; }
#boot {
\tbackground:
\t\tradial-gradient(circle at 50% 42%, rgba(56, 160, 200, 0.22), rgba(10, 20, 40, 0) 58%),
\t\tradial-gradient(circle at 18% 22%, rgba(120, 220, 255, 0.12), rgba(10, 20, 40, 0) 40%),
\t\tradial-gradient(circle at 82% 78%, rgba(150, 120, 255, 0.12), rgba(10, 20, 40, 0) 45%),
\t\turl("boot-bg.png") center / cover no-repeat,
\t\t#0a1428;
}
#logo { width: min(72vw, 440px); height: auto; aspect-ratio: auto; mix-blend-mode: normal; filter: drop-shadow(0 0 18px rgba(80, 200, 240, 0.35)); }
#boot-byline { margin-top: 10px; color: #9fd9ee; font: 600 13px/1.2 system-ui, sans-serif; letter-spacing: 2px; text-transform: uppercase; opacity: .9; }
"""

# The game rewrites the document title while it boots, so keep the tab name.
TITLE_SCRIPT = """<script>
(() => {
  const want = 'Axolotl Client';
  const fix = () => { if (document.title !== want) document.title = want; };
  fix();
  const title = document.querySelector('title');
  if (title) new MutationObserver(fix).observe(title, { childList: true, characterData: true, subtree: true });
  setInterval(fix, 1000);
})();
</script>"""

# Old upstream branding strings that may still be present in staged files.
SCRUB = (
    ("// minecraft-web by chiikabu (https://github.com/chiikabu)", "// Axolotl Client"),
    ("<!-- minecraft-web by chiikabu (https://github.com/chiikabu) -->", "<!-- Axolotl Client -->"),
    ("/* minecraft-web by chiikabu (https://github.com/chiikabu) */", "/* Axolotl Client */"),
    ("chiikabu/minecraft-web", "AxolotlClient"),
    ("https://github.com/chiikabu/webcraft", "https://github.com/Axellgamer/axolotl-client"),
    ("https://raw.githubusercontent.com/chiikabu/webcraft/main/webcraft-version.json", FEED),
    ("https://chiikabu.moe/minecraft/download-silent", OFFLINE),
    ("https://chiikabu.moe/minecraft/download", OFFLINE),
    ("https://chiikabu.moe/dl/ota/manifest.json", "https://raw.githubusercontent.com/Axellgamer/axolotl-client/main/ota/manifest.json"),
    ("webcraft by chiikabu", "by AXOLOCHI"),
    ("Webcraft by chiikabu", "Axolotl Client by AXOLOCHI"),
    ("[webcraft-experiment]", "[axolotl-experiment]"),
    ("[minecraft-web]", "[axolotl]"),
    ("minecraft-web by chiikabu", "Axolotl Client"),
)


def curseforge_proxy_url():
    """Public Worker URL from the repository variable (never the CurseForge API key)."""
    url = os.environ.get("CURSEFORGE_PROXY_URL", "").strip()
    if not url:
        cfg = REPO / "branding" / "curseforge-proxy.txt"
        if cfg.is_file():
            url = cfg.read_text(encoding="utf-8").strip().splitlines()[0].strip() if cfg.read_text(encoding="utf-8").strip() else ""
    return url.rstrip("/")


def patch_curseforge_proxy(text):
    url = curseforge_proxy_url()
    text = re.sub(r'\s*<meta name="axolotl-curseforge-proxy" content="[^"]*"\s*/?>', "", text)
    if url and "</head>" in text:
        meta = '<meta name="axolotl-curseforge-proxy" content="%s" />' % html_lib.escape(url, quote=True)
        text = text.replace("</head>", meta + "\n</head>", 1)
    return text


def layout_store_url():
    """Public layout store Worker URL (never a secret)."""
    url = os.environ.get("LAYOUT_STORE_URL", "").strip()
    if not url:
        cfg = REPO / "branding" / "layout-store.txt"
        if cfg.is_file():
            url = cfg.read_text(encoding="utf-8").strip().splitlines()[0].strip() if cfg.read_text(encoding="utf-8").strip() else ""
    return url.rstrip("/")


def patch_layout_store(text):
    url = layout_store_url()
    text = re.sub(r'\s*<meta name="axolotl-layout-store" content="[^"]*"\s*/?>', "", text)
    if url and "</head>" in text:
        meta = '<meta name="axolotl-layout-store" content="%s" />' % html_lib.escape(url, quote=True)
        text = text.replace("</head>", meta + "\n</head>", 1)
    return text


def mod_reports_url():
    """Public mod report Worker URL (never a secret)."""
    url = os.environ.get("MOD_REPORTS_URL", "").strip()
    if not url:
        cfg = REPO / "branding" / "mod-reports.txt"
        if cfg.is_file():
            url = cfg.read_text(encoding="utf-8").strip().splitlines()[0].strip() if cfg.read_text(encoding="utf-8").strip() else ""
    return url.rstrip("/")


def patch_mod_reports(text):
    url = mod_reports_url()
    text = re.sub(r'\s*<meta name="axolotl-mod-reports" content="[^"]*"\s*/?>', "", text)
    if url and "</head>" in text:
        meta = '<meta name="axolotl-mod-reports" content="%s" />' % html_lib.escape(url, quote=True)
        text = text.replace("</head>", meta + "\n</head>", 1)
    return text


def patch_html(text):
    pairs = [
        ("<title>webcraft</title>", "<title>Axolotl Client</title>"),
        ('aria-label="Loading webcraft"', 'aria-label="Loading Axolotl Client"'),
        ('alt="Mojang Studios"', 'alt="Axolotl Client by AXOLOCHI"'),
        ('<meta name="webcraft-update-feed" content="https://raw.githubusercontent.com/chiikabu/webcraft/main/webcraft-version.json" />',
         '<meta name="webcraft-update-feed" content="%s" />' % FEED),
        ('<meta name="webcraft-download-url" content="https://chiikabu.moe/minecraft/download" />',
         '<meta name="webcraft-download-url" content="%s" />' % PAGES),
        ('<meta name="webcraft-offline-url" content="https://chiikabu.moe/minecraft/download" />',
         '<meta name="webcraft-offline-url" content="%s" />' % OFFLINE),
        ('<meta name="webcraft-offline-silent-url" content="https://chiikabu.moe/minecraft/download-silent" />',
         '<meta name="webcraft-offline-silent-url" content="%s" />' % OFFLINE),
        ('<meta name="webcraft-github-url" content="https://github.com/chiikabu/webcraft" />',
         '<meta name="webcraft-github-url" content="https://github.com/Axellgamer/axolotl-client" />'),
        ('<div id="boot-credit">webcraft by chiikabu</div>', ""),
        ('<div id="boot-credit">by chiikabu</div>', ""),
    ]
    for old, new in pairs:
        text = text.replace(old, new)
    if "want = 'Axolotl Client'" not in text:
        text = text.replace("</body>", TITLE_SCRIPT + "</body>", 1)
    # Keep the byline under the boot logo without repeating the old credit.
    marker = '<img id="logo" src="boot-logo.png" alt="Axolotl Client by AXOLOCHI" />'
    if marker in text and 'id="boot-byline"' not in text:
        if "</head>" in text:
            text = text.replace("</head>", "<style>#boot-byline{margin-top:10px;color:#9fd9ee;font:600 13px/1.2 system-ui,sans-serif;letter-spacing:2px;text-transform:uppercase;opacity:.9}#logo{width:min(72vw,440px);height:auto}</style>\n</head>", 1)
        text = text.replace(marker, marker + '<div id="boot-byline">by AXOLOCHI</div>', 1)
    return text


def rename(text):
    text = re.sub(r"Webcraft(?![A-Za-z])", "Axolotl Client", text)
    for old, new in SCRUB:
        text = text.replace(old, new)
    return text


def patch_auth_vault(text):
    """Let the launcher page create its game frame. The vault blocks all frames; the launcher sets
    window.__axolotlAllowFrame before it creates the ?game=1 iframe, so the game frame stays allowed."""
    if "__axolotlAllowFrame" in text:
        return text
    count = 0
    # Readable auth vault (upstream beta.63+): patch the two frame-guard helpers.
    guard = '\n\t\tif (root.__axolotlAllowFrame || (typeof self !== "undefined" && self.__axolotlAllowFrame)) { return false; }'
    for fn in ("function isBlockedRealmTag(tagName) {", "function nodeContainsBlockedRealm(node, depth) {"):
        if fn in text:
            text = text.replace(fn, fn + guard, 1)
            count += 1
    # Older minified auth vault: patch the inline checks directly.
    if count == 0:
        tag_fn = re.compile(r'function \w+\(e\)\{var t;return"string"==typeof e&&\(e=\w+\(e\),0<=\(t=\w+\(e,":"\)\)&&\(e=\w+\(e,t\+1\)\),\w+\(\w+,e\)\)\}')
        text, n = tag_fn.subn(lambda m: m.group(0).replace("{var t;return", "{if(self.__axolotlAllowFrame)return!1;var t;return", 1), text, count=1)
        count += n
        node_fn = re.compile(r'function \w+\(e,t\)\{if\(e&&"object"==typeof e&&!\(12<\(')
        text, n = node_fn.subn(lambda m: m.group(0).replace("{if(e&&", "{if(self.__axolotlAllowFrame)return!1;if(e&&", 1), text, count=1)
        count += n
    if count != 2:
        raise SystemExit("auth vault frame guard not found; update patch_auth_vault")
    return text


LAUNCHER_ART_CSS = """
/* Axolotl Client art: key art behind the launcher home screen */
#ax-launcher .ax-art-bg {
	background-image: linear-gradient(#121111 0, #121111a8 30%, #121111c8), url("launcher-bg.jpg");
	background-position: center;
	background-size: cover;
	background-repeat: no-repeat;
}
"""

LAUNCHER_DIR = REPO / "target_teavm_263" / "wasm-gc" / "launcher"
LAUNCHER_CSS = REPO / "target_teavm_263" / "wasm-gc" / "minecraft-web-launcher.css"

# These scripts are hash-linked in the mod engine descriptor; renaming them would
# make the offline packager reject the site as a stale engine.
KEEP_UNRENAMED = {"minecraft-web-jvm-translator.js", "minecraft-web-jvm-bridge.js"}


def launcher_js():
    """The launcher script, split under launcher/part*.js.part and joined in name order."""
    return "".join(path.read_text(encoding="utf-8") for path in sorted(LAUNCHER_DIR.glob("part*.js.part")))


def _gate_script(html, needle):
    """Wrap the inline game script that contains needle so it runs only in the game frame (?game=1)."""
    def fix(m):
        attrs, body, close = m.group(1), m.group(2), m.group(3)
        if needle not in body or "__axolotlLauncherMode" in body:
            return m.group(0)
        stripped = body.lstrip()
        lead = body[:len(body) - len(stripped)]
        directive = ""
        dm = re.match(r"([\"'])use strict\1;", stripped)
        if dm:
            directive = dm.group(0)
            stripped = stripped[dm.end():]
        return attrs + lead + directive + "\nif (!window.__axolotlLauncherMode) {\n" + stripped + "\n}\n" + close
    return re.sub(r"(<script[^>]*>)(.*?)(</script>)",
                  lambda m: fix(m) if needle in m.group(2) else m.group(0), html, flags=re.S)


def inject_launcher(html):
    """Embed the launcher UI in the staged index.html. The same page boots the game in a ?game=1 iframe."""
    if not LAUNCHER_DIR.is_dir() or not LAUNCHER_CSS.is_file():
        return html
    if 'id="ax-launcher"' in html:
        return html
    js = launcher_js()
    if not js:
        return html
    css = LAUNCHER_CSS.read_text(encoding="utf-8")
    if "</script" in js.lower() or "<!--" in js or "]] >".replace(" ", "") in js:
        raise SystemExit("launcher script contains a forbidden sequence")
    if "</style" in css.lower():
        raise SystemExit("launcher stylesheet contains </style")
    flag = ('<script>window.__axolotlLauncherMode = '
            '!/[?&]game=1(?:[&#]|$)/.test(location.search || "");</script>')
    html = re.sub(r"(<head(?:\s[^>]*)?>)", lambda m: m.group(1) + flag, html, count=1)
    # The early GPU/WASM bootstrap and the game boot only run inside the ?game=1 iframe.
    html = _gate_script(html, "__minecraftStartEarlyWebGpu")
    html = _gate_script(html, "bootStage")
    html = re.sub(r"(<body(?:\s[^>]*)?>)", lambda m: m.group(1) + '<div id="ax-launcher"></div>', html, count=1)
    css = css + LAUNCHER_ART_CSS
    if "</head>" in html:
        html = html.replace("</head>", "<style id=\"ax-launcher-style\">\n" + css + "\n</style>\n</head>", 1)
    if "</body>" in html:
        html = html.replace("</body>", "<script id=\"ax-launcher-script\">\n" + js + "\n</script>\n</body>", 1)
    return html


VERSION_URLS = {
    "feedUrl": FEED,
    "downloadUrl": PAGES,
    "offlineHtmlUrl": OFFLINE,
    "offlineSilentHtmlUrl": OFFLINE,
    "otaManifestUrl": "https://raw.githubusercontent.com/Axellgamer/axolotl-client/main/ota/manifest.json",
    "githubUrl": "https://github.com/Axellgamer/axolotl-client",
}


def patch_version_info(site):
    """Keep staged and offline builds on the Axolotl update feed, never chiikabu's webcraft feed."""
    path = site / "webcraft-version.json"
    if not path.is_file():
        return
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        return
    if not isinstance(data, dict):
        return
    changed = False
    for key, value in VERSION_URLS.items():
        if key in data and data[key] != value:
            data[key] = value
            changed = True
    if changed:
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--web", default=str(REPO / "site"))
    args = parser.parse_args()
    site = Path(args.web).resolve()
    if not (site / "index.html").is_file():
        raise SystemExit("no staged site at %s" % site)
    if not (BRAND / "icon.png").is_file():
        subprocess.run([sys.executable, str(REPO / "scripts" / "apply_brand.py")], check=True)
    shutil.copyfile(BRAND / "boot-logo.png", site / "boot-logo.png")
    shutil.copyfile(BRAND / "favicon.png", site / "favicon.png")
    shutil.copyfile(BRAND / "panorama_0.png", site / "boot-bg.png")
    if (BRAND / "apple-touch-icon.png").is_file():
        shutil.copyfile(BRAND / "apple-touch-icon.png", site / "apple-touch-icon.png")
    for extra in ("icon.png", "launcher-bg.jpg", "shots-card.jpg", "server-banner.png", "axolothrinth-logo.png"):
        if (BRAND / extra).is_file():
            shutil.copyfile(BRAND / extra, site / extra)

    patch_version_info(site)

    index = site / "index.html"
    index_text = patch_html(index.read_text(encoding="utf-8"))
    index_text = patch_curseforge_proxy(index_text)
    index_text = patch_layout_store(index_text)
    index_text = patch_mod_reports(index_text)
    index.write_text(rename(inject_launcher(index_text)), encoding="utf-8")

    css = site / "minecraft-web.css"
    if css.is_file():
        body = css.read_text(encoding="utf-8")
        if "Axolotl Client theme" not in body:
            css.write_text(rename(body + CSS), encoding="utf-8")

    changed = 0
    paths = list(site.glob("*.js")) + list(site.glob("*.css")) + list((site / "wasm-gc").glob("minecraft-web-*.js"))
    for path in paths:
        if path.name in KEEP_UNRENAMED:
            continue
        raw = path.read_text(encoding="utf-8")
        new = rename(raw)
        if path.name == "minecraft-web-auth-vault.js":
            new = patch_auth_vault(new)
        if new != raw:
            path.write_text(new, encoding="utf-8")
            changed += 1
    print("brand applied to %s (%d files renamed)" % (site, changed))


if __name__ == "__main__":
    main()
