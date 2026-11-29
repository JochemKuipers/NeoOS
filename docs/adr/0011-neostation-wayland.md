# ADR 0011: NeoStation Wayland client under gamescope

## Status

Proposed

## Context

NeoStation Game Mode today is an **X11 client on gamescope Xwayland `:0`**
(`DISPLAY=:0`). System OSK (`neoos-osk`) is already **Wayland-native** on
`gamescope-0` (`zwlr_layer_shell_v1` + `gamescope_input_method`). Text inject
to NeoStation still relies on uinput (or IME only once NeoStation speaks
text-input).

Flutter Linux embeds X11 by default (`linux/runner` links X11). gamescope
advertises a full Wayland server (`wl_compositor`, `xdg_wm_base`, seat,
touch). Running the shell as a native Wayland client removes the Xwayland
hop, aligns with `neoos-osk`, and is the long-term Game Mode shape.

## Decision

Port NeoStation `--game-mode` to **Wayland on `gamescope-0`** as the NeoOS
session client. Keep X11/Xwayland as a lab fallback until the Wayland path
is default on Odin 2.

### Phases

| Phase | Goal | Exit criteria |
|---|---|---|
| **W0** | Spike | Flutter linux-arm64 window on `WAYLAND_DISPLAY=gamescope-0` (xdg-shell); visible above black; touch + pad reach UI; no X11 `DISPLAY` required for Game Mode |
| **W1** | Session default | `sessions.d/neoos` / runner prefer Wayland; document env (`WAYLAND_DISPLAY=gamescope-0`, unset or ignore `DISPLAY` for shell); CI/lab build flags |
| **W2** | Input + OSK | Focused fields accept `gamescope_input_method` commits (drop uinput dependency for NeoStation typing); `NeoOskTextField` still only IPC show/hide |
| **W3** | Nested / polish | Nested emu/Windows launch still returns to NeoStation; orientation / scale quirks on Odin; retire Xwayland *requirement* for Game Mode (Xwayland may remain for Steam/Proton titles) |

### Non-goals (this ADR)

- Rewriting NeoStation UI or leaving gamescope
- Making Desktop Plasma the Game Mode compositor
- Forcing all nested games to Wayland (Xwayland guest stack stays for Windows/Proton as needed)

## Consequences

- Fork embedder / CMake: Wayland backend (Flutter `linux` Wayland or GDK Wayland); NeoOS packaging sets the env in Game Mode only.
- ADR 0002 unchanged on session shape (NeoStation + gamescope-session-plus); this ADR only changes the **client protocol**.
- `neoos-osk` IME becomes the primary inject path once W2 lands; uinput remains emergency fallback.
- Track progress in [`docs/fork/NEOSTATION_GAME_MODE.md`](../fork/NEOSTATION_GAME_MODE.md); device validation on Odin 2 (M2+).

## References

- Phase 0 OSK: [`docs/osk/phase0-findings.md`](../osk/phase0-findings.md)
- Session: ADR 0002
