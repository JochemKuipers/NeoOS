# NeoOS developer tasks

default:
    @just --list

# Init / update NeoStation submodule
submodule:
    git submodule update --init --recursive

# Syntax-check session select stub
check-session:
    bash -n system_files/usr/bin/neoos-session-select
    test -f system_files/usr/share/gamescope-session-plus/sessions.d/neoos

# Unit tests (M1 stubs)
test:
    python3 -m unittest discover -s tests/unit -p 'test_*.py' -v

# Flutter Linux build for NeoStation RPM (host arch; needs flutter on PATH)
build-neostation:
    packages/neostation/build.sh

# Flutter linux-arm64 via docker/qemu (NeoOS Odin target)
build-neostation-arm:
    packages/neostation/build-linux-arm.sh

# Copy out/neostation/bundle → packages/neostation/bundle for Containerfile
stage-neostation-bundle:
    #!/usr/bin/bash
    set -euo pipefail
    src=out/neostation/bundle
    dst=packages/neostation/bundle
    test -x "$src/neostation" || { echo "missing $src — run just build-neostation-arm or just pull-neostation-kirby" >&2; exit 1; }
    rm -rf "$dst"
    mkdir -p "$(dirname "$dst")"
    cp -a "$src" "$dst"
    echo "staged $dst ($(du -sh "$dst" | cut -f1))"

# Native Flutter linux-arm64 on Kirby lab tablet (see docs/dev/AARCH64_BUILDER.md)
kirby := env("NEOOS_KIRBY", "jochem@192.168.7.2")

pull-neostation-kirby:
    #!/usr/bin/bash
    set -euo pipefail
    rsync -az --delete --exclude .dart_tool/ --exclude build/ --exclude .git/ \
      frontends/neostation/ {{kirby}}:~/build/neostation/
    ssh {{kirby}} 'export PATH="$HOME/flutter/bin:$PATH"
      mkdir -p ~/build/neostation
      cd ~/build/neostation && flutter pub get && flutter build linux --release
      tar -C build/linux/arm64/release -czf /tmp/neostation-arm64-bundle.tgz bundle'
    scp {{kirby}}:/tmp/neostation-arm64-bundle.tgz /tmp/neostation-arm64-bundle.tgz
    rm -rf out/neostation && mkdir -p out/neostation
    tar -C out/neostation -xzf /tmp/neostation-arm64-bundle.tgz
    just stage-neostation-bundle
    echo "bundle ready under packages/neostation/bundle"
# Build bootc container (docker buildx + qemu on amd64 — keep slim; Plasma = NEOOS_DESKTOP=1)
build-image: stage-neostation-bundle
    #!/usr/bin/env bash
    set -euo pipefail
    : > lab-authorized_keys
    : > lab-wifi.nmconnection
    trap 'rm -f lab-authorized_keys lab-wifi.nmconnection' EXIT
    docker buildx build --platform linux/arm64 --load -t localhost/neoos:dev -f Containerfile .

# Full Plasma (slow under qemu — prefer native arm64)
build-image-desktop:
    #!/usr/bin/env bash
    set -euo pipefail
    : > lab-authorized_keys
    : > lab-wifi.nmconnection
    trap 'rm -f lab-authorized_keys lab-wifi.nmconnection' EXIT
    docker buildx build --platform linux/arm64 --load -t localhost/neoos:desktop \
      --build-arg NEOOS_DESKTOP=1 -f Containerfile .

# Lab image flavor (sshd + USB gadget + root:neoos; needs lab/authorized_keys)
build-lab: stage-neostation-bundle
    #!/usr/bin/env bash
    set -euo pipefail
    if [[ ! -s lab/authorized_keys ]]; then
      echo "missing lab/authorized_keys — copy your .pub there (gitignored)" >&2
      exit 1
    fi
    cp lab/authorized_keys lab-authorized_keys
    if [[ -s lab/wifi.nmconnection ]]; then
      cp lab/wifi.nmconnection lab-wifi.nmconnection
    else
      : > lab-wifi.nmconnection
      echo "NOTE: lab/wifi.nmconnection missing — Wi-Fi not prebaked" >&2
    fi
    trap 'rm -f lab-authorized_keys lab-wifi.nmconnection' EXIT
    docker buildx build --platform linux/arm64 --load -t localhost/neoos:lab \
      --build-arg NEOOS_LAB=1 -f Containerfile .

