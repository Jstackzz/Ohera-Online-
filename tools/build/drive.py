r"""Run the game without a window, press buttons from a script, and save pictures of chosen frames.

    python -I tools\build\drive.py <run name> --frames N [options]

It runs Zakuro's own headless harness (`external\zakuro`, example `boot`) on the prepared images in
`build\<game>\` with the recompiled library, and writes into `work\opfg-runtime\<run name>\`:

    out.txt       everything the harness printed (threads, missing service commands, speed)
    fNNNNNN.png   both screens at frame N (top over bottom), for every frame asked for
    sheet.png     all of those in one picture, each labelled with its frame number

Options:
    --game op-jp            which prepared game under build\ (default op-jp)
    --zakuro DIR            the Zakuro tree whose harness to run (else OPFG_ZAKURO, else external\zakuro)
    --recomp DIR            the folder of the recompiled library (else build\<game>\recomp), as build.py --out
    --input SCRIPT          `300:A,420:DOWN+A,500:@160x120` each entry is held for 6 frames from its frame;
                            @XxY touches the bottom screen; CUP/CDOWN/CLEFT/CRIGHT push the circle pad.
                            `300-420:RIGHT` holds for the whole range. May be given several times.
    --dump 100,200          frames to save pictures of
    --dump-every K[:FROM]   also every K frames (from FROM)
    --data DIR              the save folder (default work\opfg-runtime\data); a new folder is a first boot
    --load FILE             start from a saved state (the run continues at the state's frame)
    --save FRAME:FILE       save a state at that frame
    --hw                    draw on the GPU (Vulkan) instead of in software
    --interp                interpreter only, no recompiled code
    --wav FILE              write everything the game played to a WAV
    --env K=V               any other ZAKURO_* switch of the harness (see its source)
    --keep-ppm              keep the raw PPM dumps

No window is opened and no sound is played. Everything it writes is game output: it stays in work\.
"""
import argparse
import glob
import os
import re
import struct
import subprocess
import sys
import zlib

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
# a fixed start clock (milliseconds since 1900) so that two runs of one script are the same run
CLOCK = "3900000000000"

FONT = {  # 3x5 digits for the frame labels
    "0": "111101101101111", "1": "010110010010111", "2": "111001111100111", "3": "111001111001111",
    "4": "101101111001001", "5": "111100111001111", "6": "111100111101111", "7": "111001001001001",
    "8": "111101111101111", "9": "111101111001111",
}


def write_png(path, w, h, rgb):
    raw = b"".join(b"\0" + rgb[y * w * 3:(y + 1) * w * 3] for y in range(h))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def read_ppm(path):
    with open(path, "rb") as f:
        data = f.read()
    parts = data.split(b"\n", 3)
    w, h = map(int, parts[1].split())
    return w, h, parts[3]


def blit(dst, dw, src, sw, sh, x0, y0):
    for y in range(sh):
        at = ((y0 + y) * dw + x0) * 3
        dst[at:at + sw * 3] = src[y * sw * 3:(y + 1) * sw * 3]


def label(dst, dw, text, x0, y0, scale=2):
    for i, ch in enumerate(text):
        bits = FONT.get(ch)
        if not bits:
            continue
        for n, bit in enumerate(bits):
            cx, cy = n % 3, n // 3
            for dy in range(scale):
                for dx in range(scale):
                    at = ((y0 + cy * scale + dy) * dw + x0 + (i * 4 + cx) * scale + dx) * 3
                    dst[at:at + 3] = b"\xff\xff\x00" if bit == "1" else b"\x00\x00\x00"


