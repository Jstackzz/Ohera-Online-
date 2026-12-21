r"""The zip a launcher installs as an update, and the update file that names it (docs\LAUNCHER.md section 9, "Offering a later release").

    python -I tools\publish\update_zip.py <Ohera-Online-x.y.z.zip> --url <https link the update zip will have> [--notes "text"]

The launcher's updater (launcher\src\Updater.cpp) unpacks a release and looks for the folder `Ohera-Online` in it, with
`Ohera Online.exe` and a VERSION.txt whose first line starts `Ohera-Online <version>,`. The package zip a player downloads
holds the same files in a folder named `Ohera Online` (with a space), which every launcher shipped so far cannot install.
This writes <zip stem>-update.zip with the files under `Ohera-Online/`, and next to it <that>.json: the update file for the
server (version, url, sha256, size, notes), made from the zip it just wrote. Nothing is uploaded or posted.
"""
import argparse
import hashlib
import json
import os
import re
import sys
import zipfile


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("zip")
    ap.add_argument("--url", required=True, help="where the update zip will be (https)")
    ap.add_argument("--notes", default="")
    a = ap.parse_args()
    src = os.path.abspath(a.zip)
    target = src[:-4] + "-update.zip"
    if os.path.exists(target):
        sys.exit(f"{target} is there already")
    with zipfile.ZipFile(src) as z, zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as out:
        names = z.namelist()
        root = names[0].split("/")[0]
        first = z.read(root + "/VERSION.txt").decode("utf-8-sig")
        m = re.match(r"Ohera-Online (\d+(?:\.\d+)*),", first)
        if not m:
            sys.exit("VERSION.txt's first line is not 'Ohera-Online <version>, ...'")
        for info in z.infolist():
            if info.is_dir():
                continue
            out.writestr("Ohera-Online/" + info.filename.split("/", 1)[1], z.read(info))
    with open(target, "rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    update = {"version": m.group(1), "url": a.url, "sha256": digest, "size": os.path.getsize(target), "notes": a.notes}
    with open(target[:-4] + ".json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(update, f, indent=1)
        f.write("\n")
    print(f"{target}\n{target[:-4]}.json\n{json.dumps(update)}")


if __name__ == "__main__":
    main()
