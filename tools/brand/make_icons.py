"""Draw the three small title-screen icons (mods, shaders, customize)."""
import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "brand", "icons")
INK = (238, 244, 252, 255)
SHADE = (150, 168, 190, 255)
PINK = (255, 128, 214, 255)
DARK = (22, 28, 44, 255)


def new():
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


def mods():
    img, d = new()
    d.rectangle([2, 5, 13, 14], fill=INK, outline=DARK)
    d.rectangle([2, 5, 13, 7], fill=SHADE)
    d.rectangle([7, 5, 8, 14], fill=SHADE)
    d.line([2, 9, 13, 9], fill=SHADE)
    d.rectangle([5, 1, 10, 3], fill=PINK)
    d.rectangle([7, 1, 8, 4], fill=PINK)
    return img


def shaders():
    img, d = new()
    d.polygon([(7, 1), (9, 6), (14, 8), (9, 9), (7, 14), (6, 9), (1, 8), (6, 6)], fill=INK)
    d.point((7, 7), fill=PINK)
    d.line([1, 2, 3, 3], fill=SHADE)
    d.line([13, 12, 14, 13], fill=SHADE)
    return img


def customize():
    img, d = new()
    for y, knob in ((3, 5), (8, 10), (13, 3)):
        d.line([1, y, 14, y], fill=SHADE)
        d.rectangle([knob - 1, y - 1, knob + 1, y + 1], fill=INK, outline=DARK)
    return img


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, draw in (("mods", mods), ("shaders", shaders), ("customize", customize)):
        draw().save(os.path.join(OUT, name + ".png"))
    print("icons written to", OUT)


if __name__ == "__main__":
    main()
