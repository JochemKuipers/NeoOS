# Odin 2 MVP hardware checklist

Live baseline: [`ODIN2_LAB_BASELINE.md`](ODIN2_LAB_BASELINE.md). Lab dumps:
`lab/odin2-baseline/` (gitignored).

## Android-side (done)

- [x] ADB + Magisk Shell root (`su -c`)
- [x] ABL `abl_a`/`abl_b` backup off-device (identical 1 MiB ELF dumps)
- [x] Partition map / slot `_a` / lock state captured
- [x] OpenABL **v1.2** SM8550 flashed to both slots (Magisk `dd`; verified)
- [x] First OpenABL menu + Android boot confirmed (ADB up, slot `_a`)

## Linux preflight on device (ROCKNIX, done)

- [x] USB gadget SSH reachable (`169.254.170.2`)
- [x] GPU/DRM nodes present (`/dev/dri/card0`, `renderD128`)
- [x] Built-in gamepad enumerates (`AYN Odin2 Gamepad`)
- [x] Audio devices enumerate (`AYN-Odin2` ALSA)
- [x] Wi-Fi/BT firmware load confirmed; Wi-Fi unblock path works
- [x] Suspend interfaces available (`mem`, `s2idle/deep`)
- [x] Sleep policy: `MemorySleepMode=s2idle` + BT rfkill sleep hook + wake ledger (Armada-derived; overnight drain still TBD)

## NeoOS bring-up

1. [x] Produce NeoOS SD (bootc + OpenABL `/KERNEL`); boot to TTY (`root` / `neoos`).
2. [x] Display + built-in pad OK on NeoOS; audio after BSP firmware path.
3. [x] BSP: Armada `7.2.6` Image + initramfs; `composefs=0`; USB host + Wi‑Fi (NM-wifi) working.
4. [x] Lab SSH (`root@` LAN) + console quiet (`kernel.printk`).
5. [x] Game Mode: Turnip + gamescope on DSI-1 @ 60 FPS. Armada initrd splash rebranded to NeoOS; `neoos-gamemode` pkills `@armada-splash` before gamescope. Session `sessions.d/neoos` with `GAMESCOPE_STEAM=0` (NeoStation is not Steam UI). Flutter linux-arm NeoStation running on device (`--game-mode`). Baked into Containerfile (`packages/neostation/bundle`); live SD persists via usr overlay + `/etc` session.
6. [~] Nested launch OK; `neoos-emu-bridge` + nestopia/`nestest.nes` smoke; FEX+Proton still open.
7. [x] Desktop + Return to NeoStation; boot-to-desktop setting round-trip.
   `neoos-session-select` switches `neoos-gamemode` ↔ `neoos-desktop` (Plasma);
   `neoos-session-boot` honours `default-session`; Return desktop launcher shipped.
   Lab: Plasma installed live; image bake needs `NEOOS_DESKTOP=1` / `just build-image-desktop`.
8. Remote off by default on public images; lab SSH OK.
9. Internal install with size preset; reboot internal; SD recovery works.
10. OS update + rollback (including `KERNEL.BAK` path).

Lab SSH notes: see [`LAB_DEVICE.md`](../dev/LAB_DEVICE.md).

### Boot splash (Armada drawer)

- Armada initrd `armada-splash` rebranded to NeoOS via
  [`tools/image/rebrand-armada-splash-initrd.sh`](../../tools/image/rebrand-armada-splash-initrd.sh)
  (fakeroot cpio pack; wired from [`make-bootimg.sh`](../../tools/image/make-bootimg.sh)).
  Sail uses stock `KillMode=none` + `@argv0`; `neoos-gamemode` pkills the drawer
  before gamescope. Recovery: pristine Armada initrd or
  [`strip-armada-splash-initrd.sh`](../../tools/image/strip-armada-splash-initrd.sh).
- `getty@tty1` masked; cmdline keeps `quiet` + `vt.global_cursor_default=0`.
- **Quiet escape:** hold **Vol↑+Vol↓** ≥1s during splash → verbose getty.
