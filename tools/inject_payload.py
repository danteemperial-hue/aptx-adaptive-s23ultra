#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Inject the ported payload and patches into libbluetooth_jni.so.

The stock library is verified first (manifest hash, hook prologues, branch
sites).  A mismatch aborts before a single byte is written; `--force` skips the
gate while porting a new build.

Example:
  python inject_payload.py \
      --jni inputs/libbluetooth_jni.so --payload build/payload.elf \
      --manifest inputs/manifest.json --out build/libbluetooth_jni-patched.so
"""
import argparse
import io
import struct

from elftools.elf.elffile import ELFFile

from inputs import BRANCHES, EXTRA, HOOKS, require_jni

ANCHOR = 0x2000000


def branch(src: int, dst: int) -> bytes:
    d = dst - src
    assert d % 4 == 0, (hex(src), hex(dst))
    assert -(1 << 27) <= d < (1 << 27), f"branch out of range: {hex(src)} -> {hex(dst)}"
    return struct.pack("<I", 0x14000000 | ((d >> 2) & 0x3FFFFFF))


def bcond(src: int, dst: int, cond: int) -> bytes:
    """Retarget a B.cond, keeping its condition code."""
    d = dst - src
    assert d % 4 == 0, (hex(src), hex(dst))
    assert -(1 << 20) <= d < (1 << 20), f"b.cond out of range: {hex(src)} -> {hex(dst)}"
    return struct.pack("<I", 0x54000000 | (((d >> 2) & 0x7FFFF) << 5) | cond)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--jni", required=True)
    ap.add_argument("--payload", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--manifest", help="inputs/manifest.json with pinned hashes")
    ap.add_argument("--force", action="store_true",
                    help="continue even if the stock library looks wrong")
    args = ap.parse_args()

    require_jni(args.jni, args.manifest, args.force)

    praw = bytearray(open(args.payload, "rb").read())
    pelf = ELFFile(io.BytesIO(bytes(praw)))
    syms = {s.name: s["st_value"]
            for s in pelf.get_section_by_name(".symtab").iter_symbols()}
    if syms.get("s25_anchor") != ANCHOR:
        raise SystemExit(
            f"payload is linked at {syms.get('s25_anchor', -1):#x}, expected "
            f"{ANCHOR:#x}; the payload constants assume {ANCHOR:#x}")
    segments = []
    for seg in pelf.iter_segments():
        if seg["p_type"] == "PT_LOAD" and seg["p_memsz"]:
            h = dict(seg.header)
            segments.append((h, bytes(praw[h["p_offset"]:
                                          h["p_offset"] + h["p_filesz"]])))

    def va2off(va: int) -> int:
        for h, data in segments:
            if h["p_vaddr"] <= va < h["p_vaddr"] + len(data):
                return h["p_offset"] + (va - h["p_vaddr"])
        raise RuntimeError(f"{va:#x} is not file-backed")

    stock = bytearray(open(args.jni, "rb").read())

    for name, addr in HOOKS.items():
        symbol = "s25_" + name
        if symbol not in syms:
            raise SystemExit(f"payload is missing symbol {symbol}")
        if "tramp_" + name not in syms:
            raise SystemExit(f"payload is missing symbol tramp_{name}")
        tramp = syms["tramp_" + name]
        bva = tramp + 12
        off = va2off(bva)
        praw[off:off + 4] = branch(bva, addr + 8)   # branch back to hook+8
        first = int.from_bytes(stock[addr:addr + 4], "little")
        second = int.from_bytes(stock[addr + 4:addr + 8], "little")
        if first == 0xD503245F and (second & 0x9F000000) == 0x90000000:
            # BTI + ADRP: recompute the copied ADRP for the trampoline address
            imm = ((second >> 29) & 3) | (((second >> 5) & 0x7FFFF) << 2)
            if imm & (1 << 20):
                imm -= 1 << 21
            target = ((addr + 4) & ~0xFFF) + (imm << 12)
            delta = (target - ((bva - 4) & ~0xFFF)) >> 12
            di = delta & 0x1FFFFF
            word = (second & 0x9F00001F) | ((di & 3) << 29) | \
                   (((di >> 2) & 0x7FFFF) << 5)
            oa = va2off(bva - 4)
            praw[oa:oa + 4] = struct.pack("<I", word)
        stock[addr:addr + 4] = b"\x5f\x24\x03\xd5"        # bti c
        stock[addr + 4:addr + 8] = branch(addr + 4, syms[symbol])

    for addr, data in EXTRA.items():
        stock[addr:addr + len(data)] = data

    for addr, target in BRANCHES.items():
        cond = int.from_bytes(stock[addr:addr + 4], "little") & 0xF
        stock[addr:addr + 4] = bcond(addr, target, cond)

    # refresh payload segment images after trampoline patching
    segments = [(h, bytes(praw[h["p_offset"]:h["p_offset"] + len(d)]))
                for h, d in segments]

    # append metadata + payload segments, rewrite program headers
    old = ELFFile(io.BytesIO(bytes(open(args.jni, "rb").read())))
    old_segments = [dict(x.header) for x in old.iter_segments()]
    count = len(old_segments) + 1 + len(segments)
    table_size = count * 56
    assert table_size <= 0x4000, "program header table does not fit the meta page"
    meta_va = 0x1FF0000
    meta_off = (len(stock) + 0x3FFF) & ~0x3FFF
    stock.extend(bytes(meta_off - len(stock)))
    stock.extend(bytes(0x4000))
    meta = {"p_type": 1, "p_flags": 4, "p_offset": meta_off,
            "p_vaddr": meta_va, "p_paddr": meta_va,
            "p_filesz": table_size, "p_memsz": table_size, "p_align": 0x4000}
    extra_segs = []
    for h, data in segments:
        off = (len(stock) + 0x3FFF) & ~0x3FFF
        stock.extend(bytes(off - len(stock)))
        stock.extend(data)
        extra_segs.append({"p_type": 1, "p_flags": h["p_flags"],
                           "p_offset": off, "p_vaddr": h["p_vaddr"],
                           "p_paddr": h["p_vaddr"], "p_filesz": len(data),
                           "p_memsz": h["p_memsz"], "p_align": 0x4000})
    ph = {"PT_NULL": 0, "PT_LOAD": 1, "PT_DYNAMIC": 2, "PT_INTERP": 3,
          "PT_NOTE": 4, "PT_SHLIB": 5, "PT_PHDR": 6, "PT_TLS": 7,
          "PT_GNU_EH_FRAME": 0x6474E550, "PT_GNU_STACK": 0x6474E551,
          "PT_GNU_RELRO": 0x6474E552, "PT_GNU_PROPERTY": 0x6474E553,
          "PT_AARCH64_MEMTAG_MTE": 0x70000002}
    headers = []
    for h in old_segments:
        h["p_type"] = ph.get(h["p_type"], h["p_type"])
        if h["p_type"] == 6:
            h.update(p_offset=meta_off, p_vaddr=meta_va, p_paddr=meta_va,
                     p_filesz=table_size, p_memsz=table_size)
        headers.append(h)
    headers += [meta] + extra_segs
    table = b"".join(
        struct.pack("<IIQQQQQQ", *[h[k] for k in
                    ("p_type", "p_flags", "p_offset", "p_vaddr",
                     "p_paddr", "p_filesz", "p_memsz", "p_align")])
        for h in headers)
    stock[meta_off:meta_off + len(table)] = table
    struct.pack_into("<Q", stock, 0x20, meta_off)
    struct.pack_into("<H", stock, 0x38, count)

    open(args.out, "wb").write(stock)
    print("patched:", args.out, len(stock), "bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
