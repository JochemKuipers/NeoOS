# Native aarch64 image builder

For NeoOS disk images, use a native ARM64 builder (Y700/DroidSpaces, Graviton,
Ampere, etc.) to avoid qemu and host namespace mismatches.

## Why

On x86 hosts, qemu + nested container tooling hits slowdowns and occasional
`bootc`/mount namespace errors. Native ARM64 removes that class of failures.

## Prereqs

- ARM64 Linux environment with:
  - `podman`
  - `qemu-user-static` (for target-arch tooling checks)
  - enough free disk (>= 30 GiB suggested)
- Repo checkout with submodules

## Build steps

```bash
# 1) Build NeoOS bootc container
just build-image

# 2) Build raw disk image from that container
sudo podman pull quay.io/centos-bootc/bootc-image-builder:latest
mkdir -p out/bootc-image
sudo podman run --rm --privileged --network=host \
  --security-opt label=disable \
  -v $(pwd)/out/bootc-image:/output \
  -v /var/lib/containers/storage:/var/lib/containers/storage \
  quay.io/centos-bootc/bootc-image-builder:latest \
  --type raw --rootfs ext4 --use-librepo=True \
  localhost/neoos:dev

# output: out/bootc-image/image/disk.raw
```

## OpenABL/SD finalization

```bash
# Convert disk.raw into OpenABL-friendly MBR + stage /KERNEL
sudo tools/image/finalize-neoos-image.sh out/bootc-image/image/disk.raw

# Flash to SD (direct local file mode)
sudo tools/sd-writer/neoos-write-sd --image out/bootc-image/image/disk.raw --disk /dev/sdX --yes
```

## Notes

- `--rootfs ext4` is currently more robust than btrfs in some loopback setups.
- NeoOS writer still supports catalog/release mode; direct `--image` bypasses
  release URL issues during bring-up.
