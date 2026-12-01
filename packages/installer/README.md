# neoos-installer

On-device SD → internal installer with Android size presets.
See `docs/install/INTERNAL_INSTALL.md` and ADR 0009.

```bash
# Offline size math
./neoos-installer --preview --preset balanced --userdata-total-gib 200 --android-used-gib 10

# Live (from SD): plan then install. Shrinks userdata → factory-resets Android apps/data.
neoos-installer --preview --preset balanced
neoos-installer --apply --yes --preset balanced --carry minimal

# Armada-compatible subcommands
neoos-installer detect --json
neoos-installer preflight
neoos-installer install --userdata-gib 64 -y
```

- Presets: `neoos_installer_presets.py` (unit-tested)
- Carry-over: `neoos_installer_carry.py` — `--carry none|minimal|full`
  (`minimal` = NeoStation + Wi‑Fi + SSH; no games/ROMs)
- SD→games: `neoos_installer_sd_format.py` — `--format-sd` queues wipe; after
  internal boot, `FormatSdApply` makes one `ext4` volume labeled `NEOOS_GAMES`
- Apply: `neoos_installer_apply.py` (Armada-derived partition + ostree copy +
  BSP/session staging + appliance finalize + OpenABL `/KERNEL` rewrite)
- Finalize always enables `seatd`, `neoos-kill-splash`, user linger, and
  `neoos-session-boot` so Game Mode works without a lab `/usr` overlay
- OOBE: NeoStation step skipped by default; Install → preset → carry → apply
- After success: power off, remove SD, boot internal. SD remains recovery.
