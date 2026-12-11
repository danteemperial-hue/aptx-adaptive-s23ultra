#!/system/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
#
# KernelSU uninstall hook: undo the mounts and restore the stock properties
# before the module directory disappears.

MODDIR=${MODDIR:-${0%/*}}
if [ -f "$MODDIR/rollback.sh" ]; then
    sh "$MODDIR/rollback.sh"
fi
rm -f /data/local/tmp/ultimate-libjni.so \
      /data/local/tmp/ultimate-BT.apk \
      /data/local/tmp/ultimate-libseh.so
exit 0
