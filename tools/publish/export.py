r"""A clean export of the sources for publishing: the committed files in an empty folder, no history, checked.

    python -I tools\publish\export.py --out <empty folder> [--against <folder of the games' files> ...] [--external <folder>]
    python -I tools\publish\export.py --selftest        shows each kind of failure once, on purpose

What it does:
  1. `git archive HEAD` of this checkout into <folder>: only what is committed, never what lies about. No .git.
  2. Leaves out our own notes (OUT below) and every `docs\` document not on the KEEP list: a tracked document on neither list
     stops the script, so a new one is decided on, not forgotten.
  3. Makes private paths general in what stays (a path of this PC becomes <your folder>, in documents and in code defaults;
     our copy is not changed).
  4. Makes licenses\ and NOTICE.txt (licenses.py).
  5. CHECKS the result and deletes the folder when anything fails (`check`): an email address, this PC's user name or a path
     with it, a key, a certificate, a database, anything of the games (a file with a game's or 3DS head, a game's extension, a
     picture or sound that is not on the list of ours, Japanese text, recompiled C, a recompiled library, a file the same as
     one of --against's) and any file over 50 MB.
Nothing is pushed or posted. The folder is files only: the one who posts makes a fresh history with GitHub's no-reply address.
"""
import argparse
import getpass
import hashlib
import io
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import licenses  # noqa: E402

# our own working notes and rules: no stranger needs them
OUT = ("AGENTS.md", "docs/STATUS.md", "docs/PLAN.md", "docs/RUNTIME.md", "docs/ONLINE-IN-GAME.md", "docs/state/")
# made from a player's dump by tools/sig/make.py; the byte patterns are the game's code, so they are not published
OUT += ("tools/sig/sigs.json",)
# the documents a stranger can use: how to build, what it is built against, the launcher's contract and the game's online menu,
# the rollback design, and the engine map and formats the work found out
KEEP = ("README.md", "docs/BUILD.md", "docs/TARGETS.md", "docs/LAUNCHER.md", "docs/ROLLBACK.md",
        "docs/engine/", "docs/formats/")
# our own pictures and sounds, the only ones allowed
OURS = ("launcher/data/logo/", "launcher/data/sounds/match-found.wav")
BIG = 50 * 1000 * 1000

GAME_EXT = (".3ds", ".cci", ".cia", ".cxi", ".cfa", ".app", ".pac", ".hip", ".awb", ".acb", ".bch", ".moflex", ".cgfx", ".bcwav",
            ".bcfnt", ".bclim", ".bcres", ".sarc", ".cwav", ".csar", ".bflim", ".bfwav", ".bcsar", ".lz", ".zcmp")
