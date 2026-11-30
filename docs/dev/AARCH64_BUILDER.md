# Native aarch64 image builder

For NeoOS disk images, use a native ARM64 builder (Y700/DroidSpaces, Graviton,
Ampere, Kirby Lenovo Debian tablet, etc.) to avoid qemu and host namespace mismatches.

## Lab: Kirby (`192.168.7.2`)

Lenovo Debian aarch64 tablet used as the **Flutter linux-arm64** builder for
NeoStation (Flutter 3.50+ under `~/flutter`). Typical flow from the NeoOS
dev machine:

```bash
rsync -az --delete --exclude .dart_tool/ --exclude build/ --exclude .git/ \
  frontends/neostation/ jochem@192.168.7.2:~/build/neostation/
ssh jochem@192.168.7.2 'export PATH="$HOME/flutter/bin:$PATH"
  cd ~/build/neostation && flutter build linux --release
  tar -C build/linux/arm64/release -czf /tmp/neostation-arm64-bundle.tgz bundle'
scp jochem@192.168.7.2:/tmp/neostation-arm64-bundle.tgz /tmp/
# stage for Containerfile
mkdir -p out/neostation packages/neostation
tar -C out/neostation -xzf /tmp/neostation-arm64-bundle.tgz
rm -rf packages/neostation/bundle && cp -a out/neostation/bundle packages/neostation/bundle
# deploy to Odin lab device
scp /tmp/neostation-arm64-bundle.tgz root@192.168.2.38:/tmp/
ssh root@192.168.2.38 'tar -C /usr/lib/neostation --strip-components=1 -xzf /tmp/neostation-arm64-bundle.tgz'
```

Image/`podman` builds can also run on Kirby when disk and podman are set up;
prefer that over qemu on x86.

## Why

On x86 hosts, qemu + nested container tooling hits slowdowns and occasional
`bootc`/mount namespace errors. Native ARM64 removes that class of failures.

## Prereqs

- ARM64 Linux environment with:
  - `podman` (for bootc / disk.raw)
  - Flutter SDK (for NeoStation linux-arm64 bundle)
  - enough free disk (>= 30 GiB suggested for images; ~2 GiB for Flutter builds)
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

## Finalize deps (Debian/Kirby)

```bash
sudo apt-get install -y fdisk dosfstools cpio mkbootimg kpartx
```

Then:

```bash
sudo tools/image/finalize-neoos-image.sh out/bootc-image/image/disk.raw
# ensure /KERNEL (finalize calls make-bootimg; re-run if cpio/mkbootimg were missing)
sudo tools/image/make-bootimg.sh out/bootc-image/image/disk.raw
```

Lab note (2026-11-30): Kirby produced `localhost/neoos:dev`, then a 10 GiB
`disk.raw` with MBR + labeled ESP `NEOOS` + staged `/KERNEL` (~85 MiB).

## Roadblock after disk.raw

Flashing to a physical SD and **OpenABL** (`abl_a` / `abl_b`) is human-gated
(brick risk). Agent stops here unless you confirm the target disk and OpenABL
step in-session. See [`docs/install/OPENABL.md`](../install/OPENABL.md).

## Notes

- `--rootfs ext4` is currently more robust than btrfs in some loopback setups.
- NeoOS writer still supports catalog/release mode; direct `--image` bypasses
  release URL issues during bring-up.
