# NeoStation Wayland W0 findings (Odin 2)

ADR 0011 phase **W0** lab spike on AYN Odin 2 (2026-11-30).

## Verdict

**Shell stays on X11/Xwayland by choice**, not as a temporary hack.

There is no practical reason to force NeoStation onto Wayland while OSK and
other overlays already speak `gamescope-0`. Xwayland for the shell is fine:
same session, pad/touch via gamescope, nested titles still work. Waiting for
gamescope **stable** to ship [#2307](https://github.com/ValveSoftware/gamescope/pull/2307)
is the right move — no software-renderer detour, no gamescope fork.

GPU Wayland for Flutter is **blocked** on current packages by missing
`wl_subcompositor`, not by our wrapper.

## What broke Wayland GL

Flutter 3.50 Linux, when `GDK_BACKEND=wayland`, always picks the
**subsurface** OpenGL presenter. That path requires both:

- `wl_compositor`
- `wl_subcompositor`

gamescope 3.16.31 on the Odin advertises `wl_compositor` + `xdg_wm_base` +
gamescope/wlr extras, but **not** `wl_subcompositor` (`wayland-info`).

Result with `NEOOS_SHELL_WAYLAND=1`:

| Symptom | Cause |
|---|---|
| `Required Wayland globals not available` | Flutter failed to bind `wl_subcompositor` |
| GTK title bar + black view | CSD still drawn; FlView subsurface never attached |
| Dart still logs `shell=wayland`, firstboot, pad | Engine/UI isolate runs; nothing presents |

Software renderer (`FLUTTER_LINUX_RENDERER=software`) can paint via GTK
cairo but then fatals (`Impeller DlText cannot be drawn to a Skia canvas`)
unless Impeller is disabled — unacceptable for Game Mode. Not pursued.

## Proper paths to W1

Same gap as Wine’s Wayland driver under gamescope:
[ValveSoftware/gamescope#2194](https://github.com/ValveSoftware/gamescope/issues/2194).

**Fix merged upstream:** [PR #2307](https://github.com/ValveSoftware/gamescope/pull/2307)
(`wlserver: Support wlr_subcompositor`, merged 2026-10-29). That implements
`wl_subcompositor` via `wlr_subcompositor` — exactly what Flutter 3.50’s
Wayland GL subsurface presenter needs.

| Tree | `wl_subcompositor`? |
|---|---|
| Odin package `gamescope-3.16.31` | No (confirmed via `wayland-info`) |
| Upstream tag `3.17.0` (2026-10-23) | No — tagged before #2307 |
| Upstream `master` (post-#2307) | Yes |

**W1 plan:** when a **stable** gamescope release includes #2307 (after
`3.17.0`), bump the image package, confirm `wayland-info` lists
`wl_subcompositor` on `gamescope-0`, then re-test
`NEOOS_SHELL_WAYLAND=1`. Only then consider defaulting the shell to Wayland.

### Periodic check (parked)

Every so often (e.g. when bumping gamescope / Fedora updates, or monthly
deps pass):

1. Upstream tags after `3.17.0` — does the release note / `wlserver.cpp`
   mention `wlr_subcompositor`?
2. Fedora/`dnf` `gamescope` on aarch64 — version ≥ that tag?
3. On device: `WAYLAND_DISPLAY=gamescope-0 wayland-info | grep subcompositor`

If yes → file a short W1 lab spike. If no → leave X11 shell alone.

## What still works / keep

- X11 Game Mode on Xwayland (default).
- `neoos-osk` and other `gamescope-0` Wayland clients.
- Lab opt-in in `/usr/bin/neostation` for re-testing after gamescope/Flutter
  gains subcompositor support (expect black UI until then).
- Runner guards: no header bar / undecorated / fullscreen in `--game-mode`.

## Lab notes

- Builder: Kirby Debian aarch64 (`192.168.7.2`), Flutter 3.50.1.
- `window_manager` needs `^0.7.1` (nativeapi 0.6.2+) on Dart 3.14.
- Without `org.freedesktop.secrets`, newer bundles can abort on
  `LibsecretError`. Image recipe installs `gnome-keyring` + `libsecret`;
  `neoos-gamemode.service` wants `gnome-keyring-daemon` (separate from Wayland).
