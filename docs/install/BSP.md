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

After each ostree deploy, `neoos-bootimg-update.service` rewrites `/KERNEL`
cmdline only (unpack existing OpenABL image — same as the installer). Cold
fallback packs Armada `Image` + `initramfs` from `/usr/lib/neoos/boot/` with
BSP DTBs under `/usr/lib/neoos/dtb/qcom/`. Never packs Fedora BLS initrd
(zstd → oversized → OpenABL “boot image can’t be verified”). Previous image
is kept as `KERNEL.BAK`.

```bash
neoos-bootimg-update --dry-run
neoos-bootimg-update                 # writes /boot/efi/KERNEL + KERNEL.BAK
neoos-bootimg-rollback --dry-run
neoos-bootimg-rollback               # restore KERNEL.BAK (pair with bootc rollback)
```

Needs `mkbootimg` (`android-tools` in the image). Full update+rollback lab
check: deploy a second ostree, reboot, confirm new KERNEL; `bootc rollback` +
`neoos-bootimg-rollback` if the new kernel fails.

## Flash path

1. NeoOS Image Writer (or `tools/sd-writer/neoos-write-sd`)
2. OpenABL already on lab Odin 2 — see [OPENABL.md](OPENABL.md)
3. Boot SD → OOBE → `neoos-hwcheck` / `neoos-smoke`
