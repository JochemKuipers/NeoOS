# Image post-process

| Script | Role |
|---|---|
| `make-bootimg.sh` | Mount disk.raw, pack `/KERNEL`, copy to FAT ESP |
| `finalize-neoos-image.sh` | GPT→MBR, label `NEOOS`, optional `openabl/` staging |

Both need **root** (`losetup`/`mount`). Run after `bootc`/`podman` produces `disk.raw`.

Kernel/DTBs come from `vendor/linux-neoos/boot/` once pinned (see `SOURCE.txt`).