def expand_input(specs):
    """`a-b:BTN` becomes one entry every 6 frames, which is how long the harness holds an entry."""
    out = []
    for spec in specs:
        for entry in filter(None, (e.strip() for e in spec.split(","))):
            frames, buttons = entry.split(":", 1)
            if "-" in frames:
                first, last = map(int, frames.split("-"))
                out += [f"{f}:{buttons}" for f in range(first, last + 1, 6)]
            else:
                out.append(f"{int(frames)}:{buttons}")
    return ",".join(out)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("name")
    p.add_argument("--frames", type=int, required=True)
    p.add_argument("--game", default="op-jp")
    p.add_argument("--zakuro")
    p.add_argument("--build", help="another build folder in place of build\\<game> (build.py --build)")
    p.add_argument("--recomp")
    p.add_argument("--input", action="append", default=[])
    p.add_argument("--dump", default="")
    p.add_argument("--dump-every", default="")
    p.add_argument("--data")
    p.add_argument("--load")
    p.add_argument("--save")
    p.add_argument("--hw", action="store_true")
    p.add_argument("--interp", action="store_true")
    p.add_argument("--wav")
    p.add_argument("--env", action="append", default=[])
    p.add_argument("--keep-ppm", action="store_true")
    a = p.parse_args()

    game = os.path.abspath(a.build) if a.build else os.path.join(ROOT, "build", a.game)
    base = os.path.join(game, "game", f"{a.game}-base.cxi")
    update = os.path.join(game, "game", f"{a.game}-update.cia")
    zakuro = os.path.abspath(a.zakuro or os.environ.get("OPFG_ZAKURO") or os.path.join(ROOT, "external", "zakuro"))
    boot = os.path.join(zakuro, "target", "release", "examples", "boot.exe")
    if os.path.exists(os.path.join(ROOT, "package.json")):  # a player package has the programs alone
        boot = os.path.join(ROOT, "app", "boot.exe")
    if not os.path.exists(base) or not os.path.exists(boot):
        sys.exit(f"nothing to run yet ({base} or {boot} is missing): run tools/build/build.py first")
    run = os.path.join(ROOT, "work", "opfg-runtime", a.name)
    tmp = os.path.join(run, "tmp")
    os.makedirs(tmp, exist_ok=True)
    for old in glob.glob(os.path.join(run, "f*.png")) + glob.glob(os.path.join(run, "sheet.png")):
        os.remove(old)

    dumps = {int(f) for f in a.dump.split(",") if f.strip()}
    if a.dump_every:
        step, _, first = a.dump_every.partition(":")
        dumps |= set(range(int(first or step), a.frames + 1, int(step)))

    env = dict(os.environ)
    env.update(TMP=tmp, TEMP=tmp, ZAKURO_CLOCK=CLOCK)
    env["ZAKURO_DATA"] = os.path.abspath(a.data) if a.data else os.path.join(ROOT, "work", "opfg-runtime", "data")
    env["ZAKURO_UPDATE"] = update
    if not a.interp:
        recomp = os.path.abspath(a.recomp) if a.recomp else os.path.join(game, "recomp")
        libs = glob.glob(os.path.join(recomp, "*.dll"))
        if not libs:
            sys.exit(f"no recompiled library in {recomp}: run tools\\build\\build.py first")
        env["ZAKURO_RECOMPILED"] = libs[0]
    if a.hw:
        env["ZAKURO_RASTERIZER"] = "hardware"
    if dumps:
        env["ZAKURO_DUMP_AT"] = ",".join(map(str, sorted(dumps)))
    script = expand_input(a.input)
    if script:
        env["ZAKURO_INPUT"] = script
    if a.load:
        env["ZAKURO_LOAD"] = os.path.abspath(a.load)
    if a.save:
        frame, _, file = a.save.partition(":")
        env["ZAKURO_SAVE_AT"] = f"{frame}:{os.path.abspath(file)}"
    if a.wav:
        env["ZAKURO_WAV"] = os.path.abspath(a.wav)
    for kv in a.env:
        k, _, v = kv.partition("=")
        env[k] = v

    with open(os.path.join(run, "out.txt"), "wb") as out:
        code = subprocess.run([boot, base, str(a.frames)], env=env, cwd=run, stdout=out, stderr=subprocess.STDOUT).returncode

    frames = []
    for top in sorted(glob.glob(os.path.join(tmp, "zakuro-top-*.ppm"))):
        m = re.fullmatch(r"zakuro-top-(\d+)\.ppm", os.path.basename(top))
        if not m:
            continue
        n = int(m.group(1))
        tw, th, t = read_ppm(top)
        bottom = os.path.join(tmp, f"zakuro-bottom-{n}.ppm")
        bw, bh, b = read_ppm(bottom) if os.path.exists(bottom) else (0, 0, b"")
        w, h = max(tw, bw), th + bh
        pic = bytearray(w * h * 3)
        blit(pic, w, t, tw, th, 0, 0)
        if bw:
            blit(pic, w, b, bw, bh, (w - bw) // 2, th)
        write_png(os.path.join(run, f"f{n:06d}.png"), w, h, bytes(pic))
        frames.append((n, w, h, pic))
    if not a.keep_ppm:
        for ppm in glob.glob(os.path.join(tmp, "*.ppm")):
            os.remove(ppm)
    if frames:
        frames.sort()
        w, h = frames[0][1], frames[0][2]
        cols = min(len(frames), 5)
        rows = (len(frames) + cols - 1) // cols
        sheet = bytearray(cols * w * rows * h * 3)
        for i, (n, fw, fh, pic) in enumerate(frames):
            if (fw, fh) != (w, h):
                continue
            label(pic, fw, str(n), 2, 2)
            blit(sheet, cols * w, pic, fw, fh, (i % cols) * w, (i // cols) * h)
        write_png(os.path.join(run, "sheet.png"), cols * w, rows * h, bytes(sheet))

    with open(os.path.join(run, "out.txt"), encoding="utf-8", errors="replace") as f:
        text = f.read()
    keep = re.compile(r"outcome|frame times|speed:|interpreted|missing service|WARN|ERROR|fatal|panicked|unmapped|unimplemented", re.I)
    seen = set()
    for line in text.splitlines():
        # one line per kind of message: the addresses of unmapped pages differ, the message does not
        short = re.sub(r"^\[\S+ ", "[", line)
        short = re.sub(r"(unmapped guest address) 0x[0-9A-F]+", r"\1 ...", short)
        if keep.search(line) and short not in seen:
            seen.add(short)
            print(short[:300])
    print(f"exit {code}; {len(frames)} pictures in {run}")
    return code


if __name__ == "__main__":
    sys.exit(main())
