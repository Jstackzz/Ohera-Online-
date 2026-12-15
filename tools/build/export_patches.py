#!/usr/bin/env python3
"""Write patches\\zakuro\\ from the branch `opfg` of external\\zakuro, and refuse a series that names anyone.

    python -I tools\\build\\export_patches.py [--check]

Every commit of pin..opfg has to be by `opfg <opfg@localhost>`, author and committer (a commit picked from another
branch keeps its author: give it ours first, `git -c user.name=opfg -c user.email=opfg@localhost commit --amend
--no-edit --reset-author`, or a rebase with that as --exec). Every patch written has to start `From: opfg
<opfg@localhost>`, and no patch may hold, anywhere, this PC's own git name or address (the global and the
repository's `user.name` / `user.email`) or, in a header or trailer line, any address but ours and the
assistant's (ALLOWED). It says
which commit or file is at fault and never prints the name or the address found. On a fault nothing in
patches\\zakuro changes. --check looks at the commits and at the patches that are there, and writes nothing.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ZAKURO = os.path.join(ROOT, "external", "zakuro")
PATCHES = os.path.join(ROOT, "patches", "zakuro")
PIN = "14e5786"
OURS = ("opfg", "opfg@localhost")
# addresses a header or trailer line may hold: ours, and the assistant's in the Co-Authored-By lines of the
# rollback session's commits (no person's)
ALLOWED = {OURS[1], "noreply@anthropic.com"}
# header and trailer lines that name a person
NAMING = re.compile(r"^(From|Signed-off-by|Co-authored-by|Reviewed-by|Acked-by|Cc|Reported-by|Tested-by):\s*(.*)$", re.I)
ADDRESS = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+")


def git(*args, cwd=ZAKURO):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def private():
    """this PC's own git names and addresses, lower case: never printed"""
    found = set()
    for where in (["--global"], [], ["--system"]):
        for key in ("user.name", "user.email"):
            for cwd in (ROOT, ZAKURO):
                value = git("config", *where, key, cwd=cwd).stdout.strip().lower()
                if value and value not in OURS:
                    found.add(value)
    return found


def commits_at_fault():
    lines = git("log", "--format=%h%x09%an%x09%ae%x09%cn%x09%ce", f"{PIN}..opfg").stdout.splitlines()
    return [line.split("\t")[0] for line in lines if tuple(line.split("\t")[1:]) != OURS + OURS]


def patch_faults(folder, hidden):
    faults = []
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".patch"):
            continue
        with open(os.path.join(folder, name), encoding="utf-8", errors="replace") as f:
            lines = f.read().split("\n")
        if len(lines) < 2 or lines[1] != f"From: {OURS[0]} <{OURS[1]}>":
            faults.append(f"{name}: its From line is not ours")
        for number, line in enumerate(lines, 1):
            low = line.lower()
            if any(value in low for value in hidden):
                faults.append(f"{name}, line {number}: this PC's git name or address")
            named = NAMING.match(line)
            if named and any(address.lower() not in ALLOWED for address in ADDRESS.findall(named.group(2))):
                faults.append(f"{name}, line {number}: a {named.group(1)} line with another address")
    return faults


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="write nothing: look at the commits and the patches that are there")
    a = ap.parse_args()
    hidden = private()
    faults = [f"commit {short}: its author or committer is not ours" for short in commits_at_fault()]
    if a.check:
        faults += patch_faults(PATCHES, hidden)
    elif not faults:
        scratch = tempfile.mkdtemp(prefix="opfg-series-")
        try:
            made = git("format-patch", "-q", "-o", scratch, f"{PIN}..opfg")
            if made.returncode != 0:
                sys.exit("git format-patch failed")
            faults = patch_faults(scratch, hidden)
            if not faults:
                for name in os.listdir(PATCHES):
                    if name.endswith(".patch"):
                        os.remove(os.path.join(PATCHES, name))
                names = sorted(name for name in os.listdir(scratch) if name.endswith(".patch"))
                for name in names:
                    shutil.copyfile(os.path.join(scratch, name), os.path.join(PATCHES, name))
                print(f"wrote {len(names)} patches, the last {names[-1]}")
        finally:
            shutil.rmtree(scratch, ignore_errors=True)
    for fault in faults:
        print("FAULT:", fault)
    if faults:
        sys.exit("the series names someone: nothing written" if not a.check else "the series names someone")
    print("every commit and every patch is by opfg <opfg@localhost>, and none holds this PC's git name or address")


if __name__ == "__main__":
    main()
