#!/usr/bin/env python3
"""Apply the Axolotl Client branding to a staged site folder."""
import argparse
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
#boot-credit { margin-top: 6px; color: #7d93ab; font: 400 11px/1.2 system-ui, sans-serif; letter-spacing: 1px; }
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


def patch_html(text):
    pairs = [
        ("<title>webcraft</title>", "<title>Axolotl Client</title>"),
        ('<meta name="theme-color" content="#ef323d" />', '<meta name="theme-color" content="#0a1428" />'),
        ('aria-label="Loading webcraft"', 'aria-label="Loading Axolotl Client"'),
        ('alt="Mojang Studios"', 'alt="Axolotl Client by AXOLOCHI"'),
        ('<img id="logo" src="boot-logo.png" alt="Axolotl Client by AXOLOCHI" />',
         '<img id="logo" src="boot-logo.png" alt="Axolotl Client by AXOLOCHI" />'
         '<div id="boot-byline">by AXOLOCHI</div>'
         '<div id="boot-credit">webcraft by chiikabu</div>'),
        ("background:#ef323d;", "background:#0a1428;"),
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
    ]
    for old, new in pairs:
        text = text.replace(old, new)
    if "want = 'Axolotl Client'" not in text:
        text = text.replace("</body>", TITLE_SCRIPT + "</body>", 1)
    return text


def rename(text):
    return re.sub(r"Webcraft(?![A-Za-z])", "Axolotl Client", text)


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

    index = site / "index.html"
    index.write_text(patch_html(index.read_text(encoding="utf-8")), encoding="utf-8")

    css = site / "minecraft-web.css"
    if css.is_file():
        body = css.read_text(encoding="utf-8")
        if "Axolotl Client theme" not in body:
            css.write_text(body + CSS, encoding="utf-8")

    changed = 0
    for path in list(site.glob("*.js")) + list((site / "wasm-gc").glob("minecraft-web-*.js")):
        raw = path.read_text(encoding="utf-8")
        new = rename(raw)
        if new != raw:
            path.write_text(new, encoding="utf-8")
            changed += 1
    print("brand applied to %s (%d scripts renamed)" % (site, changed))


if __name__ == "__main__":
    main()
