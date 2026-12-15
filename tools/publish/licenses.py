r"""Makes the licence texts of everything in Ohera Online's sources and in its player package, and the NOTICE.

    python -I tools\publish\licenses.py --out <folder> [--notice <file>] [--external <folder with zakuro\ and 3dsrecomp\>]
        [--sdl <SDL3 sources>] [--llvm <LLVM install>]

<folder> must not be there. It gets one text per part (Ohera Online.txt, Zakuro.txt, 3dsrecomp.txt, Rust crates.txt, Qt.txt,
LGPL-3.0.txt, GPL-3.0.txt, SDL3.txt, LLVM.txt, Python.txt, Microsoft C++ runtime.txt), and the NOTICE (default: NOTICE.txt
beside <folder>) says which part is under which licence and where it is used.

Nothing is downloaded and nothing is guessed. A text this PC has is copied from where it is (named in the NOTICE). A text it
does not have makes the script stop with the exact place to get it (`MISSING`), unless it is on the list of things this script
says out loud it cannot show (UNSHOWN: the Microsoft redistributable terms, the 3dsrecomp copyright holder).

Rust crates: `cargo metadata --offline` of Zakuro's and 3dsrecomp's workspaces lists what a program links; each crate's own
licence files are used. A crate without a text of its own gets the standard text of the licence it names, with its authors on
the copyright line for MIT (as cargo-about does), taken from another crate's copy of that text; BSL-1.0, Apache-2.0 and the
rest are never written from memory.
"""
import argparse
import glob
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
MAIN = os.environ.get("OPFG_MAIN_CHECKOUT") or os.path.join(os.path.expanduser("~"), "source", "repos", "opfg-rollback")
TEXT_NAMES = re.compile(r"(?i)(licen[cs]e|copying|notice|unlicense|ofl|ufl|hack|emoji)")

# what a stranger can still not read from the package, said in the NOTICE
UNSHOWN = [
    "The Microsoft Visual C++ runtime DLLs (vcruntime140.dll, vcruntime140_1.dll, msvcp140.dll, msvcp140_1.dll): they are "
    "Microsoft's 'distributable code' and the terms are Microsoft's, not on the PC that made this package (the Redist.txt of "
    "Visual Studio only points to https://aka.ms/vs/18/redistribution). Read them there, and the Visual Studio licence at "
    "https://visualstudio.microsoft.com/license-terms/, before you rely on the package carrying these files.",
    "3dsrecomp: its Cargo.toml says `license = \"MIT\"` and its repository has no licence file and names no copyright "
    "holder. The MIT text is given with the holder line left as 'the 3dsrecomp authors (not named in the source)'. The "
    "author should add a LICENSE file; until then this is what its own metadata says, not more.",
]


def read(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read().strip().replace("\r\n", "\n")


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="\r\n") as f:
        f.write(text.rstrip() + "\n")


def need(path, where):
    if not os.path.exists(path):
        sys.exit(f"MISSING {path}\n  get it from: {where}")
    return path


def cargo(repo):
    said = subprocess.run(["cargo", "metadata", "--format-version", "1", "--locked", "--offline", "--filter-platform",
                           "x86_64-pc-windows-msvc"], cwd=repo, check=True, capture_output=True).stdout
    return json.loads(said)["packages"]


def crate_texts(package):
    folder = os.path.dirname(package["manifest_path"])
    found = glob.glob(os.path.join(folder, "*")) + glob.glob(os.path.join(folder, "fonts", "*.txt"))
    return sorted(p for p in found if os.path.isfile(p) and TEXT_NAMES.match(os.path.basename(p)))


# a standard text, found in some crate's copy; the marker says which text it is
STANDARD = {
    "Apache-2.0": lambda t: "Apache License" in t and "Version 2.0, January 2004" in t and "LLVM Exceptions" not in t,
    "BSL-1.0": lambda t: "Boost Software License - Version 1.0" in t,
    "MIT": lambda t: t.lstrip().startswith("MIT License") or "Permission is hereby granted, free of charge" in t,
}
SOURCES = {"Apache-2.0": "https://www.apache.org/licenses/LICENSE-2.0.txt",
           "BSL-1.0": "https://www.boost.org/LICENSE_1_0.txt", "MIT": "https://opensource.org/license/mit"}
MIT_BODY = re.compile(r"Permission is hereby granted.*", re.S)


def standard(name, pool):
    for text in pool:
        if STANDARD[name](text):
            return text
    sys.exit(f"MISSING the standard text of {name} in any crate on this PC\n  get it from: {SOURCES[name]}")


def mit_for(holder, pool):
    body = MIT_BODY.search(standard("MIT", pool)).group(0)
    return f"MIT License\n\nCopyright (c) {holder}\n\n{body}"


