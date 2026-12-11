# SPDX-License-Identifier: GPL-2.0-only
"""Offline self-test for the verification gate.  Not shipped with the module.

Builds synthetic stock files (correct ELF headers, correct prologue words at the
25 hook addresses), then exercises check_inputs / make_manifest / patch_hal.
"""
import json
import os
import shutil
import struct
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
TOOLS = os.path.join(REPO, "tools")
PY = sys.executable

sys.path.insert(0, TOOLS)
from inputs import BRANCHES, HAL_SITES, HOOKS  # noqa: E402

PACIASP = 0xD503233F
STR_X30 = 0xF800865E
BCOND = 0x54000001

failures = []


def elf_header(machine=183):
    ident = b"\x7fELF" + bytes([2, 1, 1, 0]) + bytes(8)
    header = ident + struct.pack("<HHI", 2, machine, 1)
    return header + bytes(64 - len(header))


def make_jni(path, good=True):
    size = 0xA00000
    data = bytearray(size)
    data[0:64] = elf_header()
    for addr in HOOKS.values():
        struct.pack_into("<I", data, addr, PACIASP if good else 0xDEADBEEF)
        struct.pack_into("<I", data, addr + 4, STR_X30)
    for addr in BRANCHES:
        struct.pack_into("<I", data, addr, BCOND if good else 0xDEADBEEF)
    struct.pack_into("<I", data, 0x9598F4, BCOND if good else 0xDEADBEEF)
    with open(path, "wb") as handle:
        handle.write(data)


def make_hal(path, patched=False):
    data = bytearray(0x20000)
    data[0:64] = elf_header()
    for off, (stock, new) in HAL_SITES.items():
        data[off:off + len(stock)] = new if patched else stock
    with open(path, "wb") as handle:
        handle.write(data)


def make_apk(path):
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("classes.dex", b"dex\n035\x00")
        archive.writestr("AndroidManifest.xml", b"\x03\x00")


def run(*args):
    proc = subprocess.run([PY, *args], capture_output=True, text=True)
    return proc.returncode, proc.stdout + proc.stderr


def check(name, condition, detail=""):
    print(("PASS " if condition else "FAIL ") + name)
    if not condition:
        failures.append(name)
        if detail:
            print("  " + detail.replace("\n", "\n  "))


