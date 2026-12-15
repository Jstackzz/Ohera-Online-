r"""Our fight HUD drawn over a picture of a fight by the app's own code, without a window.

    python -I tools\build\hud_picture.py <run folder> <frame> <out.png> [--local 0|1|none]

The run folder is one of tools\build\drive.py made with pictures of that frame and with the memory the HUD reads
saved beside them. Add this to the drive.py command (the picture is sharper with ZAKURO_RESOLUTION=3):

    --dump <frame> --env ZAKURO_RESOLUTION=3 --env ZAKURO_DUMP_MEM_AT=1
    --env "ZAKURO_DUMP_MEM=0x0052419C,4;0x00684E34,4;0x0052419C>0x56D00,0x1200;0x0052419C>0x56D8C>0,0x98C60;0x006825F4,0x2E8"

(the pointer to the object manager, the fight's flag, the end of the object manager, the ten characters:
docs\engine\SCREEN.md; and who is in the two teams, for the faces: without that piece the boxes stay plain).
The faces are read from build\op-jp\game\op-jp-base.cxi, the player's own game, as the app reads them.
--local is the side that gets the triggers' marks (0 when not given). The drawing is `hud.rs` of our Zakuro through its example `hud_picture`, so the picture
is what the app draws, in the same place. Everything written is game output: keep it under work\.
"""
import os
import struct
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OBJMGR, FIGHT_ON, OM_TAIL, OM_CHARS, SETUP_TEAMS = 0x0052419C, 0x00684E34, 0x56D00, 0x56D8C, 0x006825F4


def main():
    local = "0"
    if len(sys.argv) == 6 and sys.argv[4] == "--local":
        local = sys.argv.pop()
        sys.argv.pop()
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    run, frame, out = os.path.abspath(sys.argv[1]), int(sys.argv[2]), os.path.abspath(sys.argv[3])
    zakuro = os.path.abspath(os.environ.get("OPFG_ZAKURO") or os.path.join(ROOT, "external", "zakuro"))

    def piece(name, needed=True):
        path = os.path.join(run, "tmp", f"zakuro-dump-{name}-{frame}.bin")
        if not os.path.exists(path) and not needed:
            return None
        if not os.path.exists(path):
            sys.exit(f"{path} is missing: see the header of this script for the drive.py switches")
        return path

    pointer, flag = piece("0x0052419C"), piece("0x00684E34")
    tail, chars = piece("0x0052419C-0x00056D00"), piece("0x0052419C-0x00056D8C-0x00000000")
    with open(pointer, "rb") as f:
        om = struct.unpack("<I", f.read(4))[0]
    with open(tail, "rb") as f:
        f.seek(OM_CHARS - OM_TAIL)
        chars_at = struct.unpack("<I", f.read(4))[0]
    if not om or not chars_at:
        sys.exit(f"no fight in memory at frame {frame}")
    build = subprocess.run(["cargo", "build", "--release", "--locked", "-q", "-p", "zakuro", "--example", "hud_picture"], cwd=zakuro)
    if build.returncode:
        sys.exit("the example did not build")
    exe = os.path.join(zakuro, "target", "release", "examples", "hud_picture.exe")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    more = [f"local={local}"]
    teams, game = piece("0x006825F4", needed=False), os.path.join(ROOT, "build", "op-jp", "game", "op-jp-base.cxi")
    if teams and os.path.exists(game):
        more += [f"{SETUP_TEAMS:X}={teams}", f"game={game}"]
    done = subprocess.run([exe, os.path.join(run, f"f{frame:06d}.png"), out, f"{OBJMGR:X}={pointer}", f"{FIGHT_ON:X}={flag}",
                           f"{om + OM_TAIL:X}={tail}", f"{chars_at:X}={chars}"] + more)
    sys.exit(done.returncode)


if __name__ == "__main__":
    main()
