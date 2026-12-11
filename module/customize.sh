#!/system/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
#
# KernelSU install hook.  Stages the state directory and applies the port once,
# so a fresh install is usable without a second command.
#
# A failure here leaves the module installed on purpose: apply.sh aborts before
# mounting anything when the payload or the stock HAL does not check out, and
# the user can fix the payload and re-run apply.sh.

MODDIR=${MODPATH:-${0%/*}}
STATE=/data/adb/aptxultimate
LOG=/data/local/tmp/aptx-adaptive-install.log

mkdir -p "$STATE" || exit 1
chmod 755 "$MODDIR"/*.sh 2>/dev/null

sh "$MODDIR/apply.sh"
rc=$?
if [ "$rc" -eq 0 ]; then
    echo "aptX Adaptive applied: connect headphones and raise their volume"
else
    echo "apply.sh failed (rc=$rc), see /data/local/tmp/aptx-adaptive.log"
    echo "the module is installed; fix payload/ and re-run apply.sh"
fi
exit 0
