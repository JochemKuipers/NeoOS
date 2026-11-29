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

## On-screen keyboard

System overlay: **`neoos-osk`** (Wayland layer-shell on `gamescope-0`,
`gamescope_input_method` + uinput). NeoStation `NeoOskTextField` /
`NeoOskShell` only IPC `show`/`hide` — no in-process Flutter board.
See `docs/osk/phase0-findings.md` and `packages/neoos-osk/`.

## Wayland port (shell client)

**Today:** NeoStation Game Mode is X11 on gamescope Xwayland (`DISPLAY=:0`).

**Plan:** native Wayland client on `gamescope-0` — see **ADR 0011**.

| Phase | Summary |
|---|---|
| W0 | Spike: Flutter window on `WAYLAND_DISPLAY=gamescope-0` |
| W1 | Session default Wayland for `--game-mode` |
| W2 | OSK via `gamescope_input_method` (no uinput for shell fields) |
| W3 | Nested launch + Odin quirks; Xwayland not required for the shell |

Until W1, keep shipping the X11 embedder; do not block M2 image work on W0–W3.

## Firstboot (OS OOBE)

SteamOS-shaped Game Mode wizard **before** the app library SetupWizard:
welcome → language → Wi‑Fi → timezone → password → updates (optional) →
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
- M2: flashable image + system `neoos-osk`; Wayland shell port **W0** can start in parallel (ADR 0011)
- M3: full shell / scrapers / Windows UI / emu bridges; aim **W1–W2** if Odin validation allows
- M4–M5: Companion + Thor; **W3** polish
