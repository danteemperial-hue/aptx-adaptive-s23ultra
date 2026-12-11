#!/system/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
#
# Collect everything needed to diagnose the port, into one archive:
#
#   su -c 'sh /data/adb/modules/aptxultimate/doctor.sh'
#
# Read-only: it never mounts, unmounts or changes a property. The archive path
# is printed at the end; attach it to a bug report.

OUT=/data/local/tmp
STATE=/data/adb/aptxultimate
MODDIR=${MODDIR:-${0%/*}}
STAMP=$(date +%Y%m%d-%H%M%S)
DIR=$OUT/aptx-doctor-$STAMP

mkdir -p "$DIR" || exit 1

{
    echo "== date"
    date
    echo "== model"
    getprop ro.product.model
    getprop ro.product.device
    echo "== build"
    getprop ro.build.display.id
    getprop ro.build.version.release
    getprop ro.build.version.incremental
    echo "== selinux"
    getenforce
    echo "== pids (zygote / bluetooth / audioserver)"
    pidof zygote64
    pidof zygote
    pidof com.android.bluetooth
    pidof audioserver
    echo "== module directory"
    ls -la "$MODDIR" 2>/dev/null
    echo "== module payload"
    ls -la "$MODDIR/payload" 2>/dev/null
    echo "== captured stock properties"
    cat "$STATE/stock.env" 2>/dev/null
    echo "== current bluetooth properties"
    getprop | grep -Ei 'aptx|a2dp|bluetooth' 2>/dev/null
    echo "== bind mounts"
    grep -i 'ultimate-' /proc/mounts 2>/dev/null
    echo "== stock hashes (compare with inputs/manifest.json)"
    sha256sum /apex/com.android.bt/lib64/libbluetooth_jni.so 2>/dev/null
    sha256sum /vendor/lib64/libsehbluetooth_audio_session_aidl.so 2>/dev/null
    sha256sum /apex/com.android.bt/app/Bluetooth@*/Bluetooth.apk 2>/dev/null
} >"$DIR/summary.txt" 2>&1

dumpsys bluetooth_manager >"$DIR/dumpsys-bluetooth.txt" 2>/dev/null
logcat -d -t 3000 >"$DIR/logcat.txt" 2>/dev/null
[ -f /data/local/tmp/aptx-adaptive.log ] && cp /data/local/tmp/aptx-adaptive.log "$DIR/apply.log"
[ -f /data/local/tmp/aptx-adaptive-rollback.log ] && cp /data/local/tmp/aptx-adaptive-rollback.log "$DIR/rollback.log"
[ -f "$STATE/watchdog.log" ] && cp "$STATE/watchdog.log" "$DIR/watchdog.log"

if tar -czf "$DIR.tar.gz" -C "$OUT" "aptx-doctor-$STAMP" 2>/dev/null; then
    rm -rf "$DIR"
    echo "written: $DIR.tar.gz"
    echo "attach it to the issue; it contains no audio and no personal data"
else
    echo "tar failed, raw directory kept: $DIR"
    exit 1
fi