def main():
    work = os.path.join(HERE, "work")
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    jni, hal, apk = (os.path.join(work, n) for n in
                     ("libbluetooth_jni.so",
                      "libsehbluetooth_audio_session_aidl.so", "Bluetooth.apk"))
    make_jni(jni)
    make_hal(hal)
    make_apk(apk)

    rc, out = run(os.path.join(TOOLS, "check_inputs.py"),
                  "--jni", jni, "--hal", hal, "--apk", apk)
    check("good inputs pass", rc == 0, out)

    rc, out = run(os.path.join(TOOLS, "make_manifest.py"), work)
    manifest = os.path.join(work, "manifest.json")
    ok = rc == 0 and os.path.isfile(manifest)
    check("manifest generated", ok, out)
    if ok:
        data = json.load(open(manifest))
        check("manifest lists three files", len(data["files"]) == 3, str(data))

    rc, out = run(os.path.join(TOOLS, "check_inputs.py"),
                  "--jni", jni, "--hal", hal, "--apk", apk,
                  "--manifest", manifest)
    check("manifest match passes", rc == 0, out)

    make_jni(jni, good=False)
    rc, out = run(os.path.join(TOOLS, "check_inputs.py"), "--jni", jni)
    check("bad prologues rejected", rc != 0 and "prologue" in out, out)
    rc, out = run(os.path.join(TOOLS, "check_inputs.py"), "--jni", jni,
                  "--manifest", manifest)
    check("hash mismatch rejected", rc != 0 and "sha256" in out, out)

    rc, out = run(os.path.join(TOOLS, "build_payload.py"), "--src", work,
                  "--jni", jni, "--ndk", "clang++", "--out",
                  os.path.join(work, "payload.elf"))
    check("build refuses bad jni", rc != 0 and "mismatch" in out, out)

    make_jni(jni)
    out_hal = os.path.join(work, "libseh-patched.so")
    rc, out = run(os.path.join(TOOLS, "patch_hal.py"), hal, out_hal,
                  "--manifest", manifest)
    check("patch_hal applies", rc == 0, out)
    if os.path.isfile(out_hal):
        blob = open(out_hal, "rb").read()
        good = all(blob[off:off + len(new)] == new
                   for off, (_s, new) in HAL_SITES.items())
        check("patched bytes written", good)
        rc, out = run(os.path.join(TOOLS, "check_inputs.py"), "--hal", out_hal)
        check("patched HAL accepted by check_inputs", rc == 0, out)
        rc, out = run(os.path.join(TOOLS, "patch_hal.py"), out_hal,
                      os.path.join(work, "again.so"))
        check("patch_hal is idempotent", rc == 0 and "already patched" in out, out)

    make_jni(jni)
    bad_hal = os.path.join(work, "bad-hal.so")
    blob = bytearray(open(hal, "rb").read())
    blob[0x19258] ^= 0xFF
    open(bad_hal, "wb").write(blob)
    rc, out = run(os.path.join(TOOLS, "patch_hal.py"), bad_hal,
                  os.path.join(work, "never.so"))
    check("patch_hal rejects unknown HAL", rc != 0 and "error" in out, out)
    rc, out = run(os.path.join(TOOLS, "check_inputs.py"), "--hal", bad_hal)
    check("check_inputs rejects unknown HAL", rc != 0, out)

    vendored = os.path.join(REPO, "payload", "src", "backends", "samsung_dzif")
    wanted = {
        "aptx_ll_native.cpp": ("0xe5fc00", "0x651d68"),
        "coexist.cpp": ("0x97494c", "0x974e70", "0xe5fc00"),
        "ui.cpp": ("0xea9890", "0xea96c0"),
    }
    stale = ("0xe62580", "0x977290", "0xeae890")
    ok, detail = True, ""
    for name, needles in wanted.items():
        text = open(os.path.join(vendored, name), encoding="utf-8").read()
        for needle in needles:
            if needle not in text:
                ok, detail = False, f"{name}: missing {needle}"
        for needle in stale:
            if needle in text:
                ok, detail = False, f"{name}: stale {needle}"
    check("vendored payload sources patched", ok, detail)

    pay = os.path.join(work, "payloads")
    os.makedirs(pay, exist_ok=True)
    shutil.copyfile(jni, os.path.join(pay, "libjni.so"))
    shutil.copyfile(apk, os.path.join(pay, "Bluetooth.apk"))
    shutil.copyfile(out_hal, os.path.join(pay, "libseh.so"))
    modzip = os.path.join(work, "module.zip")
    rc, out = run(os.path.join(TOOLS, "package_module.py"),
                  "--payload-dir", pay, "--out", modzip)
    check("module zip builds", rc == 0 and os.path.isfile(modzip), out)
    if os.path.isfile(modzip):
        with zipfile.ZipFile(modzip) as archive:
            names = set(archive.namelist())
        check("zip root is module contents",
              "module.prop" in names and "apply.sh" in names
              and not any(n.startswith("module/") for n in names))
        check("zip carries the three payloads",
              {"payload/libjni.so", "payload/Bluetooth.apk",
               "payload/libseh.so"} <= names)

    empty = os.path.join(work, "empty")
    os.makedirs(empty, exist_ok=True)
    rc, out = run(os.path.join(TOOLS, "package_module.py"),
                  "--payload-dir", empty, "--out", os.path.join(work, "never.zip"))
    check("package refuses without payloads", rc != 0 and "missing payloads" in out, out)

    print()
    if failures:
        print(f"{len(failures)} FAILED: {', '.join(failures)}")
        return 1
    print("all checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
