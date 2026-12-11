#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Build the ported aptX Adaptive payload for the S23 Ultra.

The payload sources are vendored in ``payload/src`` (GPL-2.0-only, Shizuka at
commit c7d0cd9cf30337fb80f6532920197a61dc9a3357 with
``patches/port-vs-shizuka.diff`` already applied), so no clone is needed.

Prerequisites:
  * Android NDK 26.1.10909125 (clang++)
  * the stock libbluetooth_jni.so from your device (for trampolines)

Example:
  python build_payload.py \
      --jni inputs/libbluetooth_jni.so --manifest inputs/manifest.json \
      --ndk "$ANDROID_NDK/toolchains/llvm/prebuilt/windows-x86_64/bin/clang++.exe" \
      --out build/payload.elf
"""
import argparse
import os
import subprocess
import sys

from inputs import HOOKS, require_jni

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_SRC = os.path.join(HERE, "..", "payload", "src")

SOURCES = [
    ("backends/samsung_dzif/payload.cpp", True),
    ("backends/samsung_dzif/ui.cpp", True),
    ("backends/samsung_dzif/coexist.cpp", True),
    ("protocol.cpp", False),
    ("aptx_ll.cpp", False),
    ("aptx_ll_backend.cpp", False),
    ("backends/samsung_dzif/aptx_ll_native.cpp", True),
    ("backends/samsung_dzif/aptx_ll_switch.cpp", True),
    ("backends/samsung_dzif/layout.cpp", True),
]


def make_trampolines(jni_path: str, out_path: str) -> None:
    with open(jni_path, "rb") as handle:
        data = handle.read()
    lines = [".section .text.anchor,\"ax\",@progbits",
             ".global s25_anchor", ".hidden s25_anchor", "s25_anchor:",
             " bti c", " ret", ".text"]
    for name, addr in HOOKS.items():
        if addr + 8 > len(data):
            raise SystemExit(f"{name}: hook 0x{addr:x} is outside {jni_path}")
        first = int.from_bytes(data[addr:addr + 4], "little")
        second = int.from_bytes(data[addr + 4:addr + 8], "little")
        lines += [f".global tramp_{name}", f".hidden tramp_{name}",
                  f"tramp_{name}:", " bti c",
                  f" .inst 0x{first:08x}", f" .inst 0x{second:08x}",
                  " b 0"]
    with open(out_path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=DEFAULT_SRC,
                    help="payload sources (default: the vendored payload/src)")
    ap.add_argument("--jni", required=True, help="stock libbluetooth_jni.so")
    ap.add_argument("--ndk", required=True, help="path to NDK clang++")
    ap.add_argument("--out", required=True, help="output payload.elf")
    ap.add_argument("--manifest", help="inputs/manifest.json with pinned hashes")
    ap.add_argument("--force", action="store_true",
                    help="continue even if the stock library looks wrong")
    args = ap.parse_args()

    src = os.path.abspath(args.src)
    out = os.path.abspath(args.out)
    build = os.path.dirname(out)
    os.makedirs(build, exist_ok=True)

    require_jni(args.jni, args.manifest, args.force)

    missing = [rel for rel, _ in SOURCES
               if not os.path.isfile(os.path.join(src, rel))]
    missing += [n for n in ("backends/samsung_dzif/payload.ld",)
                if not os.path.isfile(os.path.join(src, n))]
    if missing:
        raise SystemExit(f"payload sources are incomplete in {src}: "
                         f"{', '.join(missing)}")

    tramp = os.path.join(build, "tramp.S")
    make_trampolines(args.jni, tramp)

    cmd = [args.ndk, "--target=aarch64-linux-android34", "-std=c++17",
           "-I" + src, "-O2", "-ffreestanding", "-fno-builtin",
           "-fno-exceptions", "-fno-rtti", "-fno-stack-protector",
           "-fno-unwind-tables", "-fno-asynchronous-unwind-tables",
           "-fvisibility=hidden", "-fPIC", "-mbranch-protection=standard",
           "-mno-outline-atomics", "-nostdlib",
           "-DS25_MALLOC_GOT=0xea15e0", "-DS25_RATE=1", "-DS25_MODE=1",
           "-DS25_R2=2"]
    for rel, _backend in SOURCES:
        cmd.append(os.path.join(src, rel))
    cmd += [tramp,
            "-Wl,-T," + os.path.join(src, "backends/samsung_dzif/payload.ld"),
            "-Wl,-e,s25_anchor", "-Wl,--no-undefined", "-Wl,-Bsymbolic",
            "-Wl,--build-id=none", "-Wl,-z,max-page-size=16384",
            "-o", out]
    subprocess.run(cmd, check=True)
    print("payload:", out, os.path.getsize(out), "bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
