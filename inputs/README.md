# Stock inputs

Put the three files pulled from your own SM-S918B here:

```
inputs/libbluetooth_jni.so
inputs/libsehbluetooth_audio_session_aidl.so
inputs/Bluetooth.apk
```

They are covered by `.gitignore`; only `manifest.json` (their SHA-256) should be
committed. Generate it with:

```sh
python tools/make_manifest.py inputs/
```

Typical sources on the device:

```
/apex/com.android.bt/lib64/libbluetooth_jni.so
/vendor/lib64/libsehbluetooth_audio_session_aidl.so
/apex/com.android.bt/app/Bluetooth@CP2A.260605.016/Bluetooth.apk
```
