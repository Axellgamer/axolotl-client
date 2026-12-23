"""Draw the fallback Axolotl Client brand images (used until the art is added)."""
import os
import random

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "brand")
PINK = (255, 132, 218, 255)
PINK_D = (206, 84, 176, 255)
INK = (14, 16, 30, 255)
WHITE = (245, 252, 255, 255)


def starfield(size, seed=7, stars=1400):
    rnd = random.Random(seed)
    img = Image.new("RGBA", (size, size))
    d = ImageDraw.Draw(img)
    for y in range(size):
        t = y / (size - 1)
        d.line([(0, y), (size, y)], fill=(int(4 + 8 * t), int(9 + 20 * t), int(28 + 46 * t), 255))
    palette = [(255, 255, 255), (200, 235, 255), (255, 214, 245), (255, 240, 190), (150, 240, 255)]
    for _ in range(stars):
        x, y = rnd.randrange(size), rnd.randrange(size)
        c = palette[rnd.randrange(len(palette))]
        s = rnd.choice([1, 1, 2, 2, 3])
        d.rectangle([x, y, x + s - 1, y + s - 1], fill=c + (255,))
        if rnd.random() < 0.05:
            arm = rnd.choice([6, 8, 10])
            d.line([(x - arm, y), (x + arm, y)], fill=c + (150,))
            d.line([(x, y - arm), (x, y + arm)], fill=c + (150,))
    return img


def font(size):
    for name in ("DejaVuSans-Bold.ttf", "Arial Bold.ttf", "arialbd.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def make_wordmark(path):
    img = Image.new("RGBA", (1024, 288), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    name, byline = "AXOLOTL CLIENT", "BY AXOLOCHI"
    big, small = font(104), font(40)
    w = d.textlength(name, font=big)
    d.text(((1024 - w) / 2 + 5, 100), name, font=big, fill=PINK_D)
    d.text(((1024 - w) / 2, 105), name, font=big, fill=PINK)
    w = d.textlength(byline, font=small)
    d.text(((1024 - w) / 2, 210), byline, font=small, fill=WHITE)
    img.save(path)


def make_icon(size=1024):
    img = starfield(size, seed=11, stars=900)
    d = ImageDraw.Draw(img)
    cx = cy = size // 2
    head = int(size * 0.36)
    d.ellipse([cx - head, cy - head, cx + head, cy + head], fill=PINK)
    for dx in (-1, 1):
        for angle in (-40, 0, 40):
            gx = cx + dx * int(head * 0.95)
            gy = cy + int(head * 0.55 * angle / 40)
            d.ellipse([gx - head // 4, gy - head // 5, gx + head // 4, gy + head // 5], fill=PINK_D)
    eye = head // 5
    for dx in (-1, 1):
        d.ellipse([cx + dx * head // 2 - eye, cy - eye // 2 - eye, cx + dx * head // 2 + eye, cy - eye // 2 + eye], fill=INK)
    d.arc([cx - head // 2, cy, cx + head // 2, cy + head // 2], 20, 160, fill=INK, width=max(4, head // 14))
    return img


def main():
    os.makedirs(OUT, exist_ok=True)
    make_wordmark(os.path.join(OUT, "title-wordmark.png"))
    icon = make_icon()
    icon.save(os.path.join(OUT, "icon.png"))
    icon.resize((64, 64), Image.LANCZOS).save(os.path.join(OUT, "favicon.png"))
    for i in range(6):
        starfield(1024, seed=100 + i, stars=900).save(os.path.join(OUT, "panorama_%d.png" % i))
    Image.new("RGBA", (1, 1), (0, 0, 0, 0)).save(os.path.join(OUT, "panorama_overlay.png"))
    print("brand images written to", OUT)


if __name__ == "__main__":
    main()
