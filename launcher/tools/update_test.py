r"""The launcher's automatic update tried for real, on this PC: an unzipped release is offered a newer one by a server of
its own on 127.0.0.1, downloads it from a second local port, checks its SHA-256, installs it and starts as the new version.

    python launcher\tools\update_test.py --old-zip <release.zip> --new-zip <release.zip> --work <empty folder>
        [--case ok|bad-sha|current|reroot] [--keep]

Cases (the launcher's own flags --auto-update and --config; nothing of the owner's settings is read):
  ok        the new zip as it is, named in the update file
  reroot    the same files with the folder inside named "Ohera-Online", which Updater.cpp unpacks and checks for
  bad-sha   the update file names a wrong SHA-256: refused, the old folder whole
  current   the update file names the version already installed: no offer, nothing happens
What a player has (dist\marker.txt, opfg-launcher.ini, a made package.json for a build) is compared before and after.
Every process this starts is stopped at the end; the folder is deleted unless --keep. No account is made.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
PORT, HTTP = 7931, 7933


def sha(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def tree(folder, only):
    out = {}
    for name in only:
        p = os.path.join(folder, name)
        if os.path.isfile(p):
            out[name] = sha(p)
    return out


def stop_under(folder):
    ps = ("Get-CimInstance Win32_Process | Where-Object { $_.ExecutablePath -and $_.ExecutablePath.StartsWith('%s') } | "
          "ForEach-Object { Stop-Process -Id $_.ProcessId -Force }" % folder.replace("'", "''"))
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--old-zip", required=True)
    ap.add_argument("--new-zip", help="the release to serve from this PC (not with --update-json)")
    ap.add_argument("--update-json", help="an update file as the server will have it, naming a real https link: nothing is served here")
    ap.add_argument("--work", required=True)
    ap.add_argument("--case", default="ok", choices=["ok", "reroot", "bad-sha", "current"])
    ap.add_argument("--live", action="store_true", help="no server of ours: the package's own defaults.ini (the live server) is used; nothing is served here")
    ap.add_argument("--keep", action="store_true")
    a = ap.parse_args()
    work = os.path.abspath(a.work)
    if os.path.exists(work):
        sys.exit(f"{work} is there already")
    os.makedirs(work)
    procs = []
    try:
        old = os.path.join(work, "pkg")
        os.makedirs(old)
        with zipfile.ZipFile(a.old_zip) as z:
            root = z.namelist()[0].split("/")[0]
            z.extractall(old)
        pkg = os.path.join(old, root)
        with open(os.path.join(pkg, "VERSION.txt"), encoding="utf-8") as f:
            old_version = re.match(r"Ohera-Online (\S+),", f.read()).group(1)
        # what a player has, in the package folder
        os.makedirs(os.path.join(pkg, "dist"), exist_ok=True)
        for name, text in (("dist/marker.txt", "a player's game\n"), ("opfg-launcher.ini", "[online]\nregion=eu\n"),
                           ("build/package.json", '{"made": "by a build"}\n')):
            os.makedirs(os.path.dirname(os.path.join(pkg, name)), exist_ok=True)
            with open(os.path.join(pkg, name), "w", encoding="utf-8", newline="") as f:
                f.write(text)
        mine = ["dist/marker.txt", "opfg-launcher.ini", "build/package.json", "defaults.ini", "package.json"]
        before = tree(pkg, mine)
        # the release to offer
        serve = os.path.join(work, "serve")
        os.makedirs(serve)
        real = None
        if a.update_json:
            with open(a.update_json, encoding="utf-8") as f:
                real = json.load(f)
        zip_name = "release.zip"
        if real:
            pass
        elif a.case == "reroot":
            with zipfile.ZipFile(a.new_zip) as src, zipfile.ZipFile(os.path.join(serve, zip_name), "w", zipfile.ZIP_STORED) as dst:
                for info in src.infolist():
                    dst.writestr("Ohera-Online/" + info.filename.split("/", 1)[1], src.read(info))
        else:
            shutil.copy(a.new_zip, os.path.join(serve, zip_name))
        if real:
            new_version = real["version"]
        else:
          with zipfile.ZipFile(a.new_zip) as z:
            new_version = re.match(r"Ohera-Online (\S+),", z.read(z.namelist()[0].split("/")[0] + "/VERSION.txt").decode()).group(1)
        offered = old_version if a.case == "current" else new_version
        digest = "0" * 63 + "1" if a.case == "bad-sha" else (real["sha256"] if real else sha(os.path.join(serve, zip_name)))
        update = real or {"version": offered, "url": f"http://127.0.0.1:{HTTP}/{zip_name}", "sha256": digest,
                  "size": os.path.getsize(os.path.join(serve, zip_name)), "notes": "a test release"}
        srv = os.path.join(work, "server")
        os.makedirs(srv)
        live = a.live
        with open(os.path.join(srv, "update.json"), "w", encoding="utf-8") as f:
            json.dump(update, f)
        if not live: subprocess.run([sys.executable, "-m", "server.makecert", "--out-dir", srv], cwd=REPO, check=True, capture_output=True)
        fp = "" if live else subprocess.run([sys.executable, "-c", "import sys; from server.makecert import fingerprint_of_pem as f; print(f(sys.argv[1]))",
                             os.path.join(srv, "server-cert.pem")], cwd=REPO, check=True, capture_output=True, text=True).stdout.strip()
        if not live: procs.append(subprocess.Popen([sys.executable, "-m", "server", "--host", "127.0.0.1", "--port", str(PORT), "--udp-port", str(PORT + 1),
                                       "--db", os.path.join(srv, "t.sqlite"), "--update-file", os.path.join(srv, "update.json"),
                                       "--log-file", os.path.join(srv, "server.log")], cwd=REPO,
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        if not live: procs.append(subprocess.Popen([sys.executable, "-m", "http.server", str(HTTP), "--bind", "127.0.0.1", "-d", serve],
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        time.sleep(2)
        cfgdir = os.path.join(work, "profile")
        os.makedirs(cfgdir)
        cfg = os.path.join(cfgdir, "opfg-launcher.ini")
        with open(cfg, "w", encoding="utf-8") as f:
            f.write(("" if live else f"[server]\naddress=127.0.0.1:{PORT}\nfingerprint={fp}\nauto_connect=true\n") + "[online]\nregion=eu\ngame_port=7941\n")
        env = dict(os.environ, QT_QPA_PLATFORM="offscreen", OPFG_CLIENT_FILE=os.path.join(cfgdir, "client.txt"),
                   QT_QPA_FONTDIR=os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts"))
        exe = os.path.join(pkg, "Ohera Online.exe")
        subprocess.Popen([exe, "--config", cfg, "--auto-update"], env=env, cwd=pkg)
        log = os.path.join(cfgdir, "opfg-launcher.log")
        want = {"ok": "now " + new_version, "reroot": "now " + new_version, "bad-sha": "SHA-256", "current": "connected"}[a.case]
        t0, text = time.time(), ""
        while time.time() - t0 < 240:
            time.sleep(2)
            try:
                with open(log, encoding="utf-8", errors="replace") as f:
                    text = f.read()
            except OSError:
                continue
            if re.search(r"update: now |unpacking .* failed|Could not unpack|update: got \d+ bytes|installing failed", text):
                time.sleep(3)
                break
            if a.case == "current" and "Connected" in text and time.time() - t0 > 12:
                break
        time.sleep(4)
        with open(log, encoding="utf-8", errors="replace") as f:
            text = f.read()
        lines = [l for l in text.splitlines() if "update" in l.lower()]
        print(f"  old {old_version}, offered {offered} ({a.case}); the launcher's own log says:")
        for l in lines[-12:]:
            print("   ", l[:170])
        after = tree(pkg, mine)
        kept = all(after.get(k) == v for k, v in before.items() if k not in ("package.json", "defaults.ini"))
        with open(os.path.join(pkg, "VERSION.txt"), encoding="utf-8") as f:
            now = re.match(r"Ohera-Online (\S+),", f.read()).group(1)
        stray = [n for n in os.listdir(pkg) if n.endswith((".old", ".new", ".part"))]
        print(f"  the folder now says {now}; the player's files kept: {kept}; stray files: {stray or 'none'}")
        ok = {"ok": now == new_version, "reroot": now == new_version, "bad-sha": now == old_version,
              "current": now == old_version and not any("offered" in l for l in lines)}[a.case] and kept
        print(f"[{'PASS' if ok else 'FAIL'}] update {a.case}")
        return 0 if ok else 1
    finally:
        stop_under(work)
        for p in procs:
            p.terminate()
        time.sleep(1)
        if not a.keep:
            shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
