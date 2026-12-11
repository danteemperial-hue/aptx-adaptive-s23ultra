# SPDX-License-Identifier: GPL-2.0-only
"""Check that the stock inputs match this port's firmware.

    python tools/check_inputs.py --jni inputs/libbluetooth_jni.so \\
        --hal inputs/libsehbluetooth_audio_session_aidl.so \\
        --apk inputs/Bluetooth.apk --manifest inputs/manifest.json

Exit code 0 means every supplied file passed both the manifest hash (when
given) and the structural checks: hook prologues, branch sites, HAL patch sites,
APK layout.  Nothing is modified.
"""
import argparse
import sys

from inputs import InputError, apk_problems, check_manifest, hal_problems, jni_problems


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--jni")
    ap.add_argument("--hal")
    ap.add_argument("--apk")
    ap.add_argument("--manifest")
    args = ap.parse_args()

    checks = [("jni", args.jni, jni_problems),
              ("hal", args.hal, hal_problems),
              ("apk", args.apk, apk_problems)]
    if not any(path for _, path, _ in checks):
        ap.error("give at least one of --jni, --hal, --apk")

    failed = False
    for label, path, check in checks:
        if not path:
            continue
        try:
            if args.manifest:
                check_manifest(path, args.manifest)
            problems = check(path)
        except InputError as exc:
            problems = [str(exc)]
        if problems:
            failed = True
            print(f"{label}: FAIL {path}")
            for problem in problems:
                print(f"  - {problem}")
        else:
            print(f"{label}: OK   {path}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
