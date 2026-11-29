# Odin 2 lab baseline

Captured via ADB and live USB-gadget SSH. Dumps under
`lab/odin2-baseline/` (gitignored).

## Android + bootloader (done)

| Field | Value |
|---|---|
| ADB serial | `f0ed383` |
| Model | Odin2 (`kalama` / SM8550) |
| Android | 13 — `Odin2_V1.0.0.387_20250910_172057_user` |
| Boot slot | `_a` |
| Magisk Shell root | OK (`su -c`) |
| Secure boot / flash.locked | still locked (OpenABL written via Magisk `dd`) |

### Stock ABL backup (pre-flash)

- `abl_a`/`abl_b` → `sde64`/`sde65`, 1 MiB, identical
- sha256 `db5ace2c7557dcb9d5f2a271d6b13857316431546f40693dfd5639900343fe98`
- Files: `lab/odin2-baseline/abl_{a,b}.img`

### OpenABL flash (2026-11-29)

| Item | Value |
|---|---|
| Release | OpenABL **v1.2** |
| Image | `abl_signed-SM8550.elf` (532480 bytes) |
| sha256 | `2a2808d12f2d494ddd2c39093bbffa90bc43402050be1a87baf6a4c37c830163` |
| Slots | `abl_a` + `abl_b` zeroed then written; readback MATCH |
| Restore | `lab/odin2-baseline/openabl/RESTORE.md` |

## ROCKNIX live hardware baseline (USB gadget SSH)

Connection path:

- Host side: `enp19s0f3u1` / `169.254.170.1`
- Device side: `gadget` / `169.254.170.2`
- SSH: key-based configured (`/storage/.ssh/authorized_keys`)

Snapshot file: `lab/odin2-baseline/rocknix-baseline.txt`

Observed:

- Display stack present: `/dev/dri/card0`, `/dev/dri/renderD128`
- DRM connector: `card0-DSI-1=connected`, HDMI/DP disconnected
- Input: `AYN Odin2 Gamepad` detected + gpio paddles + haptics
- Audio: ALSA card `AYN-Odin2`, playback devices listed
- Suspend capability exposed: `/sys/power/state` includes `mem`
- Wi-Fi 7 device (`ath12k/wcn7850`) and BT firmware loaded
- Wi-Fi was initially soft-blocked; unblocked via `rfkill unblock wifi`
- Post-unblock state: `wlan0` disconnected (radio enabled, not associated)

## Current blocker

NeoOS SD image generation path is still blocked (release download URL mismatch and
local `bootc install` runtime issues). Device-side Linux path itself is healthy.
