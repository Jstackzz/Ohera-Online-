r"""The one compiler of the player package (docs\LAUNCHER.md, "The one compiler"): LLVM's clang, lld and llvm-ar alone.

    python -I tools\build\toolchain.py --out <folder> [--llvm <LLVM bin folder>]

build.py makes one for itself in build\toolchain and compiles with it; the player package has one in toolchain\.

Makes <folder>: bin\ with clang.exe, lld-link.exe and llvm-ar.exe, clang's own headers, and opfg\ with two small headers
and the few C functions of tools\build\toolchain\. The generated code needs nothing else: no function of a C runtime
is called and the library imports nothing. bin\clang.cfg, which clang reads by itself, says where these are and keeps
Visual Studio's and the Windows SDK's headers and libraries out, also on a PC that has them. So build.py takes the
folder as any other LLVM with --llvm. The build id has the linker and these files in it: such a library and one
linked with Visual Studio's runtime are two builds, though the recompiled code in them is the same.

The LLVM is only read. Nothing is downloaded.
"""
import argparse
import hashlib
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import full_llvm  # noqa: E402

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "toolchain")
PROGRAMS = ("clang.exe", "lld-link.exe", "llvm-ar.exe")
# clang reads <its own name>.cfg beside itself; a line that begins with $ is for the link alone
CONFIG = """# made by tools\\build\\toolchain.py: nothing of Visual Studio or the Windows SDK
--target=x86_64-pc-windows-msvc
-nostdlibinc
-isystem <CFGDIR>/../opfg/include
$-fuse-ld=lld
$-Wl,-nodefaultlib,-noentry,-brepro
$<CFGDIR>/../opfg/opfg_rt.o
"""


def size(folder):
    return sum(os.path.getsize(os.path.join(base, name)) for base, _, names in os.walk(folder) for name in names)


def marker():
    """what a folder made now would be made of; written last, so that a half-made folder has none"""
    made = hashlib.sha256(CONFIG.encode())
    for name in (os.path.join("include", "math.h"), os.path.join("include", "string.h"), "opfg_rt.c"):
        with open(os.path.join(HERE, name), "rb") as f:
            made.update(f.read().replace(b"\r\n", b"\n"))
    return made.hexdigest() + "\n"


def make(source, out):
    """the folder `out`, from the LLVM whose bin folder is `source`"""
    os.makedirs(os.path.join(out, "bin"))
    for name in PROGRAMS:
        shutil.copy2(os.path.join(source, name), os.path.join(out, "bin", name))
    clang = os.path.join(out, "bin", "clang.exe")
    headers = subprocess.run([os.path.join(source, "clang.exe"), "-print-resource-dir"], check=True, capture_output=True,
                             text=True).stdout.strip()
    version = os.path.basename(headers)
    shutil.copytree(os.path.join(headers, "include"), os.path.join(out, "lib", "clang", version, "include"))
    shutil.copytree(os.path.join(HERE, "include"), os.path.join(out, "opfg", "include"))
    shutil.copy2(os.path.join(HERE, "opfg_rt.c"), os.path.join(out, "opfg", "opfg_rt.c"))
    with open(os.path.join(out, "bin", "clang.cfg"), "w", encoding="ascii", newline="\n") as f:
        f.write(CONFIG)
    # -fno-builtin: clang would make a call of memcpy out of memcpy's own loop
    subprocess.run([clang, "-O2", "-fno-builtin", "-c", "opfg_rt.c", "-o", "opfg_rt.o"], check=True, cwd=os.path.join(out, "opfg"))
    with open(os.path.join(out, "made-of.txt"), "w", encoding="ascii", newline="\n") as f:
        f.write(marker())


def current(out):
    """the bin folder of the compiler in `out`, made when it is not there or was made from other files of ours"""
    try:
        with open(os.path.join(out, "made-of.txt"), encoding="ascii") as f:
            if f.read() == marker():
                return os.path.join(out, "bin")
    except OSError:
        pass
    source = full_llvm()
    shutil.rmtree(out, ignore_errors=True)
    make(source, out)
    print(f"made the compiler folder {out} from {source}")
    return os.path.join(out, "bin")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--llvm", help="LLVM's bin folder (else as build.py finds it)")
    p.add_argument("--out", required=True, help="the folder to make; it must not be there")
    a = p.parse_args()
    out = os.path.abspath(a.out)
    if os.path.exists(out):
        sys.exit(f"{out} is there already")
    make(full_llvm(a.llvm), out)
    for part in ("bin", "lib", "opfg"):
        print(f"{part}: {size(os.path.join(out, part)) / 1e6:.1f} MB")
    print(f"made {out}: {size(out) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
