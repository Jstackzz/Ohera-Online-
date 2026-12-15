r"""A folder for a Casual match of One Piece between two PCs at home.

    python -I tools\build\make_two_pcs.py [--out <folder>]         (else dist\two-pcs)

Makes
    Host.cmd                     for this PC: the server, and this PC's game
    OPFG for the other PC\       copy this folder to the other PC (a USB stick, a network share); there, Join.cmd
    host\                        the server's certificate and what this PC's game writes

The game on this PC runs out of the same folder, so both PCs have the same files. Each side prepares its own online
save and start states on its first start, as a player's PC does: that two PCs make the same ones is part of the
test. Host.cmd asks whether to stay on this PC alone (127.0.0.1, with Join.cmd started here too) or to take
connections from the home network. Nothing here opens a port or touches the firewall: Windows asks when the network
is chosen. When the game is closed both windows say whether the two PCs had the same fight, with the first frame that
differs if not (tools\build\two_pcs\play.ps1).

What the other PC does not have and this one does: Microsoft's C++ runtime (four DLLs, copied beside the programs from
Visual Studio's folder for that), Python, the compiler and the project. It needs 64-bit Windows 10 (1903 or later) or
11, not an N edition without the Media Feature Pack, and a graphics driver with Vulkan.

The folder holds the game, carved from the owner's own dumps: for the owner's PCs alone, never for anyone else. It is
under dist\, which git ignores. Delete it after the test.
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import try_online  # noqa: E402  the online client, built when it is older than its sources

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "two_pcs")
OTHER = "OPFG for the other PC"
# what Windows itself does not bring (the imports of zakuro.exe, OPFGOnline.exe and Qt; the rest is Windows')
RUNTIME = ("vcruntime140.dll", "vcruntime140_1.dll", "msvcp140.dll", "msvcp140_1.dll")
REDIST = r"C:\Program Files*\Microsoft Visual Studio\*\*\VC\Redist\MSVC\*\x64\Microsoft.VC*.CRT"

PLAY = r"""@echo off
rem what the online client starts (made by tools\build\make_two_pcs.py)
"%~dp0app\zakuro.exe" "%~dp0game\op-jp-base.cxi" --recompiled "%~dp0recomp" --data "%OPFG_KIT_DATA%" %OPFG_PLAY_ARGS% %*
exit /b %ERRORLEVEL%
"""
START = r"""@echo off
title One Piece - {title}
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0{script}" -Side {side} %*
set "CODE=%ERRORLEVEL%"
echo.
if not defined OPFG_KIT_TEST pause
exit /b %CODE%
"""
README = """One Piece, a Casual match between two PCs at home
=================================================

1. Copy the folder "{other}" to the other PC, anywhere.
2. On this PC: Host.cmd, then 2. It shows an address like 192.168.1.20. Windows may ask about the firewall the first
   time: allow it for private networks (the server is Python, the game is OPFGOnline and zakuro).
3. On the other PC: Join.cmd, and type that address.
4. On both PCs, in the game: Down to Grand Online, A; CASUAL, A; pick a fighter and a stage for training.
   The search starts in training: when a match is found, A; then START, Yes, and a stage.
5. Close the game on both PCs. Each window then says SAME FIGHT (with a check code that must be the same on both PCs)
   or NOT THE SAME FIGHT with the first frame that differs.

To try it on one PC first: Host.cmd, then 1; and Join.cmd with the address 127.0.0.1.

