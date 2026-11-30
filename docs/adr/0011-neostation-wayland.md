# ADR 0011: NeoStation Wayland client under gamescope

## Status

Accepted (W0 done — X11 shell is intentional until stable gamescope has #2307)

## Context

NeoStation Game Mode today is an **X11 client on gamescope Xwayland `:0`**
(`DISPLAY=:0`). System OSK (`neoos-osk`) is already **Wayland-native** on
`gamescope-0` (`zwlr_layer_shell_v1` + `gamescope_input_method`). Text inject
to NeoStation still relies on uinput (or IME only once NeoStation speaks
text-input).

Flutter Linux embeds X11 by default (`linux/runner` links X11). gamescope
advertises a Wayland server (`wl_compositor`, `xdg_wm_base`, seat, touch)
but **not** `wl_subcompositor` on our current package. Flutter 3.50’s Wayland
GL path requires subsurfaces → black NeoStation window on `gamescope-0`.
Same missing global as [gamescope#2194](https://github.com/ValveSoftware/gamescope/issues/2194);
fixed upstream in [PR #2307](https://github.com/ValveSoftware/gamescope/pull/2307)
(merged, not yet in `3.16.31` / `3.17.0`). See
[`docs/fork/NEOSTATION_WAYLAND_W0.md`](../fork/NEOSTATION_WAYLAND_W0.md).

## Decision

Keep NeoStation `--game-mode` on **X11/Xwayland** as the shipping client.
OSK / overlays stay Wayland-native on `gamescope-0` — that split is enough;
there is no product need to rush the shell onto Wayland.

**Wait for stable** gamescope that includes
[#2307](https://github.com/ValveSoftware/gamescope/pull/2307)
(`wlr_subcompositor`). Do not fork gamescope or use Flutter software
rendering for Game Mode. Periodic revisit checklist:
[`NEOSTATION_WAYLAND_W0.md`](../fork/NEOSTATION_WAYLAND_W0.md#periodic-check-parked).
Lab opt-in `NEOOS_SHELL_WAYLAND=1` stays for re-tests only.

### Phases

| Phase | Goal | Exit criteria |
|---|---|---|
| **W0** | Spike | **Done.** Env path works; **GPU UI blocked** (no `wl_subcompositor`). Shell stays X11; findings in `NEOSTATION_WAYLAND_W0.md` |
| **W1** | Session default | Blocked on gamescope/Flutter subsurface story; then prefer Wayland in session/wrapper |
| **W2** | Input + OSK | Focused fields accept `gamescope_input_method` commits (drop uinput dependency for NeoStation typing); Game Mode `NeoOskHost` IPC show/hide for any `TextField` |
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
