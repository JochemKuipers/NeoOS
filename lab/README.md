# Lab secrets (gitignored)

| File | Purpose |
|---|---|
| `authorized_keys` | SSH pubkeys for `root` / `neoos-lab` (`just build-lab`) |
| `wifi.nmconnection` | Optional Wi‑Fi profile for lab images — copy from `wifi.nmconnection.example` |

Never commit private keys, passwords, or filled-in `.nmconnection` files.
See `docs/dev/LAB_DEVICE.md`.
