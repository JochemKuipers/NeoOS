# BSP / image build (M2)

## Kernel

See [`vendor/linux-neoos/README.md`](../../vendor/linux-neoos/README.md).
Pin ROCKNIX-derived SM8550 sources with hashes in `manifests/packages.json`.

## bootc image

```bash
just build-image          # rebuild-frontends (OSK+NeoStation) then docker buildx linux/arm64
just build-image-desktop  # same + plasma-desktop (slow under qemu; prefer native arm64)
just build-lab            # NEOOS_LAB=1 — SSH + USB gadget
```

Lab secrets (gitignored): put your pubkey in `lab/authorized_keys`; optional
Wi‑Fi via `lab/wifi.nmconnection` (see `lab/wifi.nmconnection.example`).
`just build-lab` stages both into the image for `root` / `neoos-lab` / NM.

## SD image layout (OpenABL)

MBR (not stranded GPT) — Android `vold` / ABL friendly:

| Part | Label | FS | Role |
|---|---|---|---|
| 1 | `NEOOS` | FAT | ESP: `/KERNEL` Android boot.img, BLS copies, openabl staging |
| 2 | `boot` | ext4 | ostree boot (~1 GiB) |
| 3 | `root` | btrfs | bootc root (remainder; expand on first boot) |

`/KERNEL` = header v0 boot.img: gzipped `Image` + appended DTBs + initramfs;
cmdline leads with `ostree=…`. Built by `mk-neoos-bootimg` / refreshed by
`neoos-bootimg-update` (ADR 0007).

## OpenABL KERNEL sync

After each ostree deploy, `neoos-bootimg-update` regenerates `/KERNEL` on the
ESP. Stub is in-tree; real `mk-neoos-bootimg` lands with the `linux-neoos` pin
([`vendor/linux-neoos/SOURCE.txt`](../../vendor/linux-neoos/SOURCE.txt)).

## Flash path

1. NeoOS Image Writer (or `tools/sd-writer/neoos-write-sd`)
2. OpenABL already on lab Odin 2 — see [OPENABL.md](OPENABL.md)
3. Boot SD → OOBE → `neoos-hwcheck` / `neoos-smoke`