def first_licence(expression):
    """the licence a crate without a text is given: the one it is offered under, MIT or Apache-2.0 first"""
    parts = re.split(r"\s+(?:OR|AND)\s+|/", expression.strip("() "))
    for want in ("MIT", "Apache-2.0", "BSL-1.0"):
        for part in parts:
            if part.split(" WITH ")[0] == want:
                return want
    return None


def rust_crates(out, external):
    rows, texts, nofile = {}, {}, []
    for program, repo in (("zakuro.exe, boot.exe", "zakuro"), ("3dsrecomp.exe", "3dsrecomp")):
        for package in cargo(os.path.join(external, repo)):
            key = (package["name"], package["version"])
            row = rows.setdefault(key, {"licence": package.get("license") or "see its licence file",
                                         "authors": ", ".join(package.get("authors") or []).strip(),
                                         "programs": set(), "texts": set(), "package": package})
            row["programs"].add(program)
            for path in crate_texts(package):
                text = read(path)
                row["texts"].add(texts.setdefault(text, len(texts) + 1))
    pool = list(texts)
    llvm_text = next((t for t in pool if "LLVM Exceptions" in t and "TERMS AND CONDITIONS" in t), None)
    for key, row in sorted(rows.items()):
        if row["texts"]:
            continue
        # workspace crates (Zakuro's own, 3dsrecomp's own) are under the licence of their repository, said below
        which = first_licence(row["licence"]) if row["package"]["source"] else None
        if row["package"]["source"] is None:
            row["note"] = "a crate of its own repository: that repository's licence, Zakuro.txt or 3dsrecomp.txt"
            continue
        if re.search(r"LLVM-exception", row["licence"]) and llvm_text:
            row["texts"].add(texts.setdefault(llvm_text, len(texts) + 1))
        elif which == "MIT":
            holder = re.sub(r"\s*<[^>]*>", "", row["authors"]) or "its authors (not named in the crate)"  # no addresses
            row["texts"].add(texts.setdefault(mit_for(holder, pool), len(texts) + 1))
        elif which in ("Apache-2.0", "BSL-1.0"):
            row["texts"].add(texts.setdefault(standard(which, pool), len(texts) + 1))
        else:
            nofile.append((key, row["licence"]))
    if nofile:
        sys.exit("MISSING a text for: " + ", ".join(f"{n} {v} ({l})" for (n, v), l in nofile))
    lines = ["The Rust libraries in zakuro.exe, boot.exe and 3dsrecomp.exe, each with its licence. The licence texts follow, "
             "numbered. A library without a text of its own in its package is given the standard text of the licence it names "
             "(MIT with its authors on the copyright line), taken from other libraries on this PC.", ""]
    for (name, version), row in sorted(rows.items()):
        said = (f"texts {', '.join(map(str, sorted(row['texts'])))}" if row["texts"] else row.get("note", "no text"))
        lines.append(f"{name} {version}: {row['licence']}; {said}")
    for text, number in texts.items():
        lines += ["", "", f"======== text {number} ========", "", text]
    write(os.path.join(out, "Rust crates.txt"), "\n".join(lines))
    return len(rows)


