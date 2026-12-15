r"""One picture of the screens a run dumped (`ZAKURO_DUMP_AT=frame,frame,...`), to look at a run without a window.

    python -I netplay\tools\sheet.py <run name> [--cols N] [--bottom]

Reads `work\opfg-rollback\<run>\tmp\zakuro-top-<frame>.ppm` (and the bottom screens with --bottom) and writes
`work\opfg-rollback\<run>\sheet.png`. The pictures are game output: they stay in `work\`.
"""
import argparse
import glob
import os
import re
import sys

from PIL import Image, ImageDraw

MAIN = os.environ.get("OPFG_MAIN") or r"<your checkout>/"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("run")
    p.add_argument("--cols", type=int, default=4)
    p.add_argument("--bottom", action="store_true")
    a = p.parse_args()
    run = os.path.join(MAIN, "work", "opfg-rollback", a.run)
    shots = []
    for path in glob.glob(os.path.join(run, "tmp", "zakuro-top-*.ppm")):
        m = re.search(r"zakuro-top-(\d+)\.ppm$", path)
        if m:
            shots.append((int(m.group(1)), path))
    if not shots:
        sys.exit(f"no screen dumps in {run}\tmp")
    shots.sort()
    tiles = []
    for frame, path in shots:
        top = Image.open(path).convert("RGB")
        tile = top
        if a.bottom:
            bottom_path = path.replace("zakuro-top-", "zakuro-bottom-")
            if os.path.exists(bottom_path):
                bottom = Image.open(bottom_path).convert("RGB")
                tile = Image.new("RGB", (top.width, top.height + bottom.height))
                tile.paste(top, (0, 0))
                tile.paste(bottom, ((top.width - bottom.width) // 2, top.height))
        ImageDraw.Draw(tile).text((4, 2), str(frame), fill=(255, 255, 0))
        tiles.append(tile)
    w, h = max(t.width for t in tiles), max(t.height for t in tiles)
    cols = min(a.cols, len(tiles))
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * h))
    for i, tile in enumerate(tiles):
        sheet.paste(tile, ((i % cols) * w, (i // cols) * h))
    out = os.path.join(run, "sheet.png")
    sheet.save(out)
    print(out)


if __name__ == "__main__":
    main()
