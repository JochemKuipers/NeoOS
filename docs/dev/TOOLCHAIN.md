# Local toolchain

Host packages and CLIs for NeoOS development. Run `just doctor` to see what is
missing on your machine.

## Required for day-to-day

| Tool | Why | Install (CachyOS / Arch) |
|---|---|---|
| `just` | Task runner (`Justfile`) | `pacman -S just` |
| `git` + submodule support | NeoStation pin | `pacman -S git` |
| Python 3.11+ | Unit tests, installer helpers | `pacman -S python` |
| `ruff` | Python format + lint | `pacman -S ruff` |
| Rust stable + `rustfmt` + `clippy` | `neoos-osk` | `rustup` component add |
| `aarch64-linux-gnu-gcc` | Cross-link OSK for Odin | `pacman -S aarch64-linux-gnu-gcc` |
| .NET SDK 10 | Image Writer (Avalonia) | `pacman -S dotnet-sdk` (or Microsoft package) |
| `shellcheck` | Shell analysis (`just lint`) | `pacman -S shellcheck` |

CSharpier is a **repo-local** .NET tool (`.config/dotnet-tools.json`). `just lint`
runs `dotnet tool restore` then `dotnet csharpier format`.

## Strongly recommended

| Tool | Why |
|---|---|
| Flutter / Dart SDK | NeoStation fork builds & `dart analyze` |
| `docker` / `podman` + `buildx` | `just build-image` (linux/arm64) |
| `qemu-user-static` / binfmt | amd64 → arm64 container builds |
| Kirby SSH (`NEOOS_KIRBY`) | Default NeoStation arm64 rebuild before image bake |
| SSH client + Tailscale | Lab Odin access (`docs/dev/LAB_DEVICE.md`) |

## Optional

| Tool | Why |
|---|---|
| `flatpak` tooling | Only if touching NeoStation Flatpak packaging |
| `ilspycmd` | Inspecting managed assemblies (REA / debugging) |
| `scrcpy` / `adb` | Not primary for Odin Game Mode; handy for side devices |

## Lint entrypoint

```bash
just lint    # format + analyzers; warnings are errors
just doctor  # print toolchain presence
```
