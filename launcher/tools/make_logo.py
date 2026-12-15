r"""Draw the launcher's stand-in logo and icons (data\logo): the working title's letters in gold on a dark tile.

    python launcher\tools\make_logo.py

Needs Pillow. A stand-in until the owner picks the name and the art: nothing in it comes from a game.
"""
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "data", "logo")
GOLD, DARK, EDGE = (232, 184, 74), (18, 20, 28), (120, 92, 30)


def font(size):
    for name in ("bahnschrift.ttf", "segoeuib.ttf", "arialbd.ttf"):
        try:
            return ImageFont.truetype(os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", name), size)
        except OSError:
            pass
    return ImageFont.load_default()


def tile(size, text):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    r = max(2, size // 6)
    d.rounded_rectangle([0, 0, size - 1, size - 1], radius=r, fill=DARK, outline=EDGE, width=max(1, size // 32))
    f = font(int(size * (0.5 if len(text) <= 2 else 0.3)))
    box = d.textbbox((0, 0), text, font=f)
    d.text(((size - (box[2] - box[0])) / 2 - box[0], (size - (box[3] - box[1])) / 2 - box[1]), text, font=f, fill=GOLD)
    return im


def main():
    os.makedirs(OUT, exist_ok=True)
    for s in (16, 24, 32, 48, 64, 128, 256):
        tile(s, "OH" if s < 48 else "OHERA").save(os.path.join(OUT, f"icon-{s}.png"))
    tile(256, "OHERA").save(os.path.join(OUT, "opfg.ico"), sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    w, h = 640, 200
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = font(150)
    box = d.textbbox((0, 0), "OHERA", font=f)
    d.text(((w - (box[2] - box[0])) / 2 - box[0], (h - (box[3] - box[1])) / 2 - box[1]), "OHERA", font=f, fill=GOLD,
           stroke_width=3, stroke_fill=EDGE)
    im.save(os.path.join(OUT, "opfg-logo.png"))


if __name__ == "__main__":
    main()
