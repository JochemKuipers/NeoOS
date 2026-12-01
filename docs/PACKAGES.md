# Package inventory

Machine-readable twin: [`../manifests/packages.json`](../manifests/packages.json).

## First-party

| Package | Role | Milestone |
|---|---|---|
| `neoos-neostation` | Native NeoStation RPM (`--game-mode`) | M1 |
| `neoos-osk` | Wayland split OSK overlay (`gamescope-0`) | M2 |
| `neoos-host` | D-Bus privileged ops for shell settings | M1 |
| `neoos-session-select` | Switch Game Mode ↔ Desktop; boot default | M1 |
| `neoos-run-windows` | Launch EXE via FEX + Proton | M1 |
| `neoos-import-windows` | Installer/EXE → prefix → library entry | M1 |
| `neoos-imager` / Image Writer | Host GUI: download-by-device + SD write | M2 |
| `neoos-installer` | SD → internal; Android size presets (lab apply done) | M3 |
| `neoos-bootimg-update` | Regenerate `/KERNEL` after bootc deploy | M2 |
| `neoos-hwcheck` / `neoos-smoke` | Lab health / smoke | M2 |
| Device overlays | `odin2`, `thor` | M2 / M5 |
| Companion routing | Overlay / dock output | M4 |

## MVP stack (image)

gamescope, gamescope-session-plus, Mesa Turnip, Plasma, SDDM/autologin,
PipeWire, gnome-keyring + libsecret (NeoStation CredentialStore),
InputPlumber (Armada SSC-patched RPM under `packages/rpms/`),
hexagonrpc + libssc + `neoos-ssc` / `dsp_a` mount (Odin 2 gyro),
NetworkManager, BlueZ, udisks2 + fs tools,
linux-neoos + firmware, OpenABL docs, ALSA UCM, RetroArch + core set,
PPSSPP, DuckStation/RA PS1, mGBA/SameBoy, bsnes/Mesen, FEX, Proton ARM64,
Dolphin FM, Konsole, Firefox/Chromium,
Armada initrd splash rebranded to NeoOS (Anta wordmark on `#000611`).

Lab note: Fedora PipeWire units skip `root`; NeoOS ships
`pipewire*.service.d/neoos-allow-root.conf` so early uid-0 Game Mode still
gets audio until a dedicated session user is default.

## Soon

Dolphin emu, Azahar, melonDS/RA NDS, Flycast, MangoHud, Heroic, Steam,
cifs-utils, nfs-utils, rclone, OpenSSH (**off**), krdp (**off**),
Tailscale (**off**), RGB helpers.

Desktop (`NEOOS_DESKTOP=1`): Plasma + `kscreen` / `plasma-nm` / `bluedevil` /
Discover + Flatpak (Flathub) for **user apps** — NeoStation session stays
native RPM.

## Later / optional

Cemu / PS2-class, Lutris, Sunshine/Moonlight, online NeoOS cloud sync.

## Never

Steam Game Mode UI, ROCKNIX/Batocera branding, illegal BIOS packs,
NeoStation as AppImage/Flatpak session.
