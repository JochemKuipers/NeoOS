# Image post-process

| Script | Role |
|---|---|
| `make-bootimg.sh` | Mount disk.raw, pack `/KERNEL`, copy to FAT ESP |
| `finalize-neoos-image.sh` | GPT→MBR, label `NEOOS`, optional `openabl/` staging |

Both need **root** (`losetup`/`mount`). Run after `bootc`/`podman` produces `disk.raw`.

The baked root partition stays small on purpose. On first boot,
`neoos-growroot` (`cloud-utils-growpart` + `resize2fs`) expands the last
partition to fill the SD (or internal disk). Clean installs do not need a
full-size `disk.raw`.

Kernel/DTBs come from `vendor/linux-neoos/boot/` once pinned (see `SOURCE.txt`).
