# ADR 0002: Game Mode session — NeoStation + gamescope-session-plus

## Status

Accepted

## Context

Product boots to a customized NeoStation fork, not Steam UI. Need a nested
compositor session that can launch emulators and Windows titles and return.

## Decision

- Use **gamescope-session-plus** (`CLIENTCMD=/usr/bin/neostation --game-mode`).
- Package NeoStation as a **native RPM** from the `frontends/neostation` submodule.
- Desktop = KDE Plasma via `neoos-session-select`; Return-to-NeoStation shortcut.
- Default boot session = NeoStation; user may choose Desktop.

## Consequences

- Fork must register as gamescope client (avoid black screen), handle power menu, nested launches.
- No AppImage/Flatpak as the session frontend.
- Steam/Heroic are store clients only, never the shell.
- Client protocol today is Xwayland; native Wayland port is **ADR 0011** (does not change this session layout).
