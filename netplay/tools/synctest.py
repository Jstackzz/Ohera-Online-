r"""The sync test over a recorded match: before every frame go back N frames, run them again without drawing or
sound, and check that the console ends in the same state byte for byte. Then compare the run's per-frame memory
hashes with the straight run's, which checks the test itself (a page the write tracking missed would show here).

    python -I netplay\tools\synctest.py <match> [--back N] [--boot] [--frames N] [--quiet ADDR:VALUE] [--keep]

Needs the files `match.py <match>` leaves in `work\opfg-rollback\`: `<match>.inputs`, `<match>.state`,
`<match>.data0`, `<match>a.hash`. Without `--boot` the run starts from the state at fight start; with it, from
boot (menus and loading too, which also goes back across changes of the memory map).

Exit code 0 only if the sync test passed and every hash matches.
"""
import argparse
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import match as M  # noqa: E402


def main():
    p = argparse.ArgumentParser()
    p.add_argument("match")
    p.add_argument("--back", type=int, default=8)
    p.add_argument("--boot", action="store_true")
    p.add_argument("--frames", type=int)
    p.add_argument("--quiet")
    p.add_argument("--keep", action="store_true")
    a = p.parse_args()
    m = M.MATCHES[a.match]
    frames = a.frames or m["frames"]
    f = lambda name: os.path.join(M.WORK, name)
    run = f"{a.match}sync{a.back}{'boot' if a.boot else ''}"
    hashes = f(run + ".hash")
    args = ["--env", f"ZAKURO_REPLAY={f(a.match + '.inputs')}", "--env", f"OPFG_SYNCTEST={a.back}",
            "--env", f"ZAKURO_HASH={hashes}", "--env", "ZAKURO_HASH_FROM=3000"]
    for kv in m.get("env", []):
        args += ["--env", kv]
    if a.quiet:
        args += ["--env", f"OPFG_QUIET={a.quiet}"]
    shutil.rmtree(f(run), ignore_errors=True)
    if a.boot:
        args += ["--fresh"]
    else:
        shutil.copytree(f(a.match + ".data0"), os.path.join(f(run), "data"))
        args += ["--load", f(a.match + ".state")]
    out = subprocess.run([sys.executable, "-I", os.path.join(HERE, "rb.py"), run, "--hw", "--frames", str(frames), *args],
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True).stdout
    lines = out.splitlines()
    wrong = [l for l in lines if "SYNC frame" in l]
    for l in wrong[:12]:
        print(l[:260])
    if len(wrong) > 12:
        print(f"... and {len(wrong) - 12} more lines like these")
    for l in lines:
        if l.startswith(("ROLLBACK", "SYNC", "outcome", "frame times")) and "SYNC frame" not in l:
            print(l)
    passed = any(l.strip() == "SYNC PASSED" for l in lines)

    straight = {l.split()[0]: l.split()[1] for l in open(f(a.match + "a.hash"))}
    mine = {l.split()[0]: l.split()[1] for l in open(hashes)}
    common = [k for k in mine if k in straight and k != "frame"]
    differ = [k for k in common if mine[k] != straight[k]]
    print(f"{run}: all-memory hash against the straight run: {len(common)} frames compared, {len(differ)} differ"
          + (f", first at frame {differ[0]}" if differ else ""))
    if not a.keep:
        shutil.rmtree(f(run), ignore_errors=True)
        os.remove(hashes)
    ok = passed and common and not differ
    print(f"{run}: {'PASSED' if ok else 'FAILED'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
