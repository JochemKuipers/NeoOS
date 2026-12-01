# neoos-osk

System split on-screen keyboard for NeoOS Game Mode.

- **Display:** Wayland `zwlr_layer_shell_v1` on `gamescope-0` (two ARGB pods)
- **Inject:** `gamescope_input_method` (UTF-8) with `/dev/uinput` fallback
- **Pad:** evdev grab on AYN Odin2 Gamepad while visible
- **IPC:** unix socket `/run/neoos-osk.sock` (`show` / `hide` / `toggle` / …)

## Build (cross from x86_64)

```bash
just build-osk-arm   # → packages/neoos-osk/dist/aarch64/neoos-osk (Containerfile COPY)
# or:
cargo build --release --target aarch64-unknown-linux-gnu
```

Requires `aarch64-linux-gnu-gcc` (see `.cargo/config.toml`).
`just build-image` / `build-lab` / `build-image-desktop` run this via
`rebuild-frontends` so the image never ships a stale dist binary.

## Lab

```bash
export XDG_RUNTIME_DIR=/run/user/0 WAYLAND_DISPLAY=gamescope-0
neoos-osk daemon
neoos-osk show
```

Phase 0 notes: [`docs/osk/phase0-findings.md`](../../docs/osk/phase0-findings.md).

## Layouts

JSON under `layouts/` (QWERTY first). Layers: letters, letters_shift, symbols, symbols2, nav.
