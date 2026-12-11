#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Assemble the KernelSU module ZIP from module/ + the three payloads.

    python tools/package_module.py
    python tools/package_module.py --payload-dir build/payloads --out dist/x.zip

The archive root is the *contents* of module/ (module.prop must be at the zip
root, not inside a folder), which is what KernelSU expects.

Refuses to build without the three payloads unless --template is given; the
template archive is structure only and is not installable.
"""
import argparse
import os
import sys
import zipfile

from inputs import apk_problems, hal_problems, jni_problems

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
PAYLOADS = ("libjni.so", "Bluetooth.apk", "libseh.so")


def read_version(module_dir: str) -> str:
    for line in open(os.path.join(module_dir, "module.prop"), encoding="utf-8"):
        if line.startswith("version="):
            return line.split("=", 1)[1].strip()
    return "unknown"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--module", default=os.path.join(REPO, "module"))
    ap.add_argument("--payload-dir", default=None,
                    help="default: <module>/payload")
    ap.add_argument("--out", default=None,
                    help="default: dist/AptX-Adaptive-S23-Ultra-<version>.zip")
    ap.add_argument("--template", action="store_true",
                    help="build a structure-only archive without payloads")
    args = ap.parse_args()

    module = os.path.abspath(args.module)
    payload_dir = os.path.abspath(args.payload_dir or os.path.join(module, "payload"))
    version = read_version(module)
    out = os.path.abspath(args.out or os.path.join(
        REPO, "dist", f"AptX-Adaptive-S23-Ultra-{version}.zip"))

    if not args.template:
        missing = [name for name in PAYLOADS
                   if not os.path.isfile(os.path.join(payload_dir, name))]
        if missing:
            print("missing payloads in " + payload_dir + ":", file=sys.stderr)
            for name in missing:
                print(f"  - {name}", file=sys.stderr)
            print("build them first (README, steps 3-6), or use --template for "
                  "a structure-only archive", file=sys.stderr)
            return 1
        checks = [("libjni.so", jni_problems),
                  ("Bluetooth.apk", apk_problems),
                  ("libseh.so", hal_problems)]
        bad = False
        for name, check in checks:
            problems = check(os.path.join(payload_dir, name))
            if problems:
                bad = True
                print(f"{name}: FAIL", file=sys.stderr)
                for problem in problems:
                    print(f"  - {problem}", file=sys.stderr)
        if bad:
            return 1

    os.makedirs(os.path.dirname(out), exist_ok=True)
    entries = 0
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        for root, _dirs, files in os.walk(module):
            if os.path.abspath(root).startswith(payload_dir):
                continue
            for name in sorted(files):
                path = os.path.join(root, name)
                if name == ".gitkeep":
                    continue
                arcname = os.path.relpath(path, module).replace(os.sep, "/")
                archive.write(path, arcname)
                entries += 1
        if not args.template:
            for name in PAYLOADS:
                archive.write(os.path.join(payload_dir, name), "payload/" + name)
                entries += 1

    print(f"module: {module}")
    print(f"payloads: {'none (template)' if args.template else payload_dir}")
    print(f"written: {out} ({os.path.getsize(out)} bytes, {entries} entries)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
