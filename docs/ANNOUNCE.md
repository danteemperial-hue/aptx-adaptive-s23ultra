# Draft announcements

Ready-to-post text. Replace `<REPO_URL>` with the repository URL before posting.
Both drafts are deliberately short and link out instead of duplicating the docs.

## XDA (English)

**Title:** [Research] aptX Adaptive on Galaxy S23 Ultra (SM-S918B) — native patch port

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
> builds. aptX Lossless was attempted and does not work — the QHS bits for this
> NVM layout were not found, and the Java-side type 12 is dropped natively. That
> negative result is written up too.
>
> The repository has the method (offsets, deltas, patch bytes, the trampoline
> rule), a stock-input gate that refuses to patch a foreign library, the module
> scripts with rollback, and an offline test. No vendor files are distributed —
> you extract them from your own device and the scripts transform them.
>
> If `tools/check_inputs.py` fails on your build, that is the expected answer:
> the offsets are per-firmware.
>
> Code, docs and recovery notes: `<REPO_URL>`

## 4PDA (Russian)

**Заголовок:** aptX Adaptive на Galaxy S23 Ultra — исследовательский порт (SM-S918B, одна прошивка)

**Текст:**

> Samsung выпускает S23 без aptX HD/Adaptive в стеке Bluetooth, хотя контроллер
> и DSP умеют кодировать оба. Это порт подхода Shizuka (S25) на S23 Ultra:
> нативный payload в `libbluetooth_jni.so`, токен в списке offload-кодеков
> `Bluetooth.apk`, три байтовых патча в Seh HAL и пять свойств.
>
> Проверено на SM-S918B / S918BXXUAGZIF / CP2A.260605.016 с временным root
> (DFRoot + KernelSU): aptX Adaptive согласуется как 48 кГц / 24 бит / стерео и
> играет на B&W Px7 S2 и Momentum True Wireless 4. aptX HD становится
> выбираемым, появляется пункт aptX LL.
>
> Ограничения намеренные: один аппарат, одна прошивка, временный root. После
> перезагрузки ничего не остаётся, постоянной установки нет, другие сборки не
> поддерживаются. aptX Lossless не получился — QHS-биты для этой раскладки NVM
> не найдены; отрицательный результат тоже описан.
>
> В репозитории: методика (адреса, дельты, байты патчей), проверка входных
> файлов, которая отказывается патчить чужую библиотеку, скрипты модуля с
> откатом и офлайн-тест. Проприетарных файлов нет — свои стоковые библиотеки вы
> извлекаете сами.
>
> Если `tools/check_inputs.py` на вашей сборке не проходит — это ожидаемый
> ответ, смещения привязаны к прошивке.
>
> Код и документация: `<REPO_URL>`

## Notes

- Post the repository link, not an archive: there is no prebuilt module ZIP.
- Pin the thread's first post with the "one build" line; most replies will be
  "will it work on S24/S25".
- If someone reports another build, answer with the `check_inputs.py` output
  link, not with a porting promise.
