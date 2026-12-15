#!/usr/bin/env python3
r"""Checks what the launcher and the game really write against contract\link.json (its "about" says how to read it).

    python -I contract\check.py                      the file itself: every sample state and every ask in it fits
    python -I contract\check.py <ui.json> [...]      a ui.json as the launcher wrote it

In a test that runs the launcher (launcher\tools\e2e.py, online_rig.py, tools\build\try_online.py):

    watch = Watch(folder)      a thread reads every ui.json under the folder each time it changes
    ...
    errors = watch.end()       what did not fit, each once: of those ui.json, and of the cmd, ask and status lines in
                               the logs under the folder
"""
from __future__ import annotations

import copy
import json
import os
import re
import sys
import threading
import time
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))

with open(os.path.join(HERE, "link.json"), encoding="utf-8") as _f:
    LINK = json.load(_f)


def fit(value, want, at: str = "") -> list[str]:
    """what of a ui.json value does not fit its type"""
    def bad(what: str) -> list[str]:
        return [f"{at or 'ui.json'}: {what}"]
    if isinstance(want, str):
        ok = {"string": isinstance(value, str), "bool": isinstance(value, bool),
              "int": isinstance(value, int) and not isinstance(value, bool)}[want]
        return [] if ok else bad(f"{value!r} is no {want}")
    if "one_of" in want:
        return [] if value in want["one_of"] else bad(f"{value!r} is none of {want['one_of']}")
    if "nullable" in want:
        return [] if value is None else fit(value, want["nullable"], at)
    if set(want) == {"list"} and not isinstance(value, dict):
        if not isinstance(value, list):
            return bad(f"{value!r} is no list")
        return [e for item in value for e in fit(item, want["list"], at + "[]")]
    if not isinstance(value, dict):
        return bad(f"{value!r} is no object")
    errors = []
    for key in value:
        if key not in want:
            errors += bad(f"the key {key!r} is not in the contract")
    for key, kind in want.items():
        inner = kind["optional"] if isinstance(kind, dict) and set(kind) == {"optional"} else kind
        if key in value:
            errors += fit(value[key], inner, f"{at}.{key}" if at else key)
        elif inner is kind:
            errors += bad(f"the key {key!r} is missing")
    return errors


def fit_line(part: str, line: str, test: bool = False) -> list[str]:
    """what of a line of ask.txt, cmd.txt or status.txt does not fit (`part`: ask, cmd, status)"""
    tokens = line.split()
    if part == "ask" and tokens[:1] == ["ask"]:
        tokens = [t for t in tokens[1:] if not t.startswith("n=")]
    if not tokens:
        return [f"{part}: an empty line"]
    verb, want = tokens[0], LINK[part].get(tokens[0])
    if want is None:
        return [f"{part}: {verb!r} is not in the contract"]
    if want.get("words"):
        return []
    errors, seen = [], set()
    for token in tokens[1:]:
        key, eq, value = token.partition("=")
        kind = want.get(key)
        if not eq or kind is None:
            errors.append(f"{part} {verb}: {token if not eq else key!r} is not in the contract")
            continue
        seen.add(key)
        if isinstance(kind, dict) and "test" in kind:
            if not test:
                errors.append(f"{part} {verb}: {key} is a test's key")
            kind = kind["test"]
        if isinstance(kind, dict) and "optional" in kind:
            kind = kind["optional"]
        value = urllib.parse.unquote(value)
        if isinstance(kind, dict):
            if value not in kind["one_of"]:
                errors.append(f"{part} {verb}: {key}={value} is none of {kind['one_of']}")
        elif kind == "int" and not re.fullmatch(r"-?\d+", value):
            errors.append(f"{part} {verb}: {key}={value} is no number")
        elif kind == "hex" and not re.fullmatch(r"[0-9a-f]+|none", value):
            errors.append(f"{part} {verb}: {key}={value} is no hash")
    for key, kind in want.items():
        if key not in seen and not (isinstance(kind, dict) and ("optional" in kind or "test" in kind)):
            errors.append(f"{part} {verb}: {key}= is missing")
    return errors


