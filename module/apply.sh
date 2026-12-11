#!/system/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
#
# Apply the aptX Adaptive port at runtime.  Run as root:
#
#   su -c 'sh /data/adb/modules/aptxultimate/apply.sh'
#
# Run it after every reboot: the bind mounts and the non-persistent properties
# are gone.  The module deliberately has no service.sh - root here is temporary,
# so patching at boot would race the root solution.
#
# Nothing is mounted until the stock HAL matches the three expected byte
# patterns; a mismatch aborts with the HAL left untouched.

MODDIR=${MODDIR:-${0%/*}}
STATE=/data/adb/aptxultimate
LOG=/data/local/tmp/aptx-adaptive.log
TMP=/data/local/tmp
APEXJ=/apex/com.android.bt/lib64/libbluetooth_jni.so
APEXA=/apex/com.android.bt/app/Bluetooth@CP2A.260605.016/Bluetooth.apk
HAL=/vendor/lib64/libsehbluetooth_audio_session_aidl.so
RUN=/data/adb/modules/aptxultimate

exec 9>&1
exec >"$LOG" 2>&1
say() { echo "$*" >&9 2>/dev/null; echo "$*"; }
die() { say "ABORT: $*"; exit 1; }
fail() { say "FAIL: $*"; sh "$MODDIR/rollback.sh" >/dev/null 2>&1; exit 1; }

# A previous run may have stacked bind mounts; peel them off before mounting.
unmount_local() {
    i=0
    while [ "$i" -lt 4 ]; do
        umount "$1" 2>/dev/null || break
        i=$((i + 1))
    done
}
unmount_zygote() {
    i=0
    while [ "$i" -lt 4 ]; do
        nsenter -t "$Z" -m /system/bin/umount "$1" 2>/dev/null || break
        i=$((i + 1))
    done
}

say "=== $(date) apply ==="
mkdir -p "$STATE" || die "cannot create $STATE"

Z=$(pidof zygote64); [ -n "$Z" ] || Z=$(pidof zygote)
[ -n "$Z" ] || die "zygote is not running"
say "zygote=$Z"

SRC=$MODDIR/payload
for f in libjni.so Bluetooth.apk libseh.so; do
    [ -f "$SRC/$f" ] || die "missing payload/$f - build it first, see README"
done

# --- stage payloads on real /data (visible from the zygote namespace) ---
cp -f "$SRC/libjni.so" "$TMP/ultimate-libjni.so" || die "copy libjni.so"
cp -f "$SRC/Bluetooth.apk" "$TMP/ultimate-BT.apk" || die "copy Bluetooth.apk"
cp -f "$SRC/libseh.so" "$TMP/ultimate-libseh.so" || die "copy HAL"
chcon u:object_r:system_lib_file:s0 "$TMP/ultimate-libjni.so" 2>/dev/null
chcon u:object_r:system_file:s0 "$TMP/ultimate-BT.apk" 2>/dev/null
chcon u:object_r:vendor_file:s0 "$TMP/ultimate-libseh.so" 2>/dev/null

sha() { sha256sum "$1" 2>/dev/null | cut -d' ' -f1; }
same() { [ -n "$(sha "$1")" ] && [ "$(sha "$1")" = "$(sha "$2")" ]; }
same "$TMP/ultimate-libjni.so" "$SRC/libjni.so" || die "libjni.so copy is corrupted"
same "$TMP/ultimate-BT.apk" "$SRC/Bluetooth.apk" || die "Bluetooth.apk copy is corrupted"
same "$TMP/ultimate-libseh.so" "$SRC/libseh.so" || die "HAL copy is corrupted"

# --- Seh HAL: the three patches must already be present (METHOD.md section 3).
# They are applied on the host by tools/patch_hal.py, which verifies the stock
# bytes first; here we only confirm the payload really carries them.
hex_at() { dd if="$1" bs=1 skip=$(( $2 )) count=$3 2>/dev/null | od -An -tx1 | tr -d ' \n'; }
expect() { # file offset expected-hex what
    got=$(hex_at "$1" "$2" $(( ${#3} / 2 )))
    [ "$got" = "$3" ] || die "$4 at 0x$2: expected $3, found '$got' (wrong payload?)"
}
H=$TMP/ultimate-libseh.so
expect "$H" 0x7DC8 18 "HAL validator entry"
expect "$H" 0x19080 29018052 "HAL capability slot type"
expect "$H" 0x19258 88008052 "HAL variant tag"
say "HAL verified (three patches present)"

# --- stock properties are captured once so rollback can restore them ---
if [ ! -s "$STATE/stock.env" ]; then
    umask 077
    {
        printf 'offload_cap=%s\n' "$(getprop persist.bluetooth.samsung.a2dp_offload.cap)"
        printf 'qcom_r21=%s\n' "$(getprop persist.vendor.qcom.bluetooth.aptxadaptiver2_1_support)"
        printf 'offload_disabled=%s\n' "$(getprop persist.bluetooth.a2dp_offload.disabled)"
    } >"$STATE/stock.env"
    say "saved stock properties to $STATE/stock.env"
fi

# --- HAL mount + audioserver restart ---
unmount_local "$HAL"
mount --bind "$TMP/ultimate-libseh.so" "$HAL" || die "HAL bind mount failed"
say "HAL mounted"
setprop ctl.restart audioserver 2>/dev/null
sleep 5

# --- JNI + APK mounts inside the zygote mount namespace ---
unmount_zygote "$APEXJ"
nsenter -t "$Z" -m /system/bin/mount --bind "$TMP/ultimate-libjni.so" "$APEXJ" \
    || fail "JNI bind mount failed"
unmount_zygote "$APEXA"
nsenter -t "$Z" -m /system/bin/mount --bind "$TMP/ultimate-BT.apk" "$APEXA" \
    || fail "APK bind mount failed"
say "JNI and APK mounted in the zygote namespace"

# --- properties ---
setprop persist.bluetooth.samsung.a2dp_offload.cap "sbc-aac-aptx-aptx_hd-aptx_adaptive-ssc"
setprop bluetooth.a2dp.source.aptx_adaptive_priority.config 5002
setprop bluetooth.a2dp.source.aptx_hd_priority.config 4001
setprop persist.vendor.qcom.bluetooth.aptxadaptiver2_1_support true
setprop persist.bluetooth.a2dp_offload.disabled false
say "cap=$(getprop persist.bluetooth.samsung.a2dp_offload.cap)"

# --- watchdog: roll back if Bluetooth does not come back within a minute ---
RB=$RUN/rollback.sh
[ -f "$RB" ] || RB=$MODDIR/rollback.sh
( sleep 60
  if [ -z "$(pidof com.android.bluetooth)" ]; then
      [ -f "$RB" ] && sh "$RB" >/dev/null 2>&1
      echo "WATCHDOG: rolled back" >"$STATE/watchdog.log"
  fi ) >/dev/null 2>&1 &

B=$(pidof com.android.bluetooth); [ -n "$B" ] && kill -9 "$B" 2>/dev/null
sleep 5
cmd bluetooth_manager enable >/dev/null 2>&1
sleep 15

if [ -z "$(pidof com.android.bluetooth)" ]; then
    fail "Bluetooth did not start"
fi

say "bt=$(pidof com.android.bluetooth)"
say "$(dumpsys bluetooth_manager 2>/dev/null | grep -m1 'mCodecConfig:')"
say "log: $LOG"
say "connect the headphones and raise the volume on the headphones"
say "=== done ==="
