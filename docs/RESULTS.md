# Results and evidence

Device: SM-S918B, `S918BXXUAGZIF`, Android 17 / One UI 9.0,
kernel 5.15.197. Temporary root via DFRoot + KernelSU.

## Working state

```
mCodecConfig: {codecName:aptX Adaptive,mCodecType:7,mCodecPriority:5002,
               mSampleRate:0x2(48000),mBitsPerSample:0x2(24),
               mChannelMode:0x2(STEREO),mCodecSpecific1:4096,
               mCodecSpecific2:0,mCodecSpecific3:4096,mCodecSpecific4:0}
```

`codecConfigOffloading` contains:

```
{codecName:aptX Adaptive,mCodecType:7,mCodecPriority:4001,...}
```

HAL stream start:

```
btaudio_offload_aidl: audio_stream_start: a2dp stream started successfully
SehBTAudioSessionAidl: ReportControlStatus - status=SUCCESS ... A2DP_HARDWARE_OFFLOAD_ENCODING_DATAPATH
```

Tested receivers: B&W Px7 S2, Sennheiser Momentum True Wireless 4.

## Failures that shaped the method

### 1. Initial no-sound (HD/Adaptive selected, HAL START fails)

```
a2dp_get_selected_hal_codec_config: Unknown codec_type=5
bta_av_vendor_offload_start: codec: 0x0, sample rate: 0x0, ...
btif_a2dp_on_offload_started: peer ... FAILED: status = 18
```

Cause: the private Adaptive codec index (5) was not routed to the aptX
converter in `setup_codec`. Fix: patch `0x8536A8` (see METHOD.md).

### 2. HAL capability vector

`IsOffloadCodecConfigurationValid` had an explicit reject entry for codec
type 9 (`0x7DC8 = 0x0b`). Patching it to `0x18` alone was insufficient until
the offload codec list also contained Adaptive (APK patch).

### 3. Offload codec list was built in Java

`A2dpCodecConfig.assignOffloadCodecConfigPriorities()` knows only
`sbc/aac/aptx/aptx_hd/ldac/opus/ssc/ssc_uhq`. Adding `aptx_adaptive` there
made the stack treat Adaptive as an offload codec.

Two traps were found:

- `BluetoothCodecConfig.Builder.setCodecType(7)` returns `null` internally
  (`BluetoothCodecType.createFromType` default branch) and the resulting
  config has type `1000000` (INVALID). Must use
  `setExtendedCodecType(new BluetoothCodecType(7, 0xad00d7ff, "aptX Adaptive"))`.
- Rebuilding the APK with apktool 2.11.1 produced a `classes.dex` with a zeroed
  header. The dex had to be assembled directly with smali 2.5.2, its version
  patched from 035 to 039 and the SHA-1/Adler-32 recomputed.

### 4. aptX Lossless — not achieved

- NVM experiment 1: `[3817]=0x0B`, `[3953]=0x01`.
- NVM experiment 2 (exact Shizuka values): `[3817]=0x03`, `[3953]=0x01`.

Both left `a2dp_source_offload_capability_mask` at **31** and
`a2dp_offload_v2_support` at **0**. The S23 NVM layout differs from S25
(`hmtnv20.b39`); the QHS bits were not found. Both overlays were reverted.

The Java-side Lossless codec type 12 (`0xad01d7ff`) was added to the
priorities list; Bluetooth started, but the native `A2dpCodecs` layer dropped
the unknown type. Lossless needs all of: controller QHS bits, native codec
support, and Java UI — plus a Lossless-capable receiver.

## Risks and limits

- Runtime modification of signed APEX/vendor components; a reboot drops the
  mounts and the non-persistent properties, but not the three `persist.*` ones.
- Root is temporary; no permanent installation is provided.
- Three `persist.*` properties survive a reboot: `apply.sh` saves their stock
  values in `/data/adb/aptxultimate/stock.env` and `rollback.sh` restores them.
  Rebooting alone does not undo them.
- The APK is debug-signed and mounted at runtime; system updates/Play Protect
  may conflict.
- Volume: Samsung disables absolute volume, so the headphone's own volume
  buttons control loudness.