def make(out, notice, external, sdl, llvm):
    os.makedirs(out)
    here = os.path.join(ROOT, "launcher", "licenses")
    for name in ("Qt.txt", "LGPL-3.0.txt", "GPL-3.0.txt"):
        write(os.path.join(out, name), read(need(os.path.join(here, name), "launcher\\licenses in these sources")))
    write(os.path.join(out, "Ohera Online.txt"), read(os.path.join(ROOT, "LICENSE")))
    write(os.path.join(out, "Zakuro.txt"), read(need(os.path.join(external, "zakuro", "LICENSE"), "https://github.com/fearkov/zakuro")))
    write(os.path.join(out, "SDL3.txt"), read(need(os.path.join(sdl, "LICENSE.txt"), "https://github.com/libsdl-org/SDL release-3.4.16 (LICENSE.txt)")))
    write(os.path.join(out, "Python.txt"), read(need(os.path.join(sys.base_prefix, "LICENSE.txt"), "https://docs.python.org/3/license.html")))
    llvm_text = read(need(os.path.join(llvm, "include", "llvm", "Support", "LICENSE.TXT"), "https://llvm.org/LICENSE.txt"))
    write(os.path.join(out, "LLVM.txt"),
          "toolchain\\bin (clang, lld-link, llvm-ar) and toolchain\\lib\\clang (clang's headers) are from the LLVM Project, "
          "https://llvm.org, under the Apache License 2.0 with LLVM Exceptions:\n\n" + llvm_text)
    n = rust_crates(out, external)
    mit = read(os.path.join(ROOT, "LICENSE"))
    body = MIT_BODY.search(mit).group(0)
    write(os.path.join(out, "3dsrecomp.txt"),
          "3dsrecomp (the recompiler, `3dsrecomp.exe`) declares `license = \"MIT\"` in its Cargo.toml. Its repository "
          "(https://github.com/fearkov/3dsrecomp, pinned in tools\\build\\build.py) has no licence file and names no copyright "
          "holder. This is the standard MIT text with the holder line as its own metadata allows:\n\nMIT License\n\n"
          "Copyright (c) the 3dsrecomp authors (not named in the source)\n\n" + body)
    write(os.path.join(out, "Microsoft C++ runtime.txt"),
          "vcruntime140.dll, vcruntime140_1.dll, msvcp140.dll and msvcp140_1.dll beside the programs are Microsoft's, unchanged "
          "copies of the redistributable files of Visual Studio (VC\\Redist), and Python's own copies of two of them. They stay "
          "Microsoft's and may be used only with these programs. The terms are not on the PC that made this package: "
          "https://aka.ms/vs/18/redistribution and https://visualstudio.microsoft.com/license-terms/.")
    rows = [
        ("Ohera Online (launcher, server, tools, text, patches, overrides)", "MIT", "Ohera Online.txt", "sources, package"),
        ("Zakuro (the 3DS runtime; our patches are applied to it)", "MIT", "Zakuro.txt", "package (app\\)"),
        ("3dsrecomp (the recompiler)", "MIT as its Cargo.toml says; no text in its repository", "3dsrecomp.txt", "package (app\\)"),
        (f"{n} Rust crates in the programs above", "MIT, Apache-2.0, BSL-1.0, OFL-1.1, Ubuntu-font-1.0 and others", "Rust crates.txt", "package (app\\)"),
        ("Qt 6.12 (the launcher's windows)", "LGPL-3.0 (Qt's DLLs, unchanged, replaceable)", "Qt.txt, LGPL-3.0.txt, GPL-3.0.txt", "package"),
        ("SDL 3.4 (controllers, linked into the launcher)", "zlib", "SDL3.txt", "package"),
        ("LLVM: clang, lld-link, llvm-ar and clang's headers", "Apache-2.0 with LLVM Exceptions", "LLVM.txt", "package (toolchain\\)"),
        ("Python (a trimmed copy runs the build scripts)", "PSF License", "Python.txt", "package (python\\)"),
        ("Microsoft Visual C++ runtime DLLs", "Microsoft's redistributable terms (not shown, see below)", "Microsoft C++ runtime.txt", "package"),
    ]
    lines = ["Ohera Online: licences of what is in its sources and in its player package", "",
             "Ohera Online is not affiliated with, or endorsed by, the rights holders of One Piece: Great Pirate Colosseum or of "
             "Dragon Ball Z: Extreme Butoden. Nothing of those games is in these sources or in the package: a player makes "
             "the game on their own PC from their own dumps.", "",
             "The texts are in the licenses folder. This file is made by tools\\publish\\licenses.py.", ""]
    for part, licence, files, where in rows:
        lines.append(f"- {part}\n    {licence}; text: {files}; in: {where}")
    lines += ["", "What this file cannot show:"] + [f"- {u}" for u in UNSHOWN]
    write(notice, "\n".join(lines))
    print(f"{out}: {len(os.listdir(out))} texts, {n} Rust crates; {notice}")


def tools_dirs():
    """(SDL3's sources, LLVM's install) as this PC has them"""
    return (os.environ.get("SDL_DIR") or os.path.join(os.path.dirname(MAIN), "mk-arcade-rollback", "external", "SDL3"),
            os.environ.get("LLVM_DIR") or os.path.join(os.path.dirname(MAIN), "mk9-rollback", "external", "llvm"))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", required=True)
    p.add_argument("--notice")
    p.add_argument("--external", default=os.path.join(ROOT, "external") if os.path.isdir(os.path.join(ROOT, "external")) else os.path.join(MAIN, "external"))
    p.add_argument("--sdl", default=os.environ.get("SDL_DIR") or os.path.join(os.path.dirname(MAIN), "mk-arcade-rollback", "external", "SDL3"))
    p.add_argument("--llvm", default=os.environ.get("LLVM_DIR") or os.path.join(os.path.dirname(MAIN), "mk9-rollback", "external", "llvm"))
    a = p.parse_args()
    out = os.path.abspath(a.out)
    if os.path.exists(out):
        sys.exit(f"{out} is there already")
    make(out, os.path.abspath(a.notice or os.path.join(os.path.dirname(out), "NOTICE.txt")), a.external, a.sdl, a.llvm)


if __name__ == "__main__":
    main()
