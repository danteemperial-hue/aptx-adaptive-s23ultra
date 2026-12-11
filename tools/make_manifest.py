# SPDX-License-Identifier: GPL-2.0-only
"""Pin the stock inputs with SHA-256.

Run once after pulling the files from your own device, commit the result, and
every later step refuses to run against different bytes:

    python tools/make_manifest.py inputs/

The manifest is a convenience, not proof of provenance: it records the files
*you* supplied.  The structural checks in tools/inputs.py are what catch a
different firmware.
"""
import argparse
import json
import os
import sys

from inputs import MANIFEST_FILES, sha256_file


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", help="directory with the stock files")
    ap.add_argument("--out", help="output manifest (default: <inputs>/manifest.json)")
    ap.add_argument("--device", default="SM-S918B")
    ap.add_argument("--firmware", default="S918BXXUAGZIF / CP2A.260605.016")
    args = ap.parse_args()

    out = args.out or os.path.join(args.inputs, "manifest.json")
    files, missing = {}, []
    for name in MANIFEST_FILES:
        path = os.path.join(args.inputs, name)
        if os.path.isfile(path):
            files[name] = sha256_file(path)
        else:
            missing.append(name)
    if not files:
        print(f"no stock files found in {args.inputs}", file=sys.stderr)
        return 1
    manifest = {
        "schema": 1,
        "device": args.device,
        "firmware": args.firmware,
        "generated_by": "tools/make_manifest.py",
        "files": files,
    }
    with open(out, "w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2)
        handle.write("\n")
    print(f"wrote {out} ({len(files)} file(s))")
    for name in missing:
        print(f"warning: {name} not found, not pinned", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
