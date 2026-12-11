# Draft announcements

Ready-to-post text. Replace `https://github.com/danteemperial-hue/aptx-adaptive-s23ultra` with the repository URL before posting.
Both drafts are deliberately short and link out instead of duplicating the docs.

## XDA (English)

**Title:** [Research] aptX Adaptive on Galaxy S23 Ultra (SM-S918B) вЂ” native patch port

**Body:**

> Samsung ships the S23 without aptX HD/Adaptive in the Bluetooth stack, although
> the controller and DSP can encode both. This is a research port of the
> [Shizuka](https://github.com/EmilyTsum/Shizuka) approach (S25) to the S23
> Ultra: a native payload injected into `libbluetooth_jni.so`, one token added to
> the Java offload codec list, three byte patches in the Seh audio HAL, and five
> properties.
>
> **Status:** verified on SM-S918B / S918BXXUAGZIF / CP2A.260605.016 with
> temporary root (DFRoot + KernelSU). aptX Adaptive negotiates as 48 kHz / 24-bit
> stereo and plays on a B&W Px7 S2 and a Momentum True Wireless 4. aptX HD
> becomes selectable, the aptX LL entry appears.
>
> **Limits, on purpose:** one device, one firmware, temporary root. Nothing
> survives a reboot; there is no permanent install and no support for other
> builds. aptX Lossless was attempted and does not work вЂ” the QHS bits for this
> NVM layout were not found, and the Java-side type 12 is dropped natively. That
> negative result is written up too.
>
> The repository has the method (offsets, deltas, patch bytes, the trampoline
> rule), a stock-input gate that refuses to patch a foreign library, the module
> scripts with rollback, and an offline test. No vendor files are distributed вЂ”
> you extract them from your own device and the scripts transform them.
>
> If `tools/check_inputs.py` fails on your build, that is the expected answer:
> the offsets are per-firmware.
>
> Code, docs and recovery notes: `https://github.com/danteemperial-hue/aptx-adaptive-s23ultra`

## 4PDA (Russian)

**Р—Р°РіРѕР»РѕРІРѕРє:** aptX Adaptive РЅР° Galaxy S23 Ultra вЂ” РёСЃСЃР»РµРґРѕРІР°С‚РµР»СЊСЃРєРёР№ РїРѕСЂС‚ (SM-S918B, РѕРґРЅР° РїСЂРѕС€РёРІРєР°)

**РўРµРєСЃС‚:**

> Samsung РІС‹РїСѓСЃРєР°РµС‚ S23 Р±РµР· aptX HD/Adaptive РІ СЃС‚РµРєРµ Bluetooth, С…РѕС‚СЏ РєРѕРЅС‚СЂРѕР»Р»РµСЂ
> Рё DSP СѓРјРµСЋС‚ РєРѕРґРёСЂРѕРІР°С‚СЊ РѕР±Р°. Р­С‚Рѕ РїРѕСЂС‚ РїРѕРґС…РѕРґР° Shizuka (S25) РЅР° S23 Ultra:
> РЅР°С‚РёРІРЅС‹Р№ payload РІ `libbluetooth_jni.so`, С‚РѕРєРµРЅ РІ СЃРїРёСЃРєРµ offload-РєРѕРґРµРєРѕРІ
> `Bluetooth.apk`, С‚СЂРё Р±Р°Р№С‚РѕРІС‹С… РїР°С‚С‡Р° РІ Seh HAL Рё РїСЏС‚СЊ СЃРІРѕР№СЃС‚РІ.
>
> РџСЂРѕРІРµСЂРµРЅРѕ РЅР° SM-S918B / S918BXXUAGZIF / CP2A.260605.016 СЃ РІСЂРµРјРµРЅРЅС‹Рј root
> (DFRoot + KernelSU): aptX Adaptive СЃРѕРіР»Р°СЃСѓРµС‚СЃСЏ РєР°Рє 48 РєР“С† / 24 Р±РёС‚ / СЃС‚РµСЂРµРѕ Рё
> РёРіСЂР°РµС‚ РЅР° B&W Px7 S2 Рё Momentum True Wireless 4. aptX HD СЃС‚Р°РЅРѕРІРёС‚СЃСЏ
> РІС‹Р±РёСЂР°РµРјС‹Рј, РїРѕСЏРІР»СЏРµС‚СЃСЏ РїСѓРЅРєС‚ aptX LL.
>
> РћРіСЂР°РЅРёС‡РµРЅРёСЏ РЅР°РјРµСЂРµРЅРЅС‹Рµ: РѕРґРёРЅ Р°РїРїР°СЂР°С‚, РѕРґРЅР° РїСЂРѕС€РёРІРєР°, РІСЂРµРјРµРЅРЅС‹Р№ root. РџРѕСЃР»Рµ
> РїРµСЂРµР·Р°РіСЂСѓР·РєРё РЅРёС‡РµРіРѕ РЅРµ РѕСЃС‚Р°С‘С‚СЃСЏ, РїРѕСЃС‚РѕСЏРЅРЅРѕР№ СѓСЃС‚Р°РЅРѕРІРєРё РЅРµС‚, РґСЂСѓРіРёРµ СЃР±РѕСЂРєРё РЅРµ
> РїРѕРґРґРµСЂР¶РёРІР°СЋС‚СЃСЏ. aptX Lossless РЅРµ РїРѕР»СѓС‡РёР»СЃСЏ вЂ” QHS-Р±РёС‚С‹ РґР»СЏ СЌС‚РѕР№ СЂР°СЃРєР»Р°РґРєРё NVM
> РЅРµ РЅР°Р№РґРµРЅС‹; РѕС‚СЂРёС†Р°С‚РµР»СЊРЅС‹Р№ СЂРµР·СѓР»СЊС‚Р°С‚ С‚РѕР¶Рµ РѕРїРёСЃР°РЅ.
>
> Р’ СЂРµРїРѕР·РёС‚РѕСЂРёРё: РјРµС‚РѕРґРёРєР° (Р°РґСЂРµСЃР°, РґРµР»СЊС‚С‹, Р±Р°Р№С‚С‹ РїР°С‚С‡РµР№), РїСЂРѕРІРµСЂРєР° РІС…РѕРґРЅС‹С…
> С„Р°Р№Р»РѕРІ, РєРѕС‚РѕСЂР°СЏ РѕС‚РєР°Р·С‹РІР°РµС‚СЃСЏ РїР°С‚С‡РёС‚СЊ С‡СѓР¶СѓСЋ Р±РёР±Р»РёРѕС‚РµРєСѓ, СЃРєСЂРёРїС‚С‹ РјРѕРґСѓР»СЏ СЃ
> РѕС‚РєР°С‚РѕРј Рё РѕС„Р»Р°Р№РЅ-С‚РµСЃС‚. РџСЂРѕРїСЂРёРµС‚Р°СЂРЅС‹С… С„Р°Р№Р»РѕРІ РЅРµС‚ вЂ” СЃРІРѕРё СЃС‚РѕРєРѕРІС‹Рµ Р±РёР±Р»РёРѕС‚РµРєРё РІС‹
> РёР·РІР»РµРєР°РµС‚Рµ СЃР°РјРё.
>
> Р•СЃР»Рё `tools/check_inputs.py` РЅР° РІР°С€РµР№ СЃР±РѕСЂРєРµ РЅРµ РїСЂРѕС…РѕРґРёС‚ вЂ” СЌС‚Рѕ РѕР¶РёРґР°РµРјС‹Р№
> РѕС‚РІРµС‚, СЃРјРµС‰РµРЅРёСЏ РїСЂРёРІСЏР·Р°РЅС‹ Рє РїСЂРѕС€РёРІРєРµ.
>
> РљРѕРґ Рё РґРѕРєСѓРјРµРЅС‚Р°С†РёСЏ: `https://github.com/danteemperial-hue/aptx-adaptive-s23ultra`

## Notes

- Post the repository link, not an archive: there is no prebuilt module ZIP.
- Pin the thread's first post with the "one build" line; most replies will be
  "will it work on S24/S25".
- If someone reports another build, answer with the `check_inputs.py` output
  link, not with a porting promise.
