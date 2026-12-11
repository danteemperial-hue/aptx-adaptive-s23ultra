# SPDX-License-Identifier: GPL-2.0-only
"""Shared offsets and stock-input verification for the S23 Ultra port.

Every script that reads or writes a vendor library imports this module, so the
hook table exists in exactly one place and every script applies the same gate.

The gate is deliberately strict: patching the wrong firmware silently produces a
library that crashes Bluetooth, so a mismatch must stop the build before any
byte is written.  `--force` exists for people who are actively porting the
method to a new build and know what they are doing.
"""
from __future__ import annotations

import hashlib
import json
import os

# S23 (S918BXXUAGZIF / CP2A.260605.016) hook addresses, see docs/METHOD.md.
HOOKS = {
    "prs_cfg": 0x9B7CA0, "bld_cfg": 0x9B74A8, "to_hal": 0x8709A8,
    "enabled": 0x8720A0, "specific": 0x957604, "vendor": 0x9E7488,
    "new_type": 0x3F88E4, "supported": 0x3F2DE4, "prepare": 0x3F48C4,
    "callback": 0x3F5228, "user": 0x9579EC, "factory": 0x95732C,
    "supported_ss": 0x9598B8, "source_index": 0x95A088, "init_codec": 0x95D8D0,
    "vendor_source_index": 0x96E5F8, "provider_index": 0x7FCF9C,
    "type_eq": 0x958384, "equal": 0x957BDC, "vendor_type_eq": 0x96DFA0,
    "hd_type_eq": 0x973B18, "hd_equal": 0x973C28, "ll_selectable": 0x647F14,
    "ll_sep_index": 0x650778, "ll_msg_send": 0x9B5CB8,
}

# In-place patches that are not hook sites (see docs/METHOD.md, "Extra patches").
EXTRA = {
    # nop the "Disable APTX HD" branch
    0x9598F4: bytes.fromhex("1f2003d5"),
    # LL source slot 9 init: cmp w23,#0xa
    0x95BD90: bytes.fromhex("ff2a0071"),
}

# Conditional branches that get retargeted, so the private Adaptive codec index
# reaches the aptX converter.  The patcher keeps the original B.cond condition
# (the stock instruction is `b.ne`) and only rewrites the offset.
BRANCHES = {
    0x8536A8: 0x853430,  # setup_codec: private codec 5 -> aptX path
    0x646638: 0x646724,  # offload builder: same routing
}

# Accepted prologues for a hook site: the trampoline copies the first two
# instructions, and the site itself gets `bti c; b <payload>`.
PACIASP = 0xD503233F
BTI_C = 0xD503245F
STOLEN_PROLOGUES = (PACIASP, BTI_C)

EM_AARCH64 = 183

MANIFEST_FILES = (
    "libbluetooth_jni.so",
    "libsehbluetooth_audio_session_aidl.so",
    "Bluetooth.apk",
)


class InputError(RuntimeError):
    """A stock input does not match the firmware this port targets."""


