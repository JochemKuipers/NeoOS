# AGENTS.md — NeoOS

Instructions for coding agents (Cursor and others). Prefer this file plus
`.cursor/rules/*.mdc` over reinventing product decisions.

## What this is

**NeoOS** — SteamOS-*shaped* aarch64 appliance for AYN handhelds.

| | |
|---|---|
| Primary HW | AYN Odin 2 (SM8550) |
| Next | AYN Thor (dual-screen) |
| Base | Fedora bootc + ROCKNIX-*derived* BSP (pinned, not runtime-depend on Armada) |
| Game Mode | **NeoStation** native RPM in gamescope — **not** Steam UI |
| License | NeoOS GPL-2.0-or-later; NeoStation submodule GPL-3.0 |

Workspace root is this repo. NeoStation lives at `frontends/neostation/` (git submodule → `JochemKuipers/neostation-frontend`).

## Hard product rules

- NeoStation is the shell. Steam/Heroic are store/launch clients only.
- No AppImage/Flatpak as the Game Mode frontend.
- No Valve trademarks / Steam Game Mode UI assets as NeoOS branding.
- No ROCKNIX branding or CC BY-NC-SA artwork.
- Remote (SSH, desktop remote, Tailscale) **off by default** on public images.
- No shared default password; **SteamOS-shaped OS OOBE** in NeoStation Game Mode (language → timezone → Wi‑Fi → password → optional updates/Tailscale → storage hint) before the app library wizard. See `docs/fork/NEOSTATION_FIRSTBOOT.md`.
- Devices path: `devices/<company>/<device>/` (e.g. `devices/ayn/odin2`) with `device.json`; `image_slug` = `<manufacturer>-<device>` (e.g. `ayn-odin2`).

## Architecture pointers

- ADRs: `docs/adr/` (start at `0001`–`0011`; NeoStation Wayland = 0011)
- Research: `docs/research/RESEARCH_LOG.md`
- Packages: `docs/PACKAGES.md`, `manifests/packages.json`
- Session: `system_files/` + `CLIENTCMD=/usr/bin/neostation --game-mode`
- Updates on OpenABL: bootc **plus** `neoos-bootimg-update` (KERNEL sync) — see ADR 0007
- Image Writer: `tools/sd-writer` (Avalonia GUI; manufacturer → device → download → write)
- Lab access: `docs/dev/LAB_DEVICE.md` — local Cursor + Tailscale/LAN; keys in gitignored `lab/`

## Milestones (do not skip ahead of hardware)

- **M0–M1**: in-repo (docs, session, host stubs, fork `--game-mode`) — **no device required**
- **M2**: flashable image, Image Writer finish, OpenABL — **needs Odin 2**
- **M3+**: appliance features; **M5** needs Thor

When stuck on hardware: ask the user for the device; do not invent BSP numbers.

## Commands

```bash
just doctor   # toolchain presence
just lint     # format + analyzers (warnings as errors)
just test
dotnet build -c Release tools/sd-writer/NeoOS.ImageWriter.csproj
dotnet run --project tools/sd-writer/NeoOS.ImageWriter.csproj
git submodule update --init --recursive
```

Host toolchain: `docs/dev/TOOLCHAIN.md`. CSharpier is a local `dotnet` tool; shell lint uses `shellcheck`.

## Git

- Conventional commits: `feat`, `fix`, `chore`, `docs`, `refactor`, `test`
- **Do not commit unless the user asks**
- Do not commit `lab/authorized_keys`, secrets, or large `.img` artifacts
- Submodule changes: commit in `frontends/neostation` first when pushing fork work, then bump the pin here

## Safety

- OpenABL / ABL restore = **human-gated** (brick risk). Agent must not flash ABL without explicit confirmation.
- Prefer non-destructive lab ops; say when reboot/redeploy is coming.

## Style

- Smallest change that works (ponytail / YAGNI).
- Prefer latest stable deps, Actions, and base images (see `.cursor/rules/keep-deps-current.mdc`).
- Update ADRs / NOTICE / PACKAGES when architecture or redistributed blobs change.
- **Lint/format**: always format and run analyzers; treat warnings as errors (see `.cursor/rules/lint-format-warnings.mdc`). `just lint` when available.
