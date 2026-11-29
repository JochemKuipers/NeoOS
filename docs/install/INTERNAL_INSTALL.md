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
Shrinking userdata **factory-resets Android apps/data**.

## After install

- Keep SD as recovery
- Verify bootc deployments + `neoos-bootimg-update` KERNEL sync
- Document rollback / ABL recovery
