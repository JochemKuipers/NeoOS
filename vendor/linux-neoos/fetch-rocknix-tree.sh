#!/usr/bin/bash
# Sparse-clone ROCKNIX SM8550 linux tree at the SOURCE.txt pin (build host).
# Does not vendor the full distribution — only checks out device linux/ + patches.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
# shellcheck disable=SC1091
PIN=$(awk '/^\| Commit \|/{getline; print}' "$ROOT/SOURCE.txt" 2>/dev/null || true)
PIN=$(grep -oE '[0-9a-f]{40}' "$ROOT/SOURCE.txt" | head -1)
[[ -n "$PIN" ]] || { echo "no commit in SOURCE.txt" >&2; exit 1; }

DEST="${1:-$ROOT/upstream-rocknix}"
if [[ ! -d "$DEST/.git" ]]; then
  git clone --filter=blob:none --sparse \
    https://github.com/ROCKNIX/distribution.git "$DEST"
fi
cd "$DEST"
git fetch --depth 1 origin "$PIN"
git checkout "$PIN"
git sparse-checkout set --skip-checks \
  projects/ROCKNIX/devices/SM8550/linux \
  projects/ROCKNIX/devices/SM8550/patches \
  projects/ROCKNIX/devices/SM8550/options
echo "Checked out SM8550 linux @ $PIN → $DEST"
echo "Next: follow ROCKNIX SM8550 kernel build; copy Image + dtbs to $ROOT/boot/"
