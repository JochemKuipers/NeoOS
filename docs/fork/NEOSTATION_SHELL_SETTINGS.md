# NeoOS shell settings (in NeoStation)

SteamOS-shaped **System** category, shown only when `neoos-host` reports NeoOS.

## Shipped (M3 start)

| Row | Host API |
|---|---|
| Wi‑Fi scan / status | `ListWifi` |
| Switch to Desktop | `SwitchSession desktop` |
| Boot into Game Mode / Desktop | `SetDefaultSession` |
| SSH / Desktop remote / Tailscale | `SetRemote` (default off) |
| Restart / Shut down | `Reboot` / `PowerOff` |

UI: `NeoOsSystemSettingsContent` in Settings side menu (`AppLocale.neoosSystem`).

## Next in this milestone

- Display brightness / refresh (device sysfs via host)
- Performance (TDP / frame limit) + Companion shared profiles
- Controllers remap (InputPlumber profiles)
- Storage defaults + format SD
- In-shell emu options (deeper)
- SMB/NFS/WebDAV sync panels
