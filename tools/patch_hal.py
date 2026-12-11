#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Apply the three Seh audio HAL patches to a stock library copy.

Usage:  python patch_hal.py <stock libseh...so> <output.so> [--manifest ...]

Patches (see docs/METHOD.md):
  0x7DC8  0x0b -> 0x18        validator jump table: codec type 9 -> aptx validator
  0x19080 mov w9,#4 -> #9     HD capability slot re-typed as APTX_ADAPTIVE
  0x19258 ldr w8,[sp,#0x2c8] -> mov w8,#4   variant tag AptxAdaptive

Every site is checked before anything is written; a file that matches neither
the stock nor the patched bytes is rejected.
"""
import argparse
import sys

from inputs import HAL_SITES, check_manifest, describe_elf


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("src", help="stock libsehbluetooth_audio_session_aidl.so")
    ap.add_argument("dst", help="output file")
    ap.add_argument("--manifest", help="inputs/manifest.json with pinned hashes")
    ap.add_argument("--force", action="store_true",
                    help="apply even if the input looks wrong")
    args = ap.parse_args()

    if args.manifest:
        check_manifest(args.src, args.manifest)
    data = bytearray(open(args.src, "rb").read())
    describe_elf(bytes(data))

    problems, pending = [], []
    for off, (stock, patched) in HAL_SITES.items():
        current = bytes(data[off:off + len(stock)])
        if current == patched:
            print(f"0x{off:x}: already patched")
        elif current == stock:
            pending.append((off, stock, patched))
        else:
            problems.append(
                f"0x{off:x}: expected {stock.hex()} or {patched.hex()}, "
                f"found {current.hex()}")
    if problems:
        for problem in problems:
            print(f"error: {problem}", file=sys.stderr)
        if not args.force:
            print("nothing written; wrong firmware? see docs/METHOD.md",
                  file=sys.stderr)
            return 1
        print("warning: --force, writing anyway", file=sys.stderr)

    for off, stock, patched in pending:
        data[off:off + len(patched)] = patched
        print(f"0x{off:x}: {stock.hex()} -> {patched.hex()}")

    with open(args.dst, "wb") as handle:
        handle.write(data)
    print("written", args.dst)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
