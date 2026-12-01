# Third-party software

Living inventory of redistributed or required third-party components.
Exact NEVRAs/hashes land in [`../manifests/packages.json`](../manifests/packages.json)
after first image pin.

| Component | Role | License (typical) | Notes |
|---|---|---|---|
| Fedora / bootc / ostree | Base OS, updates | Mixed (Fedora) | aarch64 |
| Mesa Turnip | Adreno GPU | MIT-like | SM8550 |
| linux-neoos (ROCKNIX-derived) | Kernel + DTB | GPL-2.0 | Rebuild + pin; no ROCKNIX branding |
| Qualcomm firmware | Wi‑Fi/BT/GPU/… | Proprietary | NOTICE; not free software |
| Qualcomm SSC sensor data | Gyro/IMU (hexagonrpcd) | Proprietary | `usr/share/neoos/ssc/`; + Android `dsp_a` at runtime |
| hexagonrpc / libssc | ADSP FastRPC + SSC client | GPL-3.0 | Armada/Fedora packages |
| gamescope | Nested compositor | BSD-2-Clause | Game Mode |
| gamescope-session-plus | Session glue | MIT | ChimeraOS lineage |
| KDE Plasma | Desktop | GPL | Fallback session |
| InputPlumber | Controller mapping | GPL-3.0 | Pinned Armada RPM (`packages/rpms/`) w/ SSC patches; pad+paddles+gyro → xbox-elite |
| FEX-Emu | x86/x86_64 on ARM | MIT | Fedora `fex-emu` 2604 in image |
| Proton GE aarch64 / CachyOS Proton | Wine/Proton | BSD-3 + third-party | GE-Proton11-16 pin; `just fetch-proton-ge` |
| RetroArch + cores | Emulation | GPL | Curated set |
| Heroic Games Launcher | Epic/GOG/Amazon | GPL | Store client only |
| Steam (Valve) | Store client | Proprietary | Not shell; trademarks Valve’s |
| NeoStation | Game Mode UI | GPL-3.0 | Submodule |
| ScreenScraper / TGDB / SGDB | Metadata APIs | ToS / API terms | Keys; attribute; local cache |
| OpenABL | Android bootloader | (upstream) | Brick risk; backup ABL |
| Tailscale / OpenSSH / KRDP | Remote | Various | **Off by default** |

Update this table when adding redistributed blobs or changing pins.
