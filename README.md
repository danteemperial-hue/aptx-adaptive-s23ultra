# aptX Adaptive on Galaxy S23 Ultra — research port

> **Single build, no support. Read this first.**
> Verified only on **SM-S918B / S918BXXUAGZIF / CP2A.260605.016** with a
> temporary root (DFRoot + KernelSU). Any other model or firmware is
> unsupported: `tools/check_inputs.py` fails on it, and you should not force it.
> This is a lab notebook, not a product — an OTA moves the offsets, nothing
> survives a reboot, and no ready-to-flash module is published.

This repository documents and scripts a research port of the
[Shizuka](https://github.com/EmilyTsum/Shizuka) approach (originally for
Galaxy S25 / SM-S931Z) to the Galaxy S23 Ultra. Samsung ships S23 firmware
without aptX HD/Adaptive exposed to the Bluetooth stack, although the
controller and DSP can encode them.

**No proprietary files are distributed here.** You must extract the stock
libraries and APK from your own device. The scripts only transform them.

## What works

- `mCodecConfig: {codecName:aptX Adaptive, mCodecType:7, 48000 Hz, 24 bit, stereo}`
- Verified with B&W Px7 S2 and Sennheiser Momentum True Wireless 4.
- aptX HD also becomes selectable (software path), aptX LL entry is exposed.

## What does not

- **aptX Lossless**: controller QHS bits are unknown for this NVM layout.
  The stack-side attempt (Java codec type 12) is rejected by the native layer.
  See `docs/RESULTS.md`.
- Nothing survives a reboot: mounts are runtime-only and the module has no boot
  hook (root itself is temporary). `apply.sh` re-applies, `rollback.sh` undoes.
- Three `persist.*` properties are the exception to "reboot restores stock":
  they stay set until `rollback.sh` restores the values captured on first apply.

## How it works (four layers)

1. `libbluetooth_jni.so` — native payload port (25 hooks + 4 extra patches).
2. `Bluetooth.apk` — `aptx_adaptive` token added to the offload codec list.
3. `libsehbluetooth_audio_session_aidl.so` — Seh HAL validator/capability patches,
   applied on the host and verified again on the device before mounting.
4. Properties — offload capability string, priorities, Qualcomm R2.1 flag.

See [docs/METHOD.md](docs/METHOD.md) for addresses, deltas and patch bytes.

## Repository layout

```
docs/METHOD.md           technical method, offsets, patch bytes
docs/RESULTS.md          on-device evidence and failed attempts
docs/RECOVERY.md         recovery without ADB
docs/ANNOUNCE.md         draft posts for XDA / 4PDA
docs/FAQ.ru.md           Russian FAQ
inputs/                  stock files you extract (gitignored) + manifest.json
patches/port-vs-shizuka.diff   payload source changes vs Shizuka (GPL-2.0)
payload/src/             vendored, already patched payload sources (GPL-2.0)
tools/inputs.py          shared offsets and the stock-input gate
tools/check_inputs.py    verify stock files without modifying them
tools/make_manifest.py   pin SHA-256 of the files in inputs/
tools/build_payload.py   builds the ported payload (needs NDK 26)
tools/inject_payload.py  injects payload + patches into libbluetooth_jni.so
tools/patch_hal.py       applies the three Seh HAL patches
tools/package_module.py  builds and validates the installable module ZIP
tools/patch_apk.md       Bluetooth.apk patch recipe
module/                  KernelSU module: apply.sh, rollback.sh, action.sh, doctor.sh
tests/test_gate.py       offline test of the stock-input gate (no device needed)
```

## Requirements

- Galaxy S23 Ultra (SM-S918B) on the exact firmware above; other builds need
  their own offset verification (see `docs/METHOD.md`, "Porting"). Every tool
  refuses to patch a library whose hook prologues or branch sites do not match;
  `--force` overrides that while you are actively porting.
- Temporary root: DFRoot (Jailbreak/LKM) + KernelSU.
- Host: Python 3.10+, `pyelftools` (`pip install -r requirements.txt`), Android
  NDK 26.1.10909125, apktool 2.11+, smali 2.5.2 (`org.smali:smali`, `dexlib2`,
  `util`), JDK 17+.
- Stock inputs pulled from the device: `libbluetooth_jni.so`,
  `libsehbluetooth_audio_session_aidl.so`, `Bluetooth.apk`.

## Build

The payload sources are vendored in `payload/src` at Shizuka commit
`c7d0cd9cf30337fb80f6532920197a61dc9a3357` with the port diff applied, so the
build no longer fetches anything. `patches/port-vs-shizuka.diff` stays as
reviewable provenance.

1. Put the stock files into `inputs/` and pin them:

   ```sh
   python tools/make_manifest.py inputs/
   ```

2. Check them before building anything:

   ```sh
   python tools/check_inputs.py \
       --jni inputs/libbluetooth_jni.so \
       --hal inputs/libsehbluetooth_audio_session_aidl.so \
       --apk inputs/Bluetooth.apk --manifest inputs/manifest.json
   ```

3. Build the payload:

   ```sh
   python tools/build_payload.py --jni inputs/libbluetooth_jni.so \
       --manifest inputs/manifest.json \
       --ndk "$ANDROID_NDK/toolchains/llvm/prebuilt/<host>/bin/clang++" \
       --out build/payload.elf
   ```

