# Emulator bridges + library sync (NeoOS M3)

## Emu bridge

Host: `neoos-emu-bridge --system <id> --rom <path> [--core <path>]`  
Wraps RetroArch (or later standalone) via `neoos-nested-launch` so Game Mode
can return to NeoStation.

NeoStation should call this instead of embedding emulator process trees.

## Sync

Planned backends (off by default until settings enable): SMB, NFS, WebDAV.
Credentials stay in user keyring; no cloud scrape CDN.

## Remote

SSH / KRDP / Tailscale remain **off** on public images (`neoos-host set-remote`).