The other PC needs 64-bit Windows 10 (1903 or later) or 11 and a graphics driver with Vulkan. Nothing is installed:
everything the game writes stays in the folder "data". Keys: X is A, Z is B, S is X, A is Y, Enter is START, arrows
move; a controller works too. The folder holds your own copy of the game: it is for your PCs alone.
"""


def runtime_dlls():
    for folder in sorted(glob.glob(REDIST), reverse=True):
        found = [os.path.join(folder, name) for name in RUNTIME]
        if all(os.path.exists(path) for path in found):
            return found
    sys.exit("Microsoft's C++ runtime files are not on this PC (Visual Studio's VC\\Redist)")


def write(path, text):
    with open(path, "w", encoding="ascii", newline="\r\n") as f:
        f.write(text)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", default=os.path.join(ROOT, "dist", "two-pcs"), help="the folder to make; it must not be there")
    a = p.parse_args()
    out = os.path.abspath(a.out)
    if os.path.exists(out):
        sys.exit(f"{out} is there already: delete it first")
    build, play = os.path.join(ROOT, "build", "op-jp"), try_online.PLAY
    exe = os.path.join(ROOT, "external", "zakuro", "target", "release", "zakuro.exe")
    # the game, and beside it its update, which Zakuro finds by itself: without it the library is another program's
    cxi, update = os.path.join(build, "game", "op-jp-base.cxi"), os.path.join(build, "game", "op-jp-update.cia")
    library = [path for path in glob.glob(os.path.join(build, "recomp", "*")) if path.endswith((".dll", ".buildid", ".hints"))]
    for need in [exe, cxi, update, os.path.join(play, "settings.toml")] + library:
        if not os.path.exists(need):
            sys.exit(f"{need} is missing: the play build is not made (build.py, make_play.py)")
    client = try_online.client()
    if not client:
        return 1
    other, host = os.path.join(out, OTHER), os.path.join(out, "host")
    for folder in ("app", "game", "recomp", "start"):
        os.makedirs(os.path.join(other, folder))
    shutil.copytree(client, os.path.join(other, "client"))
    shutil.copy2(exe, os.path.join(other, "app"))
    for path in runtime_dlls():
        shutil.copy2(path, os.path.join(other, "app"))
        shutil.copy2(path, os.path.join(other, "client"))
    for path in (cxi, update):
        shutil.copy2(path, os.path.join(other, "game"))
    for path in library:
        shutil.copy2(path, os.path.join(other, "recomp"))
    # the settings and the mods of the play build as they are; its save and its records stay here
    shutil.copy2(os.path.join(play, "settings.toml"), os.path.join(other, "start"))
    if os.path.isdir(os.path.join(play, "mods")):
        shutil.copytree(os.path.join(play, "mods"), os.path.join(other, "start", "mods"))
    shutil.copy2(os.path.join(HERE, "play.ps1"), other)
    write(os.path.join(other, "Play.cmd"), PLAY)
    write(os.path.join(other, "Join.cmd"), START.format(title="Join", script="play.ps1", side="join"))
    write(os.path.join(out, "Host.cmd"), START.format(title="Host", script=OTHER + "\\play.ps1", side="host"))
    for folder in (out, other):
        write(os.path.join(folder, "READ ME.txt"), README.format(other=OTHER))
    # the server's certificate is this folder's own; the other PC gets its fingerprint alone, not the key
    server = os.path.join(host, "server")
    os.makedirs(server)
    subprocess.run([sys.executable, "-m", "server.makecert", "--out-dir", server], cwd=ROOT, check=True, capture_output=True)
    fingerprint = subprocess.run([sys.executable, "-c", "import sys; from server.makecert import fingerprint_of_pem as f; "
                                  "print(f(sys.argv[1]))", os.path.join(server, "server-cert.pem")], cwd=ROOT, check=True,
                                 capture_output=True, text=True).stdout.strip()
    write(os.path.join(other, "fingerprint.txt"), fingerprint + "\n")
    with open(os.path.join(host, "host.json"), "w", encoding="ascii") as f:
        json.dump({"python": sys.executable, "repo": ROOT}, f)
    size = sum(os.path.getsize(os.path.join(base, name)) for base, _, names in os.walk(other) for name in names)
    print(f"made {out}\n  copy \"{OTHER}\" to the other PC: {size / 1e6:.0f} MB\n  here: Host.cmd")
    return 0


if __name__ == "__main__":
    sys.exit(main())
