# Internal install (`neoos-installer`)

On-device installer (NeoStation + Desktop). Milestone **M3**. Only when `/` is
on SD.

## Modes

- **Alongside Android** (default)
- **Existing Linux target** (replace prior Linux region)
- Advanced Linux-only later

## Android size presets

| Preset | Behavior |
|---|---|
| Keep Android large | Maximize Android; NeoOS gets remainder (≥~32 GiB) |
| Balanced | ~50/50 of shrinkable window |
| NeoOS large | Android = max(8 GiB, min viable); rest to NeoOS |
| Custom | Integer GiB in [8 .. max] |

Live preview: Android X → NeoOS Y. Refuse if NeoOS would get &lt; ~32 GiB.
Shrinking userdata **factory-resets Android apps/data**. Does **not** flash
OpenABL / ABL.

```bash
neoos-installer --preview --preset balanced
neoos-installer --apply --yes --preset balanced --carry minimal
# then: power off → remove SD → power on (internal). SD stays recovery.
```

OOBE (NeoStation): step **Install to internal storage?** is **skipped by default**.
Same flow later under **Settings → NeoOS System** (row only when booted from SD).
Carry-over choices: `none` | `minimal` (NeoStation + Wi‑Fi + SSH) | `full` (home).
After a non-`none` carry, optional **Format SD for game storage** (skip default):
queues a wipe of the installer SD; once booted from internal,
**Settings → NeoOS System → Format SD for games** runs it (`ext4` / `NEOOS_GAMES`).
Cannot format while still booted from that SD.

Apply path (Armada-derived): detect UFS with `userdata` last → shrink → create
`NEOOS` (ESP) + `NEOOS_BOOT` + `NEOOS_ROOT` (btrfs) → ostree copy of the booted
deployment → stage BSP modules/firmware + live session units → finalize
appliance (`seatd`, `neoos-kill-splash`, linger, `neoos-session-boot`,
`composefs=no`) → repack OpenABL `/KERNEL` with new UUIDs.

Internal Game Mode must not depend on a lab `/usr` overlay. Image bakes enable
`seatd` + kill-splash + global session-boot; the installer re-asserts that on
the target so a clean SD→UFS install boots NeoStation on every device.

## After install

- Keep SD as recovery
- Verify bootc deployments + `neoos-bootimg-update` KERNEL sync
- Document rollback / ABL recovery (`UNINSTALL CFW` abandons internal CFW region)