PICTURES = (".png", ".jpg", ".jpeg", ".gif", ".bmp", ".ico", ".tga", ".dds", ".webp", ".svg")
SOUNDS = (".wav", ".ogg", ".mp3", ".flac", ".m4a", ".opus", ".mid")
HEADS = {  # as make_package.py: what the games' own files begin with
    (0, b"NCSD"): "a 3DS cart image", (0x100, b"NCSD"): "a 3DS cart image", (0x100, b"NCCH"): "a 3DS program image",
    (0, b"IVFC"): "a 3DS file system", (0, b"FPAC"): "a game archive", (0, b"HIP\x00"): "a game picture",
    (0, b"CWAV"): "a game sound", (0, b"CSAR"): "a game sound", (0, b"SARC"): "a game archive", (0, b"ZCMP"): "a game file",
    (0, b"CLYT"): "a game layout", (0, b"CFNT"): "a game font", (0, b"\x20\x20\x00\x00\x00\x00"): "a 3DS package (.cia)",
}
EMAIL = re.compile(rb"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
OK_EMAIL = re.compile(rb"(?:noreply@anthropic\.com|[\w.+-]*@users\.noreply\.github\.com)$", re.I)
KEYS = [(re.compile(rb"-----BEGIN (?:RSA |EC |DSA |OPENSSH |ENCRYPTED |PGP )?PRIVATE KEY"), "a private key"),
        (re.compile(rb"\bAKIA[0-9A-Z]{16}\b"), "an AWS access key"),
        (re.compile(rb"\bgh[pousr]_[A-Za-z0-9]{30,}\b"), "a GitHub token"),
        (re.compile(rb"\bsk-[A-Za-z0-9_-]{24,}"), "an API key"),
        (re.compile(rb"(?i)\b(?:api[_-]?key|secret|passw(?:or)?d|token)\b\s*[:=]\s*[\"'][A-Za-z0-9+/_=-]{20,}[\"']"), "a secret in an assignment")]
CERT = re.compile(rb"-----BEGIN (?:TRUSTED |X509 )?CERTIFICATE-----\s*[A-Za-z0-9+/=]{40,}")  # a body, not the words
KEY_EXT = (".pem", ".key", ".p12", ".pfx", ".jks", ".keystore", ".ppk", ".gpg")
CERT_EXT = (".crt", ".cer", ".der", ".csr")
DB_EXT = (".db", ".sqlite", ".sqlite3", ".mdb", ".db3", ".sdb")
JAPANESE = re.compile("[\u3040-\u30ff\u4e00-\u9fff\uff66-\uff9f]")
RECOMP_C = re.compile(rb"^uint32_t f_[0-9A-Fa-f]{8}\(Context \*ctx\)", re.M)
def private_paths(user):
    """(pattern, what it becomes) for this PC's private paths, most specific first; the name is this PC's, never written here"""
    u = r"[A-Za-z]:[\\/]+Users[\\/]+" + re.escape(user)
    return [(re.compile(u + r"[\\/]+Desktop[\\/]+OPFG\b"), "<your dumps folder>"),
            (re.compile(u + r"[\\/]+source[\\/]+repos[\\/]+opfg-rollback\b[\\/]*"), "<your checkout>/"),
            (re.compile(u + r"[\\/]+source[\\/]+repos[\\/]+opfg-wt[\\/]+[\w.-]+[\\/]*"), "<your checkout>/"),
            (re.compile(u + r"[\\/]+source[\\/]+repos[\\/]+[\w.-]+[\\/]*"), "<your folder>/"),
            (re.compile(u + r"\b[\\/]*"), "<your folder>/")]


TEXT = (".md", ".py", ".txt", ".c", ".h", ".cpp", ".rs", ".toml", ".json", ".ps1", ".sh", ".java", ".cmd", ".tsv", ".ini",
        ".cmake", ".rc", ".patch", ".lock", ".yml", ".yaml", ".cfg")


def under(name, places):
    return any(name == p or (p.endswith("/") and name.startswith(p)) for p in places)


def me():
    """what identifies this PC's owner, from the PC and from git: never written in the sources"""
    names = {getpass.getuser(), os.environ.get("USERNAME", "")} - {""}
    mails = set()
    for args in (["git", "log", "--all", "--format=%ae%n%ce"], ["git", "config", "user.email"]):
        out = subprocess.run(args, cwd=ROOT, capture_output=True, text=True).stdout
        mails |= {m.strip().lower() for m in out.split() if "@" in m and not OK_EMAIL.search(m.strip().encode())}
    return names, mails


def digest(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def theirs(folders):
    sizes = {}
    for folder in folders:
        for base, _d, names in os.walk(folder):
            for n in names:
                p = os.path.join(base, n)
                if os.path.basename(base) in ("hand", "overrides-in"):
                    continue  # our own hand-written C, copied there for the compiler
                if os.path.getsize(p) >= 64:
                    sizes.setdefault(os.path.getsize(p), []).append(p)
    return sizes


def check(folder, names, mails, against=(), notice_files=()):
    """[(kind, file, detail)] of everything in the folder that must not be published"""
    found, games, hashes = [], theirs(against), {}
    username = [re.compile(r"(?<![A-Za-z0-9])" + re.escape(n) + r"(?![a-z0-9])") for n in names]  # the name as written, not as a common word in lower case
    for base, _d, files in os.walk(folder):
        for name in files:
            path = os.path.join(base, name)
            rel = os.path.relpath(path, folder).replace("\\", "/")
            low, size = name.lower(), os.path.getsize(path)
            add = lambda kind, detail="": found.append((kind, rel, detail))
            if size > BIG:
                add("big file", f"{size / 1e6:.0f} MB")
            if low.endswith(KEY_EXT):
                add("key", "a key file by its name")
            if low.endswith(CERT_EXT):
                add("certificate", "a certificate file by its name")
            if low.endswith(DB_EXT):
                add("database", "a database file by its name")
            if low.endswith(GAME_EXT):
                add("game file", "a game's file type")
            if low.endswith(PICTURES) and not under(rel, OURS):
                add("game picture", "a picture that is not one of ours")
            if low.endswith(SOUNDS) and not under(rel, OURS):
                add("game sound", "a sound that is not one of ours")
            for other in games.get(size, ()):
                hashes.setdefault(other, digest(other))
                if hashes[other] == digest(path):
                    add("game file", f"the same as {other}")
                    break
            with open(path, "rb") as f:
                head = f.read(0x200)
                if head.startswith(b"SQLite format 3\x00"):
                    add("database", "SQLite's header")
                for (at, magic), what in HEADS.items():
                    if head[at:at + len(magic)] == magic:
                        add("game file", what)
                if size > BIG:
                    continue
                f.seek(0)
                data = f.read()
            if head[:2] == b"MZ":
                pe = int.from_bytes(data[0x3C:0x40], "little") if len(data) > 0x40 else 0
                if b"\0opfg_build_id\0" in data and pe and int.from_bytes(data[pe + 0x16:pe + 0x18], "little") & 0x2000:
                    add("game library", "a recompiled game's library")
            if RECOMP_C.search(data):
                add("game code", "recompiled C of a game")
            if low.endswith(CERT_EXT + (".pem",)) or CERT.search(data):
                add("certificate", "a certificate")
            for rx, what in KEYS:
                if rx.search(data):
                    add("key", what)
            private = rel.startswith("licenses/") or rel in notice_files  # third parties' own texts and their addresses
            for m in EMAIL.finditer(data):
                if OK_EMAIL.match(m.group(0)):
                    continue
                if m.group(0).decode().lower() in mails:
                    add("email", "an address of this PC's owner: " + m.group(0).decode()[:3] + "...")
                elif not private:
                    add("email", m.group(0).decode())
            text = data.decode("utf-8", "replace")
            for rx in username:  # (a third party's own text may use the word)
                if not rel.startswith("licenses/") and rx.search(text):
                    add("user name", "this PC's user name")
            if re.search(r"(?i)[\\/]Users[\\/][A-Za-z0-9._ -]+[\\/]", text) and not rel.startswith("licenses/"):
                m = re.search(r"(?i)[A-Za-z]:?[\\/]+Users[\\/]+[A-Za-z0-9._ -]+[\\/]", text)
                if m and not re.match(r"(?i).*[\\/]Users[\\/]<", m.group(0)):
                    add("private path", m.group(0)[:60])
            if low.endswith(TEXT) and not rel.startswith("licenses/") and len(JAPANESE.findall(text)) > 30:
                add("game text", "Japanese text")
    return sorted(set(found))


def make_general(folder, names):
    """private paths become general, this PC's user name in a document too; returns the files changed"""
    changed, rules = [], [rule for n in sorted(names) for rule in private_paths(n)]
    for base, _d, files in os.walk(folder):
        for name in files:
            path = os.path.join(base, name)
            if not name.lower().endswith(TEXT):
                continue
            with open(path, "rb") as f:
                raw = f.read()
            text = raw.decode("utf-8", "replace") if raw else ""
            new = text
            for rx, to in rules:
                new = rx.sub(to, new)
            if name.endswith(".md"):
                for n in names:
                    new = re.sub(r"(?<![A-Za-z])" + re.escape(n) + r"\b", "Maintainer", new)
            if new != text and b"\x00" not in raw:
                with open(path, "wb") as f:
                    f.write(new.encode("utf-8"))
                changed.append(os.path.relpath(path, folder))
    return changed


def export(out, against, external):
    out = os.path.abspath(out)
    if os.path.exists(out):
        sys.exit(f"{out} is there already")
    if subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True).stdout.strip():
        print("note: the checkout has changes that are not committed; only what is committed is exported")
    tracked = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout.decode().split("\0")
    for name in tracked:
        if name.startswith("docs/") and name.endswith(".md") and not under(name, OUT + KEEP):
            sys.exit(f"{name} is a document nobody decided on: put it on KEEP or OUT in tools/publish/export.py")
    tar = subprocess.run(["git", "archive", "--format=tar", "HEAD"], cwd=ROOT, capture_output=True, check=True).stdout
    os.makedirs(out)
    try:
        with tarfile.open(fileobj=io.BytesIO(tar)) as t:
            t.extractall(out, filter="data")
        for name in tracked:
            if name and under(name, OUT):
                p = os.path.join(out, *name.split("/"))
                if os.path.isfile(p):
                    os.remove(p)
        for base, dirs, files in os.walk(out, topdown=False):
            if not os.listdir(base) and base != out:
                os.rmdir(base)
        names, mails = me()
        changed = make_general(out, names)
        licenses.make(os.path.join(out, "licenses"), os.path.join(out, "NOTICE.txt"), external, *licenses.tools_dirs())
        found = check(out, names, mails, against, notice_files=("NOTICE.txt",))
    except BaseException:
        shutil.rmtree(out, ignore_errors=True)
        raise
    if found:
        for kind, rel, detail in found[:60]:
            print(f"  FAIL {kind}: {rel}: {detail}")
        shutil.rmtree(out)
        sys.exit(f"{len(found)} failures: the export is deleted")
    count = sum(len(f) for _, _, f in os.walk(out))
    print(f"{out}: {count} files, {len(changed)} of them with a private path made general; the checks found nothing")


def selftest():
    """each kind of failure once, on purpose, in a folder of its own"""
    who, dom = "Zed Q Example", "example.invalid"
    names, mails = {who}, {"zed@" + dom}
    cases = {
        "email": ("a/notes.md", b"mail someone@" + b"example.org about it\n"),
        "email (the owner's)": ("a/notes.md", ("zed@" + dom + "\n").encode()),
        "user name": ("a/notes.md", ("the folder of " + who + "\n").encode()),
        "private path": ("a/run.py", b'ROOT = r"C:\\Users\\Somebody\\Desktop\\game"\n'),
        "key": ("a/k.txt", b"-----BEGIN " + b"PRIVATE KEY-----\nabc\n"),
        "key (by name)": ("a/id.pem", b"x"),
        "certificate": ("a/c.txt", b"-----BEGIN " + b"CERTIFICATE-----\n" + b"MIIBkTCB+wIJAKHBfpegPjMCMA0GCSqGSIb3DQEBCwUAMBExDzANBgNVBAMMBnVu\n"),
        "database": ("a/x.dat", b"SQLite format 3\x00" + b"\0" * 100),
        "game file (3DS head)": ("a/x.dat", b"\0" * 0x100 + b"NCCH" + b"\0" * 100),
        "game file (its type)": ("a/x.cia", b"x"),
        "game picture": ("a/face.png", b"\x89PNG\r\n"),
        "game sound": ("a/voice.wav", b"RIFF"),
        "game text": ("a/lines.txt", "ワンピース大海賊闘技場" * 6 + "\n"),
        "game code": ("a/f.c", b"uint32_t f_00100000(Context *ctx) {\n}\n"),
        "game library": ("a/lib.dll", b"MZ" + b"\0" * 0x3A + (0x40).to_bytes(4, "little") + b"PE\0\0" + b"\0" * 0x12
                         + (0x2000).to_bytes(2, "little") + b"\0opfg_build_id\0"),
        "big file": ("a/blob.bin", None),
    }
    shown = 0
    for kind, (name, data) in cases.items():
        folder = tempfile.mkdtemp(prefix="publish-selftest-")
        try:
            path = os.path.join(folder, *name.split("/"))
            os.makedirs(os.path.dirname(path))
            with open(path, "wb") as f:
                if data is None:
                    f.seek(BIG + 1)
                    f.write(b"\0")
                else:
                    f.write(data if isinstance(data, bytes) else data.encode("utf-8"))
            found = check(folder, names, mails)
            word = kind.split(" (")[0]
            ok = any(k.startswith(word) or word in k for k, _r, _d in found)
            shown += ok
            print(f"  {'caught' if ok else 'MISSED'} {kind}: {found[0][0] + ': ' + found[0][2] if found else 'nothing'}")
        finally:
            shutil.rmtree(folder, ignore_errors=True)
    clean = tempfile.mkdtemp(prefix="publish-selftest-")
    try:
        with open(os.path.join(clean, "ok.md"), "w", encoding="utf-8") as f:
            f.write("Fine text, noreply@anthropic.com, <your folder>/x.\n")
        quiet = not check(clean, names, mails)
        print(f"  {'quiet' if quiet else 'WRONGLY FAILED'}: a clean folder")
    finally:
        shutil.rmtree(clean, ignore_errors=True)
    if shown != len(cases) or not quiet:
        sys.exit("the checks do not catch everything")
    print(f"all {len(cases)} kinds of failure are caught; a clean folder passes")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out")
    p.add_argument("--against", action="append", default=[], help="a folder of the games' files: nothing in the export may equal one")
    p.add_argument("--external", default=os.path.join(ROOT, "external") if os.path.isdir(os.path.join(ROOT, "external")) else os.path.join(licenses.MAIN, "external"))
    p.add_argument("--selftest", action="store_true")
    a = p.parse_args()
    if a.selftest:
        return selftest()
    if not a.out:
        sys.exit("give --out or --selftest")
    export(a.out, a.against, a.external)


if __name__ == "__main__":
    main()
