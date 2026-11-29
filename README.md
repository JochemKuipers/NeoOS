# NeoOS

Open-source, SteamOS-shaped appliance for AYN handhelds. Boots to
**[NeoStation](https://github.com/JochemKuipers/neostation-frontend)** as Game
Mode — not Steam UI.

| | |
|---|---|
| **Primary device** | AYN Odin 2 (SM8550) |
| **Next** | AYN Thor (dual-screen) |
| **Base** | Fedora bootc (aarch64) + ROCKNIX-derived device layer |
| **License** | GPL-2.0-or-later (NeoOS); GPL-3.0 (NeoStation submodule) |

## Status

Early foundation (M0). Not yet a flashable public image. Odin 2 bring-up is
the first hardware milestone.

## Highlights

- Read-only root, atomic updates (`bootc` / ostree), Desktop fallback (Plasma)
- Native NeoStation in gamescope (`--game-mode`); FEX + Proton for Windows
- Heroic + Steam as store clients; custom Windows EXE/installer import
- Shell settings, multi-scraper metadata, Companion overlay (planned)
- Remote management **off by default**

## Repo map

```
frontends/neostation/   NeoStation submodule
docs/                   Research, ADRs, install & fork specs
system_files/           Session units and host helpers
packages/               RPM packaging
devices/<company>/<device>/   Overlays + device.json (e.g. ayn/odin2)
tools/sd-writer/        NeoOS Image Writer GUI (download by device)
Containerfile           bootc image recipe
```

## Quick start (developers)

```bash
git clone --recurse-submodules <this-repo>
just --list          # when Justfile targets exist
```

Hardware install docs: [`docs/install/OPENABL.md`](docs/install/OPENABL.md)
(OpenABL brick risk — read before flashing).

## Docs

- [AGENTS.md](AGENTS.md) — instructions for coding agents / future sessions
- [Research log](docs/research/RESEARCH_LOG.md)
- [Architecture decisions](docs/adr/)
- [Package inventory](docs/PACKAGES.md)
- [Open questions](docs/OPEN_QUESTIONS.md)
- [Lab device access](docs/dev/LAB_DEVICE.md)
- [Contributing](CONTRIBUTING.md)
- Cursor rules: `.cursor/rules/`

## Trademark note

NeoOS is not affiliated with Valve, Steam, SteamOS, AYN, or ROCKNIX.
Do not copy Valve or ROCKNIX branding.
