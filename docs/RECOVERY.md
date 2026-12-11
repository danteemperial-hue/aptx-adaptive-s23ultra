# Recovery

The port never writes to a partition. Every change is either a bind mount or a
`setprop`, so the worst case is a reboot.

## Bluetooth does not start after `apply.sh`

`apply.sh` starts a watchdog: if `com.android.bluetooth` is still missing after
60 seconds it runs `rollback.sh` and logs to
`/data/adb/aptxultimate/watchdog.log`. If you do not want to wait:

```sh
su -c 'sh /data/adb/modules/aptxultimate/rollback.sh'
```

`rollback.sh` unmounts the HAL and both APEX files, restores the property values
saved in `/data/adb/aptxultimate/stock.env`, restarts `audioserver` and
Bluetooth, and prints how many `ultimate-*` mounts are left in `/proc/mounts`.

## No root any more (temporary root expired)

Reboot. The bind mounts live in the zygote mount namespace and disappear with
it, so the system comes back stock. The module stays installed but inert: it has
no `service.sh` on purpose, and KernelSU only runs `customize.sh` at install
time.

The only leftover is the three `persist.*` properties. They are harmless on
stock firmware (the stock Bluetooth app builds its offload list from its own
hard-coded table and does not select Adaptive), but they are not the stock
values. To clean them, restore root and run `rollback.sh`.

## Remove everything

In KernelSU: Modules → aptxultimate → remove. `uninstall.sh` runs `rollback.sh`
first, then deletes the staged copies in `/data/local/tmp`.

Manually, in this order:

```sh
su -c 'sh /data/adb/modules/aptxultimate/rollback.sh'
su -c 'rm -rf /data/adb/modules/aptxultimate'
```

Do not delete the module directory before `rollback.sh` if you still have root:
the script needs `stock.env` to put the property values back.

If the directory is already gone but root is back, restore by hand:

```sh
su -c 'setprop persist.bluetooth.samsung.a2dp_offload.cap ""'
su -c 'setprop persist.vendor.qcom.bluetooth.aptxadaptiver2_1_support ""'
su -c 'setprop persist.bluetooth.a2dp_offload.disabled ""'
```

An empty value is equivalent to unset for `getprop`; it is not byte-identical to
whatever Samsung shipped, but it stops the modified capability string from
being read.

## Verify the state

```sh
mount | grep ultimate-                         # should print nothing
getprop persist.bluetooth.samsung.a2dp_offload.cap
sha256sum /apex/com.android.bt/lib64/libbluetooth_jni.so
```

The last command should match the hash recorded in `inputs/manifest.json` after
a reboot; if it does, you are on the stock library again.

## Boot loop

A boot loop is not expected: nothing is applied before `apply.sh` runs. If the
device does loop, it is the root solution or another module, not this one —
disable modules through KernelSU's safe mode or by removing the directory from a
recovery shell.
