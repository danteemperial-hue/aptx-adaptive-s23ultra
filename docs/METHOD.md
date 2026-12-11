# Method

All addresses are virtual addresses in the **stock firmware**
`S918BXXUAGZIF / CP2A.260605.016`. Verify them on your own build before use.

The hook table, the extra patches and the `--force` gate live in exactly one
place, `tools/inputs.py`; this document explains what they do.

## 0. Why it is disabled on stock S23

- `A2dpCodecs::isSupportedCodecSs` returns false for codec index 3 (aptX HD)
  via a hardcoded branch ("Disable APTX HD").
- There is no A2DP Adaptive codec implementation in `libbluetooth_jni.so`.
- The Seh audio HAL rejects codec type 9 (APTX_ADAPTIVE) in its validator and
  does not advertise it in capabilities.
- The Java Bluetooth app's offload codec list has no `aptx_adaptive` token.

## 1. libbluetooth_jni.so

### Input gate

Before any byte is read or written, `tools/inputs.py` checks the library:

- the file is a 64-bit little-endian AArch64 ELF;
- every one of the 25 hook sites starts with `paciasp` (`0xd503233f`) or
  `bti c` (`0xd503245f`) — the only prologues the trampoline can copy;
- each branch site (`0x8536A8`, `0x646638`) is a real `B.cond`;
- the "Disable APTX HD" site (`0x9598F4`) is a branch;
- optionally, the SHA-256 matches `inputs/manifest.json`.

Any mismatch aborts the build. `--force` downgrades the gate to a warning; use
it only while porting and re-verifying offsets.

### Region deltas (S25 Shizuka → S23)

| Region | Delta |
|---|---|
| `0x3F2xxx…0x3F8xxx` A2DP-JNI | `0x3000` |
| `0x64xxxx…0x65xxxx` bta_av_co | `0x3000` |
| `0x7Fxxxx` provider | `0x3120` |
| `0x85xxxx…0x874xxx` setup_codec | `0x2DB0` |
| `0x95xxxx…0x9Bxxxx` codec-config/avdt | `0x2944` |
| `.data` | `0x5000` |

The trampoline builder requires the first 8 bytes at every hook to be
`paciasp; str x30,[x18],#8` (`3f2303d5 5e8600f8`) or `bti c; adrp`.

### 25 hooks (S23 addresses)

```
prs_cfg 0x9B7CA0        bld_cfg 0x9B74A8        to_hal 0x8709A8
enabled 0x8720A0        specific 0x957604       vendor 0x9E7488
new_type 0x3F88E4       supported 0x3F2DE4      prepare 0x3F48C4
callback 0x3F5228       user 0x9579EC           factory 0x95732C
supported_ss 0x9598B8   source_index 0x95A088   init_codec 0x95D8D0
vendor_source_index 0x96E5F8  provider_index 0x7FCF9C  type_eq 0x958384
equal 0x957BDC          vendor_type_eq 0x96DFA0 hd_type_eq 0x973B18
hd_equal 0x973C28       ll_selectable 0x647F14  ll_sep_index 0x650778
ll_msg_send 0x9B5CB8
```

Each hook is replaced by `bti c; b <payload s25_* symbol>`; the payload
trampoline executes the stolen first 8 bytes and branches back to `hook+8`.

### Extra patches

| Address | Bytes | Target | Meaning |
|---|---|---|---|
| `0x8536A8` | `41ecff54` (`b.ne 0x853430`) | `0x853430` | route private codec 5 to the aptX path in `setup_codec`; without it: `Unknown codec_type=5`, HAL gets zeros, START fails with status 18 |
| `0x646638` | `61070054` (`b.ne 0x646724`) | `0x646724` | same routing in the offload builder |
| `0x9598F4` | `1f2003d5` (`nop`) | — | NOP the "Disable APTX HD" branch |
| `0x95BD90` | `ff2a0071` (`cmp w23,#0xa`) | — | LL source slot 9 init |

The branch patches keep the condition code of the stock instruction and only
rewrite the offset (`inject_payload.py` reads it back before patching), so the
documented bytes are what a `b.ne` site produces.

The payload is linked at `0x2000000`; `base() = &s25_anchor - 0x2000000`.
Constants used by the payload on S23:

```
malloc GOT 0xEA15E0   free GOT 0xEA1568
codec table 0xEA96C0  JNI meta 0xEA9890
setCodecConfig 0x97494C  setPeerCodecCapabilities 0x974E70  HD ctor 0x97487C
osi_property_get 0xDF2544  operator new 0xE5FC00
FindPeer 0x651D68  peer cache 0xF0F368
```

## 2. Bluetooth.apk

`com.android.bluetooth.a2dp.A2dpCodecConfig.assignOffloadCodecConfigPriorities()`
is extended:

- array size `0x9` → `0xa`,
- new entry for `aptx_adaptive`, built with
  `setExtendedCodecType(new BluetoothCodecType(7, 0xad00d7ff, "aptX Adaptive"))`
  (plain `setCodecType(7)` returns null → INVALID).

See `tools/patch_apk.md` for the exact smali and dex-rebuild pitfalls.

## 3. Seh HAL (libsehbluetooth_audio_session_aidl.so)

Applied on the host by `tools/patch_hal.py`, which checks the stock bytes first
and refuses to write anything if they do not match. `apply.sh` re-checks the
three patched bytes before mounting, so a wrong payload never reaches audioserver.

| Address | Patch | Meaning |
|---|---|---|
| `0x7DC8` | `0x0b → 0x18` | validator jump-table entry for codec type 9 now goes to the aptX validator instead of `return false` |
| `0x19080` | `mov w9,#4 → mov w9,#9` (`89 00 80 52` → `29 01 80 52`) | HD capability slot is re-typed as APTX_ADAPTIVE |
| `0x19258` | `ldr w8,[sp,#0x2c8] → mov w8,#4` (`e8 cb 42 b9` → `88 00 80 52`) | variant tag forced to `SehAptxAdaptiveCapabilities` |

## 4. Properties

```
persist.bluetooth.samsung.a2dp_offload.cap=sbc-aac-aptx-aptx_hd-aptx_adaptive-ssc
bluetooth.a2dp.source.aptx_adaptive_priority.config=5002
bluetooth.a2dp.source.aptx_hd_priority.config=4001
persist.vendor.qcom.bluetooth.aptxadaptiver2_1_support=true
persist.bluetooth.a2dp_offload.disabled=false
```

`apply.sh` captures the stock values of the three `persist.*` properties on the
first run into `/data/adb/aptxultimate/stock.env`; `rollback.sh` restores them.
A reboot alone does **not** restore them.

## 5. Verification

```
adb shell dumpsys bluetooth_manager | grep -m1 mCodecConfig:
adb shell dumpsys bluetooth_manager | grep -A10 codecConfigOffloading
adb shell logcat -d | grep -E "a2dp_get_selected|offload start failed|a2dp stream started successfully"
```

Expected: Adaptive in both lists, no `Unknown codec_type=5`, no
`offload start failed`.

## Porting to another build

1. Pull stock `libbluetooth_jni.so`, `libseh…so`, `Bluetooth.apk`.
2. Run `python tools/check_inputs.py --jni … --hal … --apk …`; expect it to
   fail with the sites that differ. `--force` lets the build continue so you can
   compare.
3. Locate each hook by the prologue marker and the Shizuka semantic names;
   recompute deltas per region (they are not constant).
4. Re-establish the payload constants (GOT slots, tables, constructors).
5. Re-run the same verification pipeline and add the new hashes to
   `inputs/manifest.json` only after the port works.
