r"""Side by side: what a part of the picture looks like in a window, by the two settings that decide it.

    python -I tools\build\clarity.py <out folder> <name> --frames 1=<f.png> 2=<f.png> 3=<f.png> ...
           --part X,Y,W,H [--screen top|bottom] --window 1440 [--both]

The frames are the same frame of the game saved by tools\build\drive.py at several internal resolutions
(--env ZAKURO_RESOLUTION=n: Zakuro's setting `resolution`, how many times the console's the GPU draws at); the
number before `=` is that n. --part is the piece to compare, in the console's own pixels of that screen (400 x
240 the top one, 320 x 240 the bottom one). --window is the window's height in pixels; the screen is as high
as the window (a fight: the top screen alone), or with --both the two screens stand side by side at one
height and fill the window's width at 16:9 (a menu), which is no whole multiple.

One sheet is written, <out>\<name>-<window>.png: a row for each internal resolution, a column for each of
Zakuro's three ways to bring the drawn picture to the window (its setting `filter`):

    smooth   blended between pixels (bilinear)
    sharp    whole pixels kept, blended only where two meet (nearest by the whole part of the scale, then
             bilinear for the rest)
    pixels   every pixel the nearest one

Every cell is the same piece at the window's own size, one to one: what a monitor of that height shows. The
scaling is done here with those three rules, it is not a picture of the window. The sheets are game output:
keep them under work\.
"""
import argparse
import os
import sys

from PIL import Image, ImageDraw

FILTERS = ("smooth", "sharp", "pixels")


def shown(piece, size, how, scale):
    if how == "pixels":
        return piece.resize(size, Image.NEAREST)
    if how == "smooth":
        return piece.resize(size, Image.BILINEAR)
    whole = max(1, int(scale))
    return piece.resize((piece.width * whole, piece.height * whole), Image.NEAREST).resize(size, Image.BILINEAR)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("name")
    ap.add_argument("--frames", nargs="+", required=True)
    ap.add_argument("--part", required=True)
    ap.add_argument("--screen", default="top", choices=("top", "bottom"))
    ap.add_argument("--window", type=int, default=1440)
    ap.add_argument("--both", action="store_true")
    a = ap.parse_args()
    x, y, w, h = (int(v) for v in a.part.split(","))
    # how many window pixels a pixel of the console is
    zoom = a.window * 16 / 9 / 720 if a.both else a.window / 240
    size = (round(w * zoom), round(h * zoom))
    rows = []
    for item in a.frames:
        n, path = item.split("=", 1)
        n = int(n)
        frame = Image.open(path).convert("RGB")
        if frame.width != 400 * n:
            sys.exit(f"{path} is {frame.width} wide, not {400 * n}: not a frame at {n}x")
        left, top = (0, 0) if a.screen == "top" else (40 * n, 240 * n)
        piece = frame.crop((left + x * n, top + y * n, left + (x + w) * n, top + (y + h) * n))
        rows.append((n, [shown(piece, size, how, zoom / n) for how in FILTERS]))
    pad, head, side = 8, 28, 150
    sheet = Image.new("RGB", (side + len(FILTERS) * (size[0] + pad), head + len(rows) * (size[1] + pad)), (24, 24, 24))
    draw = ImageDraw.Draw(sheet)
    for c, how in enumerate(FILTERS):
        draw.text((side + c * (size[0] + pad) + 4, 8), f"filter = {how}", fill="white")
    for r, (n, cells) in enumerate(rows):
        at = head + r * (size[1] + pad)
        draw.text((6, at + 4), f"resolution = {n}", fill="white")
        draw.text((6, at + 20), f"drawn {400 * n} x {240 * n}", fill=(170, 170, 170))
        draw.text((6, at + 36), f"shown x {zoom / n:.2f}", fill=(170, 170, 170))
        for c, cell in enumerate(cells):
            sheet.paste(cell, (side + c * (size[0] + pad), at))
    os.makedirs(a.out, exist_ok=True)
    out = os.path.join(a.out, f"{a.name}-{a.window}.png")
    sheet.save(out)
    print(out, sheet.size, f"a console pixel is {zoom:.3f} window pixels")


if __name__ == "__main__":
    main()
