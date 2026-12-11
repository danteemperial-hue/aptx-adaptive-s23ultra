#!/system/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
#
# KernelSU / Magisk "Action" button: one tap to apply or undo.
# Mounted -> rollback; not mounted -> apply.  Output goes to the manager dialog.

MODDIR=${MODDIR:-${0%/*}}

if grep -q "ultimate-" /proc/mounts 2>/dev/null; then
    echo "aptX Adaptive: bind mounts present, rolling back"
    sh "$MODDIR/rollback.sh"
    rc=$?
else
    echo "aptX Adaptive: not applied, mounting"
    sh "$MODDIR/apply.sh"
    rc=$?
fi

echo "exit: $rc"
exit "$rc"
