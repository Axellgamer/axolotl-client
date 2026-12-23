"""Draw the fallback Axolotl Client brand images (used until the art is added)."""
import os
import random

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "brand")
PINK = (255, 132, 218, 255)
PINK_D = (168, 52, 140, 255)
INK = (12, 14, 26, 255)
WHITE = (245, 252, 255, 255)

FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def text_width(text, scale, spacing=1):
    if not text:
        return 0
    return (len(text) * (5 + spacing) - spacing) * scale


def draw_text(draw, text, x, y, scale, color, shadow=None, spacing=1):
    if shadow:
        draw_text(draw, text, x + scale * 2, y + scale * 2, scale, shadow, None, spacing)
    cx = x
    for ch in text.upper():
        glyph = FONT.get(ch, FONT[" "])
        for row, bits in enumerate(glyph):
            for col, bit in enumerate(bits):
                if bit == "1":
                    draw.rectangle([cx + col * scale, y + row * scale,
                                    cx + (col + 1) * scale - 1, y + (row + 1) * scale - 1], fill=color)
        cx += (5 + spacing) * scale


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


def make_wordmark(path):
    img = Image.new("RGBA", (1024, 288), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    name, byline = "AXOLOTL CLIENT", "BY AXOLOCHI"
    name_scale, by_scale = 11, 5
    nw = text_width(name, name_scale)
    bw = text_width(byline, by_scale)
    top = 96
    draw_text(d, name, (1024 - nw) // 2, top, name_scale, PINK, shadow=PINK_D)
    draw_text(d, byline, (1024 - bw) // 2, top + 7 * name_scale + 24, by_scale, WHITE)
    img.save(path)


def make_icon(size=1024):
    img = starfield(size, seed=11, stars=900)
    d = ImageDraw.Draw(img)
    cx = cy = size // 2
    head = int(size * 0.34)
    for dx in (-1, 1):
        for dy in (-0.55, 0.0, 0.55):
            gx = cx + dx * int(head * 0.95)
            gy = cy + int(head * dy)
            d.ellipse([gx - head // 4, gy - head // 5, gx + head // 4, gy + head // 5], fill=PINK_D)
    d.ellipse([cx - head, cy - head, cx + head, cy + head], fill=PINK)
    eye = head // 5
    for dx in (-1, 1):
        d.ellipse([cx + dx * head // 2 - eye, cy - eye // 2 - eye,
                   cx + dx * head // 2 + eye, cy - eye // 2 + eye], fill=INK)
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