4. Inject it:

   ```sh
   python tools/inject_payload.py --jni inputs/libbluetooth_jni.so \
       --payload build/payload.elf --manifest inputs/manifest.json \
       --out build/libbluetooth_jni.so
   ```

5. Build the patched APK following `tools/patch_apk.md`.

6. Patch the HAL:

   ```sh
   python tools/patch_hal.py inputs/libsehbluetooth_audio_session_aidl.so \
       build/libseh.so --manifest inputs/manifest.json
   ```

7. Put the three outputs into `module/payload/` as `libjni.so`,
   `Bluetooth.apk` and `libseh.so`, then build the module archive:

   ```sh
   python tools/package_module.py
   ```

   The result is `dist/AptX-Adaptive-S23-Ultra-<version>.zip` with
   `module.prop` at the archive root (what KernelSU expects). The packager
   refuses to build if a payload is missing or does not look right, and checks
   that the HAL really carries the three patches. `--template` produces a
   structure-only archive without payloads — it is not installable.

## Tests

```sh
python tests/test_gate.py
```

Builds synthetic stock files and checks that the gate accepts the expected
layout, rejects a wrong prologue, a wrong branch site and an unknown HAL, and
that `patch_hal.py` refuses or accepts the right inputs. No device, NDK or stock
firmware required.

## Install and use

- The installer runs `apply.sh` once.
- After every reboot: tap **Action** in KernelSU (runs `action.sh`, which applies
  when nothing is mounted and rolls back when something is), or run
  `su -c 'sh /data/adb/modules/aptxultimate/apply.sh'`.
- Undo everything: `su -c 'sh /data/adb/modules/aptxultimate/rollback.sh'` —
  also called by `uninstall.sh`.
- `apply.sh` aborts before mounting anything when the payload does not carry the
  three HAL patches or a copy is corrupted; a watchdog rolls back if Bluetooth
  does not come up within 60 s.
- Connect the headphones and raise the volume on the headphones themselves.

## If it goes wrong

See [docs/RECOVERY.md](docs/RECOVERY.md). Short version: power off, boot, delete
`/data/adb/modules/aptxultimate` — the mounts are gone after the reboot and the
module is inert. The modified `persist.*` properties stay until you have root
again and run `rollback.sh`.

## FAQ

**It does not work on my S24/S25/other firmware.** That is expected: the hook
addresses belong to one binary, not to a model. If `tools/check_inputs.py`
fails, it is not your build. The porting notes are in `docs/METHOD.md`,
section "Porting".

**aptX Adaptive is gone after a reboot.** Mounts only exist at runtime; this is
not a bug. Tap **Action** in KernelSU or run `apply.sh`.

**Bluetooth does not start, or there is no sound after apply.** Run
`rollback.sh` (or wait 60 seconds for the watchdog) and attach a `doctor.sh`
archive to the issue. Nothing sticks: a reboot restores stock.

**Can I use it without root?** No. A temporary root (DFRoot + KernelSU) is
required to mount the replacement libraries and set the `persist.*` properties.

**Why is aptX Lossless missing?** The controller QHS bits for this NVM layout
were not found, and the Java-side type 12 is dropped by the native layer. This
is a documented negative result in `docs/RESULTS.md`, not an unfinished feature.

**Why is the APK debug-signed?** It is mounted over the APEX at runtime, and on
this firmware the signature is not checked again. That is an observation, not a
guarantee — another build may reject it.

**Is it safe?** Nothing is written to a partition: only bind mounts and
`setprop`. A reboot restores stock except for three `persist.*` properties,
which `rollback.sh` restores. See `docs/RECOVERY.md`.

**How do I report a problem?** Attach the output of `tools/check_inputs.py` and
the archive produced by `doctor.sh` (model, firmware, properties, mounts, hashes
and logs).

Русская версия: [docs/FAQ.ru.md](docs/FAQ.ru.md).

## Support policy

- This repository supports exactly one device and one firmware. Issues about
  other builds are closed without investigation.
- Bug reports must include the output of `tools/check_inputs.py` and the model /
  firmware strings; without them there is nothing to compare against.
- A pull request that adds another build is welcome only with the stock hashes,
  the `check_inputs.py` output for that build, and on-device evidence.
- No prebuilt module ZIP is published, and none will be: the payloads are
  proprietary vendor binaries.

## Safety

- Mounts are applied at runtime; a reboot restores the stock system, and the
  module intentionally has no `service.sh`. Keep a copy of
  `/data/adb/aptxultimate/stock.env`: it holds the property values that
  `rollback.sh` restores.
- The `persist.*` properties do **not** reset on reboot. If you never run
  `rollback.sh`, the modified `persist.bluetooth.samsung.a2dp_offload.cap`
  stays behind.
- The APK is debug-signed and mounted at runtime; system updates/Play Protect
  may conflict.
- You are modifying signed vendor components at runtime. Do this at your own
  risk; no warranty.

## Credits

- [Shizuka](https://github.com/EmilyTsum/Shizuka) by EmilyTsum — GPL-2.0,
  the original S25 native injection approach and payload sources.
- AOSP Bluetooth stack and AudioReach references for public structure clues.
- Samsung community reports confirming S23 ships without these codecs.

## License

GPL-2.0-only for the code in this repository (compatible with Shizuka); the full
text is in [LICENSE](LICENSE) and every script carries an SPDX header. Trademarks
and vendor binaries remain the property of their owners; none are included here.
