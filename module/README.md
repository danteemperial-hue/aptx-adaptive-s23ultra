# Module template

This is the KernelSU module used on the test device. **Payload files are not
included** — build them from your own stock firmware:

```
module/
  module.prop
  customize.sh          # KernelSU install hook: apply once
  apply.sh              # mount everything, safe to re-run after a reboot
  rollback.sh           # unmount everything, restore stock properties
  action.sh             # Action button: apply when unmounted, roll back when mounted
  doctor.sh             # read-only diagnostics archive for bug reports
  uninstall.sh          # KernelSU hook: rollback, then remove staged copies
  payload/
    libjni.so           # patched libbluetooth_jni.so   (tools/inject_payload.py)
    Bluetooth.apk       # patched Bluetooth.apk         (tools/patch_apk.md)
    libseh.so           # patched Seh HAL               (tools/patch_hal.py)
```

`apply.sh`:

1. refuses to continue unless all three payloads exist;
2. copies them to `/data/local/tmp/ultimate-*` (visible in the zygote mount
   namespace, unlike the module staging directory) and checks the copies;
3. verifies that the HAL payload carries the three patched byte patterns at
   `0x7DC8`, `0x19080`, `0x19258`;
4. captures the stock `persist.*` values once, into
   `/data/adb/aptxultimate/stock.env`;
5. bind-mounts the HAL in the default namespace and restarts `audioserver`;
6. bind-mounts the JNI library and the APK inside the zygote mount namespace
   (Bluetooth app processes inherit it);
7. sets the required properties and restarts Bluetooth;
8. starts a watchdog that rolls everything back if Bluetooth is still down
   after 60 s.

Nothing is mounted before the byte checks pass. Run it manually after every
reboot, or tap **Action** in KernelSU (`action.sh` applies when nothing is
mounted and rolls back when something is):

```
su -c 'sh /data/adb/modules/aptxultimate/apply.sh'
su -c 'sh /data/adb/modules/aptxultimate/rollback.sh'
```

There is deliberately no `service.sh`: root is temporary, and applying at boot
would race the root solution.

Zip the directory contents (not the directory itself) and install through
KernelSU → Modules → “+”. After a reboot the mounts are gone; `apply.sh`
re-copies the payloads from `payload/` and mounts them again, so no re-flash is
needed. `/data/adb/aptxultimate/` (outside the module) keeps `stock.env` across
module updates; `uninstall.sh` restores the properties before the module
directory is removed.