# Syntax-check image / bootimg scripts
check-image:
    bash -n system_files/usr/libexec/neoos/mk-neoos-bootimg
    bash -n system_files/usr/libexec/neoos/neoos-bootimg-update
    bash -n tools/image/make-bootimg.sh
    bash -n tools/image/rebrand-armada-splash-initrd.sh
    bash -n tools/image/finalize-neoos-image.sh
    bash -n system_files/usr/libexec/neoos/neoos-verbose-console
    bash -n system_files/usr/bin/neoos-session-select
    bash -n packages/installer/neoos-installer

    test -f system_files/usr/lib/neoos/bootimg-args
    test -f tools/image/neoos-splash-escape.c
    aarch64-linux-gnu-gcc -static -Os -s -o /tmp/neoos-splash-escape.check tools/image/neoos-splash-escape.c
    rm -f /tmp/neoos-splash-escape.check

# Finalize GPT disk.raw → MBR + /KERNEL (root; needs built raw)
finalize-image RAW:
    sudo tools/image/finalize-neoos-image.sh {{RAW}}


# Build raw disk image from local bootc container (native arm64 preferred)
build-raw-image:
    sudo podman pull quay.io/centos-bootc/bootc-image-builder:latest
    mkdir -p out/bootc-image
    sudo podman run --rm --privileged --network=host \
      --security-opt label=disable \
      -v $(pwd)/out/bootc-image:/output \
      -v /var/lib/containers/storage:/var/lib/containers/storage \
      quay.io/centos-bootc/bootc-image-builder:latest \
      --type raw --rootfs ext4 --use-librepo=True \
      localhost/neoos:dev

# Finalize and flash local raw image to SD
flash-local-image RAW DISK:
    sudo tools/image/finalize-neoos-image.sh {{RAW}}
    sudo tools/sd-writer/neoos-write-sd --image {{RAW}} --disk {{DISK}} --yes

# NeoOS Image Writer GUI
imager:
    dotnet run --project tools/sd-writer/NeoOS.ImageWriter.csproj

imager-build:
    dotnet build -c Release tools/sd-writer/NeoOS.ImageWriter.csproj

# Format + lint (warnings as errors). Language tools must be on PATH.
lint:
    #!/usr/bin/bash
    set -euo pipefail
    ruff format packages/installer packages/neoos-host tests/unit
    ruff check packages/installer packages/neoos-host tests/unit
    (cd packages/neoos-osk && cargo fmt --all && cargo clippy --all-targets -- -D warnings)
    dotnet tool restore
    dotnet csharpier format tools/sd-writer
    dotnet build -c Release tools/sd-writer/NeoOS.ImageWriter.csproj --no-restore 2>/dev/null \
      || dotnet build -c Release tools/sd-writer/NeoOS.ImageWriter.csproj
    if command -v dart >/dev/null && [[ -f frontends/neostation/pubspec.yaml ]]; then
      (cd frontends/neostation && dart analyze --fatal-warnings)
    fi
    just check-session
    just check-image
    shellcheck -S warning \
      system_files/usr/bin/neoos-session-select \
      system_files/usr/libexec/neoos/mk-neoos-bootimg \
      system_files/usr/libexec/neoos/neoos-bootimg-update \
      system_files/usr/libexec/neoos/neoos-verbose-console \
      system_files/etc/neoos-usr-overlay.sh \
      tools/image/make-bootimg.sh \
      tools/image/rebrand-armada-splash-initrd.sh \
      tools/image/finalize-neoos-image.sh \
      tools/sd-writer/neoos-write-sd \
      packages/installer/neoos-installer \
      packages/neostation/build.sh \
      packages/neostation/build-linux-arm.sh \
      vendor/linux-neoos/fetch-rocknix-tree.sh
    echo "lint ok"

# Print which local toolchain bits are present (see docs/dev/TOOLCHAIN.md).
doctor:
    #!/usr/bin/bash
    set -euo pipefail
    check() {
      local bin=$1 label=$2
      if command -v "$bin" >/dev/null 2>&1; then
        printf 'OK   %-22s %s\n' "$label" "$(command -v "$bin")"
      else
        printf 'MISS %-22s (%s)\n' "$label" "$bin"
      fi
    }
    check just just
    check git git
    check python3 python3
    check ruff ruff
    check rustc rustc
    check cargo cargo
    check rustfmt rustfmt
    check clippy-driver clippy
    check aarch64-linux-gnu-gcc 'aarch64 cross gcc'
    check dotnet 'dotnet SDK'
    check shellcheck shellcheck
    check dart dart
    check flutter flutter
    check docker docker
    check podman podman
    if [[ -f .config/dotnet-tools.json ]]; then
      dotnet tool restore >/dev/null
      if dotnet csharpier --version >/dev/null 2>&1; then
        printf 'OK   %-22s %s\n' csharpier "$(dotnet csharpier --version)"
      else
        printf 'MISS %-22s (dotnet tool restore)\n' csharpier
      fi
    fi
    echo "See docs/dev/TOOLCHAIN.md"