def merged(base, over):
    if not (isinstance(base, dict) and isinstance(over, dict)):
        return copy.deepcopy(over)
    out = dict(base)
    for key, value in over.items():
        out[key] = merged(base[key], value) if key in base else copy.deepcopy(value)
    return out


def state(name: str) -> dict:
    """a sample state, whole (`from` another, `with` its changes laid over it)"""
    sample = LINK["states"][name]
    return merged(state(sample["from"]), sample["with"]) if "from" in sample else copy.deepcopy(sample)


def check_file() -> list[str]:
    errors = [f"the state {name!r}: {e}" for name in LINK["states"] for e in fit(state(name), LINK["ui"])]
    for play in LINK["play"]:
        for step in play["steps"]:
            if "asks" in step:
                errors += [f"{play['what']}: {e}" for e in fit_line("ask", step["asks"])]
    return errors


# the lines as the logs have them: the launcher's ("... cmd hold roster=op", "bridge: ask n=3 lobbies") and the game's
# ("status: ready ...", "command: hold ...", "menu: ask n=3 ...")
LINES = [("cmd", re.compile(r"(?:: cmd |opfg::link\] command: )(.+)$")),
         ("ask", re.compile(r"bridge: (ask n=\d+ .+)$")),
         ("status", re.compile(r"opfg::link\] status: (.+)$"))]


def fit_log(path: str, test: bool) -> list[str]:
    errors = []
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            for part, pattern in LINES:
                found = pattern.search(line.rstrip())
                if found:
                    errors += fit_line(part, found.group(1), test)
    return errors


class Watch:
    """every ui.json under a folder, read each time it changes, till end()"""

    def __init__(self, folder: str, test: bool = True):
        self.folder, self.test = folder, test
        self.errors: dict[str, int] = {}
        self.read = 0
        self.keep: set[str] = set()   # which values of the one_of keys were seen: what the run did cover
        self.seen: dict[str, float] = {}
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def files(self, names: tuple[str, ...]):
        for root, _, files in os.walk(self.folder):
            for name in files:
                if name.endswith(names):
                    yield os.path.join(root, name)

    def add(self, errors: list[str]) -> None:
        for error in errors:
            self.errors[error] = self.errors.get(error, 0) + 1

    def run(self) -> None:
        paths, looked = [], 0.0
        while not self.stop.is_set():
            if time.monotonic() - looked > 2:
                paths, looked = list(self.files(("ui.json",))), time.monotonic()
            for path in paths:
                try:
                    stamp = os.stat(path).st_mtime
                    if self.seen.get(path) == stamp:
                        continue
                    with open(path, encoding="utf-8") as f:
                        value = json.load(f)
                except (OSError, ValueError):
                    continue
                self.seen[path] = stamp
                self.read += 1
                self.add(fit(value, LINK["ui"]))
                for part in ("queue", "series", "lobby", "pick", "watch"):
                    if isinstance(value.get(part), dict) and value[part].get("state"):
                        self.keep.add(f"{part} {value[part]['state']}")
            self.stop.wait(0.05)

    def end(self, ui: bool = True) -> list[str]:
        """`ui`: a ui.json has to have been there (not in a run whose games have no online menu)"""
        self.stop.set()
        self.thread.join(5)
        logs = 0
        for path in self.files((".log",)):
            logs += 1
            self.add(fit_log(path, self.test))
        if ui and not self.read:
            self.add(["no ui.json was read"])
        print(f"  contract: {self.read} ui.json read ({', '.join(sorted(self.keep)) or 'idle'}), {logs} logs, "
              f"{len(self.errors)} kinds of error", flush=True)
        for error, count in self.errors.items():
            print(f"  CONTRACT: {error} ({count} times)", flush=True)
        return list(self.errors)


def main() -> int:
    errors = check_file()
    for path in sys.argv[1:]:
        with open(path, encoding="utf-8") as f:
            errors += [f"{path}: {e}" for e in fit(json.load(f), LINK["ui"])]
    for error in errors:
        print(error)
    print(f"contract: {'FAILED' if errors else 'PASSED'}, {len(LINK['states'])} states, {len(LINK['play'])} plays")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
