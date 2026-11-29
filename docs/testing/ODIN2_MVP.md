# Odin 2 MVP hardware checklist

**Device needed:** AYN Odin 2. In-repo M2 stubs are ready; ask when you can
flash OpenABL + SD and leave the device on LAN/Tailscale for lab SSH.

1. Backup Android; OpenABL backup + flash (human).
2. SD Writer → verify image → boot NeoOS.
3. Game Mode: NeoStation visible, pad, Wi‑Fi, audio, suspend/resume.
4. Nested emu launch/return; custom Windows or Proton smoke.
5. Desktop + Return to NeoStation; boot-to-desktop setting round-trip.
6. Remote still off by default; enable SSH once, then disable.
7. Internal install with size preset; reboot internal; SD recovery works.
8. OS update + rollback (including KERNEL.BAK path).

Lab: see `docs/dev/LAB_DEVICE.md`.
