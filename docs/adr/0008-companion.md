# ADR 0008: Companion — overlay first, Thor dock later

## Status

Accepted

## Context

Need FPS/performance quick panel matching NeoStation design. Odin 2 is
single-panel; Thor has a bottom screen that may be free or owned by dual-screen
emulation.

## Decision

- Companion UI lives in the NeoStation fork (same design system).
- **Odin 2 / always:** overlay toggled by global shortcut (default QuickAccess2/Back).
- **Thor:** dock on bottom when free; hide dock when emu owns bottom; same shortcut → overlay.
- NeoOS only routes output / input bindings via InputPlumber + `neoos-host`.

## Consequences

- M4 delivers overlay; M5 delivers Thor dock + emu dual-screen interaction.
- Binding confirmed on hardware; fallback chord `Select+Y` if Back conflicts.
