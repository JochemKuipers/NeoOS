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

# Cross-build neoos-osk → packages/neoos-osk/dist/aarch64/ (Containerfile COPY)
build-osk-arm:
    #!/usr/bin/bash
    set -euo pipefail
    cd packages/neoos-osk
    cargo build --release --target aarch64-unknown-linux-gnu
    mkdir -p dist/aarch64
    install -m755 target/aarch64-unknown-linux-gnu/release/neoos-osk dist/aarch64/neoos-osk
    echo "staged packages/neoos-osk/dist/aarch64/neoos-osk ($(du -h dist/aarch64/neoos-osk | cut -f1))"

# Download pinned GE-Proton aarch64 into packages/proton/dist (gitignored)
fetch-proton-ge:
    bash tools/image/fetch-proton-ge.sh

# Copy out/neostation/bundle → packages/neostation/bundle for Containerfile
# Prefer `just rebuild-frontends` — this alone does not compile.
stage-neostation-bundle:
    #!/usr/bin/bash
    set -euo pipefail
    src=out/neostation/bundle
    dst=packages/neostation/bundle
    test -x "$src/neostation" || { echo "missing $src — run just rebuild-frontends" >&2; exit 1; }
    rm -rf "$dst"
    mkdir -p "$(dirname "$dst")"
    cp -a "$src" "$dst"
    echo "staged $dst ($(du -sh "$dst" | cut -f1))"

# Native Flutter linux-arm64 on Kirby lab tablet (see docs/dev/AARCH64_BUILDER.md)
# USB gadget 192.168.7.2 or Wi-Fi kirby.local / 192.168.2.29
kirby := env("NEOOS_KIRBY", "jochem@192.168.2.29")
# kirby (default, fast) | qemu (docker build-linux-arm.sh)
neostation-builder := env("NEOOS_NEOSTATION_BUILD", "kirby")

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
    # Fail closed: refuse a bundle that lacks NeoOS fork markers
    test -f packages/neostation/bundle/lib/libapp.so
    test -x packages/neostation/bundle/neostation
    strings packages/neostation/bundle/lib/libapp.so | grep -q NeoOsHostService
    strings packages/neostation/bundle/lib/libapp.so | grep -q os_firstboot
    grep -q neoos packages/neostation/bundle/data/flutter_assets/version.json
    echo "bundle ready under packages/neostation/bundle ($(cat packages/neostation/bundle/data/flutter_assets/version.json))"

# Recompile NeoStation + OSK into Containerfile staging dirs (required before image bake).
# ponytail: drop once CI publishes signed arm64 release artifacts we can pin.
rebuild-frontends: build-osk-arm
    #!/usr/bin/bash
    set -euo pipefail
    case "{{neostation-builder}}" in
      kirby)
        just pull-neostation-kirby
        ;;
      qemu)
        just build-neostation-arm
        just stage-neostation-bundle
        ;;
      *)
        echo "NEOOS_NEOSTATION_BUILD must be kirby or qemu (got {{neostation-builder}})" >&2
        exit 1
        ;;
    esac
    test -x packages/neoos-osk/dist/aarch64/neoos-osk
    test -x packages/neostation/bundle/neostation
    echo "rebuild-frontends ok (osk + neostation staged)"

# Shared: unique build id for container labels / os-release BUILD_ID.
_neoos-build-id := `bash tools/image/neoos-build-id.sh`

# Build bootc container (docker buildx + qemu on amd64 — keep slim; Plasma = NEOOS_DESKTOP=1)
build-image: rebuild-frontends
    #!/usr/bin/env bash
    set -euo pipefail
    bid="$(bash tools/image/neoos-build-id.sh)"
    : > lab-authorized_keys
    : > lab-wifi.nmconnection
    trap 'rm -f lab-authorized_keys lab-wifi.nmconnection' EXIT
    docker buildx build --platform linux/arm64 --load -t localhost/neoos:dev \
      --build-arg "NEOOS_BUILD_ID=${bid}" -f Containerfile .
    mkdir -p out/bootc-image
    printf '%s\n' "$bid" >out/bootc-image/last-build-id-dev.txt

