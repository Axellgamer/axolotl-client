#!/usr/bin/env python3
"""Build the Axolotl Client brand images and place the title textures."""
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

REPO = Path(__file__).resolve().parents[1]
BRAND = REPO / "brand"
FILES = REPO / "files"
RES = REPO / "target_teavm_263" / "src" / "main" / "resources" / "assets" / "minecraft"
TITLE = RES / "textures" / "gui" / "title"
SPRITES = RES / "textures" / "gui" / "sprites" / "axolotl"
BRANDING = REPO / "branding"
LOGO_SRC = BRANDING / "minecraft_title.png"
PFP_SRC = BRANDING / "axolotl_pfp.png"
ART = {
    "launcher_bg.jpg": "launcher-bg.jpg",
    "launcher_screenshots_card.jpg": "shots-card.jpg",
    "server_bucket_banner.png": "server-banner.png",
    "axolothrinth_logo.png": "axolothrinth-logo.png",
}
ICONS = ("mods", "shaders", "customize")


def run(script):
    subprocess.run([sys.executable, str(REPO / "tools" / "brand" / script)], check=True)


def square_crop(image, size):
    width, height = image.size
    side = min(width, height)
    left, top = (width - side) // 2, (height - side) // 2
    return image.crop((left, top, left + side, top + side)).resize((size, size), Image.LANCZOS)


def main():
    BRAND.mkdir(exist_ok=True)
    if "--force" in sys.argv or not (BRAND / "panorama_5.png").is_file():
        run("make_brand.py")
    run("make_icons.py")

    logo = BRAND / "title-logo.png"
    if LOGO_SRC.is_file():
        image = Image.open(LOGO_SRC).convert("RGBA")
        image.save(logo)
        print("logo from %s (%dx%d)" % (LOGO_SRC.name, *image.size))
    else:
        print("warning: %s is missing, using the drawn wordmark" % LOGO_SRC.relative_to(REPO))
        canvas = Image.new("RGBA", (1024, 288), (0, 0, 0, 0))
        wordmark = Image.open(BRAND / "title-wordmark.png").convert("RGBA")
        canvas.alpha_composite(wordmark, ((1024 - wordmark.width) // 2, (288 - wordmark.height) // 2))
        canvas.save(logo)
    shutil.copyfile(logo, BRAND / "boot-logo.png")
    for src, dst in ART.items():
        if (BRANDING / src).is_file():
            shutil.copyfile(BRANDING / src, BRAND / dst)

    if PFP_SRC.is_file():
        pfp = Image.open(PFP_SRC).convert("RGBA")
        square_crop(pfp, 512).save(BRAND / "icon.png")
        square_crop(pfp, 64).save(BRAND / "favicon.png")
        square_crop(pfp, 180).save(BRAND / "apple-touch-icon.png")
        axo = RES / "textures" / "gui" / "axolotl"
        axo.mkdir(parents=True, exist_ok=True)
        square_crop(pfp, 64).save(axo / "server_icon.png")
        print("profile picture from %s" % PFP_SRC.name)
    banner = BRANDING / "server_bucket_banner.png"
    if banner.is_file():
        axo = RES / "textures" / "gui" / "axolotl"
        axo.mkdir(parents=True, exist_ok=True)
        Image.open(banner).convert("RGBA").resize((256, 256), Image.LANCZOS).save(axo / "server_banner.png")

    (TITLE / "background").mkdir(parents=True, exist_ok=True)
    SPRITES.mkdir(parents=True, exist_ok=True)
    mark = Image.open(logo).convert("RGBA")
    scale = min(256 / mark.width, 44 / mark.height)
    mark = mark.resize((max(1, round(mark.width * scale)), max(1, round(mark.height * scale))), Image.LANCZOS)
    canvas = Image.new("RGBA", (256, 64), (0, 0, 0, 0))
    canvas.alpha_composite(mark, ((256 - mark.width) // 2, (44 - mark.height) // 2))
    canvas.save(TITLE / "minecraft.png")
    Image.new("RGBA", (128, 16), (0, 0, 0, 0)).save(TITLE / "edition.png")
    for i in range(6):
        shutil.copyfile(BRAND / ("panorama_%d.png" % i), TITLE / "background" / ("panorama_%d.png" % i))
    shutil.copyfile(BRAND / "panorama_overlay.png", TITLE / "background" / "panorama_overlay.png")
    for name in ICONS:
        shutil.copyfile(BRAND / "icons" / (name + ".png"), SPRITES / (name + ".png"))
    print("brand images applied")


if __name__ == "__main__":
    main()
