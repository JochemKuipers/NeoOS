# Research log

Checked **2026-11-29** against project sites, READMEs, and GitHub. Decisions
landed in ADRs; this file is the evidence trail.

## Peer projects

| Project | Base | Frontend | Updates | SM8550 / dual-screen | Notes |
|---|---|---|---|---|---|
| Armada | Fedora bootc + ROCKNIX BSP | Steam + KDE | bootc OTA | Odin 2 + Thor | Closest OS shape; Steam-as-shell |
| Pocknix | Mutable Arch ARM | Steam + Plasma Mobile | pacman | Odin 2; Thor beta | Proves ARM64 Steam + Proton |
| Thorch | Arch bring-up | Plasma | Experimental | Thor-first | USB gadget patterns |
| Kettle | SteamOS deckard + RAUC | Steam Game Mode | A/B | Best Thor dual-screen docs | Trademark / Steam-first |
| ROCKNIX | Immutable JELOS fork | ES-class | Image replace | Canonical SM8550 BSP | GPL code; branding NC |
| ChimeraOS | Arch + frzr | gamescope + Steam | frzr A/B | x86_64 | `gamescope-session-plus` MIT |
| Bazzite / OGUI | Fedora Atomic | Steam or OGUI | ostree | x86_64 | Swap-frontend prior art |

## Hardware (Odin 2 / Thor)

- SoC SM8550/QCS8550; GPU → Mesa Turnip.
- Boot via **OpenABL** (backup `abl_a`/`abl_b` before flash).
- Kernel: ROCKNIX-derived ~7.2 + device DTs — not mainline-only.
- Firmware: proprietary Qualcomm — NOTICE required.
- Thor: top primary; bottom needs lease/nested compositor.

## Compatibility runtime

- Armada: FEX + CachyOS Proton 11 on SM8550.
- Pocknix: native ARM64 Steam; Proton ARM auto-select.
- GE-Proton publishes `GE-Proton*-aarch64.tar.gz` (WIP / YMMV; 32-bit weak).

## Install floors (Armada installer)

- Android userdata minimum ≈ **8 GiB**.
- Linux root minimum ≈ **32 GiB** (two bootc deployments + OTA headroom).
- Shrinking Android userdata factory-resets Android apps/data.

## Updates on ABL

- Stock bootc BLS/GRUB is insufficient on Android Bootloader devices.
- Armada regenerates Android-style `/KERNEL` boot.img after deployment
  (`armada-bootimg-update`, `.KERNEL.new`, `KERNEL.BAK`).
- NeoOS must ship an equivalent (`neoos-bootimg-update`).

## Remote desktop

- Prefer Plasma **KRDP** (RDP) over krfb (VNC) for Wayland.

## Scrapers

- SteamGridDB API v2 + per-user keys; attribute; local cache.
- TheGamesDB: project-owned API key via forum request.
- ScreenScraper: existing NeoStation path.

## What we adopt vs avoid

**Adopt:** ROCKNIX GPL BSP (rebuilt/pinned); OpenABL; Fedora bootc;
gamescope-session-plus; FEX/Proton packaging ideas; Kettle/Armada dual-screen
approaches; Armada bootimg sync pattern.

**Avoid:** Forking Armada/Kettle to gut Steam; mutable-only base; ROCKNIX
branding; Valve UI/trademarks; AppImage NeoStation; illegal BIOS packs.
