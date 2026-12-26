#!/usr/bin/env python3
"""Apply the Axolotl Client launcher (build-31: Modrinth-style home, rail, panels, CurseForge source).

The launcher scripts and stylesheet are tracked files under
target_teavm_263/wasm-gc/. This step verifies that the new launcher files are
the ones that will be staged, then copies the launcher-only assets into site/:
the title logo and the bundled AXOLOTCHISMP resource packs.

It runs during the Pages build, after `python build.py site` and before
scripts/apply_stage_brand.py and scripts/apply_art_css.py.
"""
import shutil
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
LS = REPO / "target_teavm_263" / "wasm-gc" / "launcher"
CSS = REPO / "target_teavm_263" / "wasm-gc" / "minecraft-web-launcher.css"

PARTS = ["part1.js.part", "part2.js.part", "part3.js.part", "part3z.js.part", "part4.js.part"]

# Anchors that must exist in the tracked launcher files. If they are missing, the
# design or one of its real integrations was replaced and the build should stop.
REQUIRED_JS = [
    "AXOLOTL_LAUNCHER_V4",
    'var DB_NAME = "minecraft_web263"',
    'var LS_PROFILES = "axolotl.launcher.profiles"',
    'var PACK_MODE_KEY = "axolotl.packs.mode"',
    "function installMrpackBytes(",
    "function resolveDependencies(",
    'emit("launch"',
    'emit("import"',
    'emit("toggle"',
    "function renderProfilesPage(",
    "function renderModsPage(",
    "function renderPacksPage(",
    "function renderSavesPage(",
    "function renderMultiplayerPage(",
    "function renderScreenshotsPage(",
    "function renderAxolothrinth(",
    "function renderFiles(",
    "function fmScan(",
    "function fmBuildZip(",
    "function fmDrawEditor(",
    "function cfProxyUrl(",
    "function cfInstallMod(",
    "function cfInstallModpack(",
    "function renderStorePage(",
    "function layoutStoreUrl(",
    "function layoutPreview(",
    "window.__axolotlModReports",
    "function renderModReports(",
    "function openModReportDialog(",
]
REQUIRED_CSS = ["#ax-launcher .ax-fit", "#ax-launcher .panel", "#ax-launcher .launchbtn",
                "#ax-launcher .ax-fm-side", "#ax-launcher .ax-fm-row", "#ax-launcher .ax-fm-text",
                "#ax-launcher .ax-store-grid", "#ax-launcher .ax-layout-preview",
                "#ax-launcher .ax-mod-overlay", "#ax-launcher .ax-report-dialog"]


def verify_launcher():
    missing = []
    joined = ""
    for name in PARTS:
        path = LS / name
        if not path.is_file():
            missing.append("missing file %s" % path)
            continue
        joined += path.read_text(encoding="utf-8")
    for needle in REQUIRED_JS:
        if needle not in joined:
            missing.append("JS anchor missing: %s" % needle)
    if not CSS.is_file():
        missing.append("missing stylesheet %s" % CSS)
    else:
        css = CSS.read_text(encoding="utf-8")
        for needle in REQUIRED_CSS:
            if needle not in css:
                missing.append("CSS anchor missing: %s" % needle)
    if missing:
        raise SystemExit("patch_launcher: launcher files are not the build-38 launcher:\n  " + "\n  ".join(missing))


def copy_site_assets():
    site = REPO / "site"
    if not site.is_dir():
        return False
    copied = False
    logo = REPO / "brand" / "title-logo.png"
    if logo.is_file():
        shutil.copyfile(logo, site / "title-logo.png")
        copied = True
    packs = REPO / "branding" / "packs"
    if packs.is_dir():
        dst = site / "packs"
        dst.mkdir(exist_ok=True)
        for zip_path in sorted(packs.glob("*.zip")):
            shutil.copyfile(zip_path, dst / zip_path.name)
            copied = True
    return copied


def main():
    verify_launcher()
    copied = copy_site_assets()
    if copied:
        print("launcher assets copied to site")
    print("launcher patched" if copied else "launcher verified")


if __name__ == "__main__":
    main()
