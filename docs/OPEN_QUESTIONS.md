# Open questions

Answers as of **2026-11-29**. Full decision text lives in the design plan §11
and ADRs. Hardware-only items stay open until Odin 2 bring-up.

## Resolved

| Topic | Decision |
|---|---|
| Steam aarch64 | Ship as store/launcher only; NeoStation is shell |
| Plasma remote desktop | Prefer KRDP; krfb fallback; off by default |
| Android install floors | Android ≥8 GiB; NeoOS root ≥~32 GiB; Armada-style presets |
| Companion shortcut | QuickAccess2/Back short-press (Thor: AYN); overridable |
| Updates on ABL | bootc **plus** `neoos-bootimg-update` (KERNEL sync) |
| Lab reachability | Local Cursor + Tailscale/LAN (or USB gadget) |

## Partially resolved

| Topic | Status |
|---|---|
| Fedora NEVRAs / Proton pin | FEX **2604-1.fc44** + GE-Proton **11-16** aarch64 pinned; CachyOS after more title smoke |
| SGDB / TGDB ToS | Proceed with keys + attribution; re-check before 1.0; request TGDB project key |

## Needs hardware (Odin 2)

- FPS / suspend-resume quality (userspace: Armada-style `MemorySleepMode=s2idle` + BT `system-sleep` rfkill + wake ledger; measure overnight drain / AOSD)
- Which Proton build wins more titles on Adreno 740

- KRDP aarch64 quirks
- Final Companion binding feel (Back vs chord)
- Real UFS free space after Android system partitions

Not blockers for M0/M1.