def sha256_file(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_manifest(path: str) -> dict:
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except OSError as exc:
        raise InputError(f"cannot read manifest {path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise InputError(f"manifest {path} is not valid JSON: {exc}") from exc
    if not isinstance(data.get("files"), dict):
        raise InputError(f"manifest {path} has no 'files' object")
    return data


def check_manifest(path: str, manifest_path: str) -> None:
    """Verify one stock file against inputs/manifest.json."""
    manifest = load_manifest(manifest_path)
    name = os.path.basename(path)
    expected = manifest["files"].get(name)
    if not expected:
        raise InputError(
            f"{name} is not listed in {manifest_path}; regenerate the manifest "
            f"with tools/make_manifest.py")
    actual = sha256_file(path)
    if actual != expected:
        raise InputError(
            f"{name}: sha256 {actual} does not match the manifest "
            f"({expected}) for {manifest.get('device', 'unknown device')} / "
            f"{manifest.get('firmware', 'unknown firmware')}")


def _word(data: bytes, offset: int, what: str) -> int:
    if offset < 0 or offset + 4 > len(data):
        raise InputError(f"{what}: offset 0x{offset:x} is outside the file")
    return int.from_bytes(data[offset:offset + 4], "little")


def is_bcond(word: int) -> bool:
    return (word & 0xFF000010) == 0x54000000


def is_branch(word: int) -> bool:
    """B, B.cond, CBZ/CBNZ or TBZ/TBNZ."""
    return ((word & 0x7C000000) == 0x14000000
            or (word & 0xFF000010) == 0x54000000
            or (word & 0x7E000000) == 0x34000000
            or (word & 0x7E000000) == 0x36000000)


def describe_elf(data: bytes) -> None:
    if len(data) < 64 or data[:4] != b"\x7fELF":
        raise InputError("not an ELF file")
    if data[4] != 2:
        raise InputError("not a 64-bit ELF file")
    if data[5] != 1:
        raise InputError("not a little-endian ELF file")
    machine = int.from_bytes(data[18:20], "little")
    if machine != EM_AARCH64:
        raise InputError(f"ELF machine {machine} is not AArch64")


def jni_problems(path: str) -> list[str]:
    """Return every reason why `path` is not the expected stock library."""
    with open(path, "rb") as handle:
        data = handle.read()
    describe_elf(data)
    problems = []
    for name, addr in HOOKS.items():
        word = _word(data, addr, name)
        if word not in STOLEN_PROLOGUES:
            problems.append(
                f"hook {name} @0x{addr:x}: prologue {word:#010x} is neither "
                f"paciasp nor `bti c`")
    for addr, target in BRANCHES.items():
        word = _word(data, addr, f"branch 0x{addr:x}")
        if not is_bcond(word):
            problems.append(
                f"branch site 0x{addr:x} -> 0x{target:x}: {word:#010x} is not "
                f"a B.cond")
    hd_site = 0x9598F4
    if not is_branch(_word(data, hd_site, "HD disable site")):
        problems.append(
            f"HD disable site 0x{hd_site:x}: instruction is not a branch")
    return problems


# Seh HAL: (stock bytes, patched bytes) for every site, see docs/METHOD.md §3.
HAL_SITES = {
    0x7DC8: (b"\x0b", b"\x18"),
    0x19080: (bytes.fromhex("89008052"), bytes.fromhex("29018052")),
    0x19258: (bytes.fromhex("e8cb42b9"), bytes.fromhex("88008052")),
}


def hal_problems(path: str) -> list[str]:
    with open(path, "rb") as handle:
        data = handle.read()
    describe_elf(data)
    problems = []
    for off, (stock, patched) in HAL_SITES.items():
        current = data[off:off + len(stock)]
        if current == stock or current == patched:
            continue
        problems.append(
            f"HAL 0x{off:x}: expected {stock.hex()} (stock) or {patched.hex()} "
            f"(patched), found {current.hex()}")
    return problems


def apk_problems(path: str) -> list[str]:
    import zipfile

    problems = []
    try:
        with zipfile.ZipFile(path) as archive:
            names = set(archive.namelist())
    except (OSError, zipfile.BadZipFile) as exc:
        return [f"not a readable APK/ZIP: {exc}"]
    for required in ("classes.dex", "AndroidManifest.xml"):
        if required not in names:
            problems.append(f"APK is missing {required}")
    return problems


def require_jni(path: str, manifest: str | None = None, force: bool = False) -> None:
    """Gate a stock libbluetooth_jni.so before it is read or patched."""
    if manifest:
        check_manifest(path, manifest)
    problems = jni_problems(path)
    if not problems:
        return
    report = "\n  ".join(problems)
    hint = ("\nThis does not look like S918BXXUAGZIF. Offsets differ per build; "
            "see docs/METHOD.md, section 'Porting'. Use --force only while "
            "actively porting and verifying new addresses.")
    if force:
        print(f"warning: --force, ignoring {len(problems)} mismatch(es):\n  {report}")
        return
    raise InputError(f"{path}: {len(problems)} mismatch(es):\n  {report}{hint}")