# Full Plasma (slow under qemu — prefer native arm64)
build-image-desktop: rebuild-frontends
    #!/usr/bin/env bash
    set -euo pipefail
    bid="$(bash tools/image/neoos-build-id.sh)"
    : > lab-authorized_keys
    : > lab-wifi.nmconnection
    trap 'rm -f lab-authorized_keys lab-wifi.nmconnection' EXIT
    docker buildx build --platform linux/arm64 --load -t localhost/neoos:desktop \
      --build-arg NEOOS_DESKTOP=1 \
      --build-arg "NEOOS_BUILD_ID=${bid}" -f Containerfile .
    mkdir -p out/bootc-image
    printf '%s\n' "$bid" >out/bootc-image/last-build-id-desktop.txt

# Lab image flavor (sshd + USB gadget + root:neoos; needs lab/authorized_keys)
build-lab: rebuild-frontends
    #!/usr/bin/env bash
    set -euo pipefail
    bid="$(bash tools/image/neoos-build-id.sh)"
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
      --build-arg NEOOS_LAB=1 \
      --build-arg "NEOOS_BUILD_ID=${bid}" -f Containerfile .
    mkdir -p out/bootc-image
    printf '%s\n' "$bid" >out/bootc-image/last-build-id-lab.txt

# Syntax-check image / bootimg scripts
check-image:
    bash -n system_files/usr/libexec/neoos/mk-neoos-bootimg
    bash -n system_files/usr/libexec/neoos/neoos-bootimg-update
    bash -n tools/image/make-bootimg.sh
    bash -n tools/image/rebrand-armada-splash-initrd.sh
    bash -n tools/image/finalize-neoos-image.sh
    bash -n tools/image/neoos-build-id.sh
    bash -n tools/image/require-fresh-container.sh
    bash -n tools/image/prune-old-builds.sh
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

# Drop disk.raw backups + unstamped localhost/neoos images
prune-builds:
    bash tools/image/prune-old-builds.sh --containers

# Build raw disk image from local bootc container (native arm64 preferred).
# Tag: NEOOS_IMAGE_TAG=lab|dev|desktop (default lab).
# Refuses stale/unstamped tags unless NEOOS_ALLOW_STALE=1.
build-raw-image:
    #!/usr/bin/env bash
    set -euo pipefail
    tag="${NEOOS_IMAGE_TAG:-lab}"
    bash tools/image/require-fresh-container.sh "$tag"
    # Never accumulate disk.raw.prev / .bak next to a new bake
    bash tools/image/prune-old-builds.sh
    sudo podman pull quay.io/centos-bootc/bootc-image-builder:latest
    mkdir -p out/bootc-image/image
    # Replace live raw atomically after bake — wipe first so a failed run cannot
    # leave a mix of old GPT + new metadata.
    sudo rm -f out/bootc-image/image/disk.raw out/bootc-image/image/disk.raw.*
    sudo podman run --rm --privileged --network=host \
      --security-opt label=disable \
      -v "$(pwd)/out/bootc-image:/output" \
      -v /var/lib/containers/storage:/var/lib/containers/storage \
      quay.io/centos-bootc/bootc-image-builder:latest \
      --type raw --rootfs ext4 --use-librepo=True \
      "localhost/neoos:${tag}"
    bid=$(podman inspect "localhost/neoos:${tag}" --format json 2>/dev/null \
      | python3 -c 'import json,sys; d=json.load(sys.stdin); print((d[0] if isinstance(d,list) else d).get("Config",{}).get("Labels",{}) or {}).get("org.neoos.build_id","")' \
      || true)
    printf '%s\n' "${bid:-unknown}" >"out/bootc-image/last-build-id-${tag}.txt"
    echo "build-raw-image: disk.raw from localhost/neoos:${tag} build_id=${bid:-unknown}"

# Finalize and flash local raw image to SD (refuses stale container first)
flash-local-image RAW DISK:
    #!/usr/bin/env bash
    set -euo pipefail
    tag="${NEOOS_IMAGE_TAG:-lab}"
    bash tools/image/require-fresh-container.sh "$tag"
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
      system_files/usr/libexec/neoos/neoos-ssc \
      system_files/usr/libexec/neoos/neoos-soc0-overlay \
      system_files/usr/libexec/neoos/neoos-growroot \
      system_files/etc/neoos-usr-overlay.sh \
      tools/image/make-bootimg.sh \
      tools/image/rebrand-armada-splash-initrd.sh \
      tools/image/finalize-neoos-image.sh \
      tools/sd-writer/neoos-write-sd \
      packages/installer/neoos-installer \
      packages/neostation/build.sh \
      packages/neostation/build-linux-arm.sh \
      tools/image/fetch-proton-ge.sh \
      system_files/usr/bin/neoos-run-windows \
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
