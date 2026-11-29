#!/usr/bin/bash
# Build Flutter Linux release for packaging into neoos-neostation.
# Requires flutter on PATH. Run from repo root or packages/neostation.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
FE="$ROOT/frontends/neostation"
OUT="$ROOT/out/neostation"

if [[ ! -d "$FE" ]]; then
  echo "Missing submodule: $FE (git submodule update --init)" >&2
  exit 1
fi

command -v flutter >/dev/null || {
  echo "flutter not found on PATH" >&2
  exit 1
}

cd "$FE"
flutter pub get
flutter build linux --release

BUNDLE=$(echo build/linux/*/release/bundle)
mkdir -p "$OUT"
rm -rf "$OUT/bundle"
cp -a "$BUNDLE" "$OUT/bundle"
# Ensure game-mode capable binary name
ln -sfn neostation "$OUT/bundle/neostation" 2>/dev/null || true
echo "Built $OUT/bundle — install as /usr/bin/neostation (+ libs/data from bundle)"
