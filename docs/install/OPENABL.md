# OpenABL install (brick risk)

OpenABL replaces the stock Android bootloader path so Linux can boot on AYN
Odin 2 / Thor. **Incorrect flashing can brick the device.**

## Before you flash

1. Charge the device (>50%).
2. Backup Android (apps/data you care about).
3. Backup ABL partitions: `abl_a` and `abl_b` (keep copies off-device).
4. Read current OpenABL docs for your exact model revision.
5. Prefer SD boot for first NeoOS bring-up before internal install.

## High-level flow

1. Unlock / enter EDL or fastboot as required by OpenABL docs.
2. Flash OpenABL per upstream instructions.
3. Write NeoOS image to SD with NeoOS Image Writer (manufacturer → device → download + flash), or documented Etcher fallback.
4. Boot Linux from SD (device-specific key combo; often Vol− for boot menu).
5. Only after SD Game Mode is stable: run on-device `neoos-installer` for internal.

## Recovery

- Keep SD as recovery media after internal install.
- Restore `abl_a`/`abl_b` from your backup if bootloader is damaged.
- If KERNEL sync fails after an OS update, restore `KERNEL.BAK` on the ESP
  (see ADR 0007) and roll back the ostree deployment.

## Agent / lab note

OpenABL flash and ABL restore are **human-gated**. The agent will not perform
them without explicit confirmation.
