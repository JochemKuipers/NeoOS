# Image post-process

| Script | Role |
|---|---|
| `make-bootimg.sh` | Mount disk.raw, pack `/KERNEL`, copy to FAT ESP |
| `finalize-neoos-image.sh` | GPT→MBR, label `NEOOS`, optional `openabl/` staging |
| `neoos-build-id.sh` | Unique `<gitsha>-<UTC>` for `NEOOS_BUILD_ID` |
| `require-fresh-container.sh` | Fail if `localhost/neoos:<tag>` is old/unstamped |
| `prune-old-builds.sh` | Delete `disk.raw.*` backups + unstamped tags |

Both need **root** (`losetup`/`mount`). Run after `bootc`/`podman` produces `disk.raw`.

`just build-raw-image` / `flash-local-image` call `require-fresh-container.sh` so a
cached Nov-era `localhost/neoos:lab` cannot become the SD/internal image again.
Escape hatch: `NEOOS_ALLOW_STALE=1`.

The baked root partition stays small on purpose. On first boot,
`neoos-growroot` (`cloud-utils-growpart` + `resize2fs`) expands the last
partition to fill the SD (or internal disk). Clean installs do not need a
full-size `disk.raw`.

Kernel/DTBs come from `vendor/linux-neoos/boot/` once pinned (see `SOURCE.txt`).
