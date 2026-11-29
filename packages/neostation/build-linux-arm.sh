#!/usr/bin/bash
# Build NeoStation Flutter linux-arm64 bundle via docker (qemu on x86_64).
# Output: out/neostation/bundle/ — native RPM installs this as /usr/bin/neostation (+ data/lib).
#
# Requires: docker, qemu-user-static-binfmt, image neoos-flutter-arm:3.47.9
#   (see packages/neostation/Dockerfile.flutter-arm)
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
FE="$ROOT/frontends/neostation"
OUT="$ROOT/out/neostation"
IMG="${NEOOS_FLUTTER_ARM_IMAGE:-neoos-flutter-arm:3.47.9}"
DOCKERFILE="$ROOT/packages/neostation/Dockerfile.flutter-arm"

[[ -d "$FE" ]] || { echo "missing submodule $FE" >&2; exit 1; }

if ! docker image inspect "$IMG" >/dev/null 2>&1; then
  echo "building $IMG..."
  docker buildx build --platform linux/arm64 --load -t "$IMG" -f "$DOCKERFILE" "$ROOT/packages/neostation"
fi

mkdir -p "$OUT"
# Sync sources into a build context on fast storage when available
SRC="${NEOOS_NEOSTATION_BUILD_SRC:-/mnt/storage/neoos-lab/neostation-arm-build/src}"
mkdir -p "$(dirname "$SRC")"
rsync -a --delete \
  --exclude build --exclude .dart_tool --exclude .cache --exclude release \
  --exclude '*.AppImage' --exclude '.git' \
  "$FE"/ "$SRC"/

# Prefer GitHub MDK release over flaky SourceForge nightlies (fvp cmake).
FVP_DEPS_URL="${FVP_DEPS_URL:-https://github.com/wang-bin/mdk-sdk/releases/download/v0.40.1}"
FVP_DEPS_SHA256="${FVP_DEPS_SHA256:-684fe45e46cba74785339af7dd2f470fc9e8a6f74675da36b6d10b4f372fdaca}"

echo "flutter build linux --release (linux/arm64 under $IMG)..."
docker run --rm --platform linux/arm64 \
  -v "$SRC:/src:rw" \
  -v "$OUT:/out:rw" \
  -w /src \
  -e TRY_SYSTEM_LIBS_FIRST=1 \
  -e "FVP_DEPS_URL=$FVP_DEPS_URL" \
  -e "FVP_DEPS_SHA256=$FVP_DEPS_SHA256" \
  "$IMG" \
  bash -ec '
    set -euo pipefail
    flutter config --no-analytics
    flutter precache --linux
    flutter pub get
    flutter build linux --release
    rm -rf /out/bundle
    cp -a build/linux/arm64/release/bundle /out/bundle
    ls -lah /out/bundle/neostation
  '
echo "Built $OUT/bundle"
