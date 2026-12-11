# Patching Bluetooth.apk

Goal: make the Java offload-codec list contain aptX Adaptive (codec type 7),
so the stack treats it as an offload codec.

## 1. Decode

```sh
java -jar apktool.jar d -f -o bt_smali Bluetooth.apk
```

## 2. Edit `smali/com/android/bluetooth/a2dp/A2dpCodecConfig.smali`

In `assignOffloadCodecConfigPriorities()`:

- change the array size `const/16 v0, 0x9` to `const/16 v0, 0xa`;
- before `return-object v2`, add:

```smali
    const-string v3, "persist.bluetooth.samsung.a2dp_offload.cap"

    const-string v4, ""

    invoke-static {v3, v4}, Landroid/os/SystemProperties;->get(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;

    move-result-object v3

    const-string v4, "aptx_adaptive"

    invoke-virtual {v3, v4}, Ljava/lang/String;->contains(Ljava/lang/CharSequence;)Z

    move-result v3

    if-eqz v3, :cond_adaptive_done

    new-instance v3, Landroid/bluetooth/BluetoothCodecConfig$Builder;

    invoke-direct {v3}, Landroid/bluetooth/BluetoothCodecConfig$Builder;-><init>()V

    const/16 v4, 0x7

    const-wide v6, 0xad00d7ffL

    const-string v8, "aptX Adaptive"

    new-instance v0, Landroid/bluetooth/BluetoothCodecType;

    invoke-direct {v0, v4, v6, v7, v8}, Landroid/bluetooth/BluetoothCodecType;-><init>(IJLjava/lang/String;)V

    invoke-virtual {v3, v0}, Landroid/bluetooth/BluetoothCodecConfig$Builder;->setExtendedCodecType(Landroid/bluetooth/BluetoothCodecType;)Landroid/bluetooth/BluetoothCodecConfig$Builder;

    move-result-object v3

    const/16 v4, 0xfa1

    invoke-virtual {v3, v4}, Landroid/bluetooth/BluetoothCodecConfig$Builder;->setCodecPriority(I)Landroid/bluetooth/BluetoothCodecConfig$Builder;

    move-result-object v3

    invoke-virtual {v3}, Landroid/bluetooth/BluetoothCodecConfig$Builder;->build()Landroid/bluetooth/BluetoothCodecConfig;

    move-result-object v3

    add-int/lit8 v4, v5, 0x1

    aput-object v3, v2, v5

    move v5, v4

    :cond_adaptive_done
```

Notes:

- `setCodecType(7)` does **not** work: `BluetoothCodecType.createFromType(7)`
  returns null (default branch), the config gets type `1000000` (INVALID).
- `const/4` cannot encode 12; use `const/16` where needed.
- The property default is empty on purpose: the extra entry is added only when
  the string contains `aptx_adaptive`, and `module/apply.sh` sets that property
  before it restarts Bluetooth. With the stock property value the patch is a
  no-op instead of a crash.

## 3. Build the dex directly (do not use apktool build)

apktool 2.11.1 produced a dex with a zeroed header on this APK. Use smali
2.5.2 instead:

```sh
CP=smali-2.5.2.jar:util-2.5.2.jar:dexlib2-2.5.2.jar:guava.jar:jcommander.jar:antlr-runtime-3.5.2.jar
java -Xmx4g -cp "$CP" org.jf.smali.Main a bt_smali/smali -o classes.dex
```

Then patch the dex header version to 039 and recompute the checksums:

```python
dex = bytearray(open("classes.dex","rb").read())
dex[4:8] = b"039\x00"
dex[12:32] = hashlib.sha1(bytes(dex[32:])).digest()
dex[8:12] = (zlib.adler32(bytes(dex[12:])) & 0xffffffff).to_bytes(4, "little")
```

## 4. Repack and sign

Copy all entries of the original APK, replacing only `classes.dex`, then sign
with any debug key:

```sh
jarsigner -keystore debug.keystore -storepass android -keypass android out.apk androiddebugkey
```

The APK is mounted at runtime over
`/apex/com.android.bt/app/Bluetooth@CP2A.260605.016/Bluetooth.apk` in the
zygote mount namespace. On this build the Bluetooth app starts from the mounted
file without the signature being checked again; that is an observation from one
firmware, not a guarantee — a different build may reject the debug signature.

## 5. Lossless attempt (negative result)

Adding codec type 12 (`0xad01d7ff`, "aptX Lossless") to
`assignCodecConfigPriorities` starts Bluetooth but the native layer drops the
unknown type. See `docs/RESULTS.md`.
