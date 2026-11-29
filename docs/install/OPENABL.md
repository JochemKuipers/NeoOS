# OpenABL install (brick risk)

OpenABL replaces the stock Android bootloader path so Linux can boot on AYN
Odin 2 / Thor. **Incorrect flashing can brick the device.**

Upstream: [OpenHandheldCollective/OpenABL](https://github.com/OpenHandheldCollective/OpenABL)
(GPL-3.0-or-later). Use the **SM8550** image for Odin 2 / Thor (not Thor Lite).

## Before you flash

1. Charge the device (>50%).
2. Backup Android (apps/data you care about).
3. Backup ABL partitions: `abl_a` and `abl_b` (keep copies off-device).
4. Match chipset: Odin 2 = **SM8550** only.
5. Prefer SD boot for first NeoOS bring-up before internal install.

## Lab flash path (Magisk root / ADB)

Does **not** require a fastboot unlock. Stock ABL can be written back the same way.

```bash
# verify release checksum, then:
adb push abl_signed-SM8550.elf /data/local/tmp/openabl-SM8550.elf
adb shell 'su -c "
  for p in abl_a abl_b; do
    dd if=/dev/zero of=/dev/block/by-name/\$p bs=4096 count=256 conv=fsync
    dd if=/data/local/tmp/openabl-SM8550.elf of=/dev/block/by-name/\$p bs=4096 conv=fsync
  done; sync"'
```

Read back and compare SHA-256 of the first `stat -c%s` bytes to the release
`.sha256` file before rebooting.

Alternate: copy `openabl/SM8550` from a ROCKNIX/Armada SD image and run
`backup_abl.sh` / `flash_abl.sh` via Odin Settings → Run script as Root, or
`fastboot flash abl_a|abl_b` if already in the bootloader.

## After flash

1. Hold **Vol−** at power-on (or `adb reboot bootloader`) → OpenABL menu.
2. Set **Device model** to Odin 2 (Vol± / Power).
3. **Boot mode**: Android until a NeoOS (or other) SD image is ready; then Linux.
4. **Boot source**: SD card (or Auto) for first Linux bring-up.
5. **Start**.

| Held at power-on | Effect |
|---|---|
| Nothing | Selected boot mode |
| Vol− | OpenABL menu |
| Vol+ | Android (when boot mode is Linux) |

## Recovery

- Restore stock `abl_a`/`abl_b` from your backup (same `dd` path as flash).
- Lab Odin 2: see `lab/odin2-baseline/openabl/RESTORE.md`.
- EDL (9008) + flat build if ABL is damaged and Android will not start.
- If KERNEL sync fails after an OS update, restore `KERNEL.BAK` on the ESP
  (see ADR 0007) and roll back the ostree deployment.

## Agent / lab note

OpenABL flash and ABL restore are **human-gated**. The agent will not perform
them without explicit confirmation in the current turn.
