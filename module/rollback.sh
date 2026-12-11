#!/system/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
#
# Undo apply.sh: unmount every bind mount and restore the stock properties that
# apply.sh saved on its first run.  Safe to run when nothing is applied.
#
#   su -c 'sh /data/adb/modules/aptxultimate/rollback.sh'

MODDIR=${MODDIR:-${0%/*}}
STATE=/data/adb/aptxultimate
LOG=/data/local/tmp/aptx-adaptive-rollback.log
APEXJ=/apex/com.android.bt/lib64/libbluetooth_jni.so
APEXA=/apex/com.android.bt/app/Bluetooth@CP2A.260605.016/Bluetooth.apk
HAL=/vendor/lib64/libsehbluetooth_audio_session_aidl.so

exec 9>&1
exec >"$LOG" 2>&1
say() { echo "$*" >&9 2>/dev/null; echo "$*"; }

say "=== $(date) rollback ==="
stock_prop() { sed -n "s/^$1=//p" "$STATE/stock.env" 2>/dev/null | head -n 1; }

if [ -s "$STATE/stock.env" ]; then
    setprop persist.bluetooth.samsung.a2dp_offload.cap "$(stock_prop offload_cap)"
    setprop persist.vendor.qcom.bluetooth.aptxadaptiver2_1_support "$(stock_prop qcom_r21)"
    setprop persist.bluetooth.a2dp_offload.disabled "$(stock_prop offload_disabled)"
    say "stock properties restored"
else
    say "no $STATE/stock.env: persistent properties left as they are"
fi

Z=$(pidof zygote64); [ -n "$Z" ] || Z=$(pidof zygote)
if [ -n "$Z" ]; then
    for target in "$APEXA" "$APEXJ"; do
        i=0
        while [ "$i" -lt 4 ]; do
            nsenter -t "$Z" -m /system/bin/umount "$target" 2>/dev/null || break
            i=$((i + 1))
        done
    done
    say "unmounted APEX payloads in zygote namespace"
else
    say "zygote is not running: APEX mounts are already gone"
fi

i=0
while [ "$i" -lt 4 ]; do
    umount "$HAL" 2>/dev/null || break
    i=$((i + 1))
done
say "HAL unmounted"
setprop ctl.restart audioserver 2>/dev/null
sleep 3

B=$(pidof com.android.bluetooth); [ -n "$B" ] && kill -9 "$B" 2>/dev/null
sleep 3
cmd bluetooth_manager enable >/dev/null 2>&1
sleep 5

left=$(grep -c "ultimate-" /proc/mounts 2>/dev/null)
say "remaining ultimate mounts: ${left:-0}"
say "bt=$(pidof com.android.bluetooth)"
say "=== done ==="
