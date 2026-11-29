# NeoStation Game Mode (fork spec)

Submodule: `frontends/neostation` →
[JochemKuipers/neostation-frontend](https://github.com/JochemKuipers/neostation-frontend).

Packaging: `packages/neostation` builds a native RPM. Session sets
`CLIENTCMD=/usr/bin/neostation --game-mode`.

## Required CLI / behavior

| Item | Requirement |
|---|---|
| `--game-mode` | Embedded gamescope client; no desktop window chrome |
| Client registration | Must appear as gamescope client (no black screen) |
| Nested launch | Start emu / Windows title; return to UI on exit |
| Power menu | Sleep, reboot, shutdown, Switch to Desktop |
| Return from Desktop | Launcher + shortcut → `neoos-session-select gamemode` |
| Hide NeoOS panels | When not running on NeoOS, omit OS-only settings |
| Shell settings | `NeoOsSystemSettingsContent` — see `NEOSTATION_SHELL_SETTINGS.md` |

## Shell settings (via `neoos-host`)

Internet/BT, Display/Sound, Power/Performance, Storage (format SD, default
roots by content type), Controllers (remap/profiles), Remote (**off default**),
Saves/Sync (SMB/NFS/WebDAV), System (updates, boot session, factory reset),
Emulators (in-shell options), RGB.

## Scrapers

ScreenScraper → TGDB (retro); SteamGridDB (Windows). Per-field / per-game mix.
See ADR 0006.

## Windows import

Pick EXE or run installer → prefix → library entry → optional SGDB → launch.
Uses `neoos-import-windows` / `neoos-run-windows`.

## Companion

Same design system. Overlay + shortcut always; Thor dock when bottom free.
See ADR 0008.

## Firstboot (OS OOBE)

SteamOS-shaped Game Mode wizard **before** the app library SetupWizard:
welcome → language → timezone → Wi‑Fi → password → updates (optional) →
Tailscale (skip default) → storage hint. See
[`NEOSTATION_FIRSTBOOT.md`](NEOSTATION_FIRSTBOOT.md) and ADR 0010.

## Host integration

Call `neoos-host <Method> [json]` (later: D-Bus `org.neoos.Host`):

- `GetStatus` / `SetRemote` — remote always defaults off
- `SwitchSession` / `SetDefaultSession` — Game Mode ↔ Desktop
- `GetFirstboot` — wizard gate; complete via `neoos-firstboot complete`

Nested child processes: `neoos-nested-launch -- <cmd>…` (wait for exit → return to UI).

## Milestone mapping

- M1: `--game-mode`, nested launch helper, desktop switch pending file + user unit, `neoos-host` CLI contract, firstboot flag
- M3: full shell / scrapers / Windows UI / emu bridges
- M4–M5: Companion + Thor
