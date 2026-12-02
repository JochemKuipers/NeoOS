#!/usr/bin/bash
# Convert a GPT bootc disk.raw → MBR NeoOS SD image and stage OpenABL bits.
# Usage: finalize-neoos-image.sh <disk.raw> [--openabl-dir <dir>]
#
# Needs root for losetup/mount. ponytail: MBR rewrite mirrors Armada (Android vold).
set -euo pipefail

RAW="${1:?usage: finalize-neoos-image.sh <disk.raw>}"
shift || true
OPENABL_DIR=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --openabl-dir) OPENABL_DIR=$2; shift 2 ;;
    *) echo "unknown: $1" >&2; exit 2 ;;
  esac
done

[[ -f "$RAW" ]] || { echo "missing $RAW" >&2; exit 1; }
[[ "$(id -u)" -eq 0 ]] || { echo "run as root (losetup/mount)" >&2; exit 1; }

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
MAKE_BOOTIMG="${SCRIPT_DIR}/make-bootimg.sh"

# Capture GPT layout then rewrite as DOS/MBR (c=FAT, da=Linux)
mapfile -t PARTS < <(sfdisk -J "$RAW" | python3 -c '
import json,sys
d=json.load(sys.stdin)["partitiontable"]["partitions"]
for p in d:
    print(p["start"], p["size"], p.get("name",""))
')
[[ ${#PARTS[@]} -ge 3 ]] || { echo "need ≥3 partitions" >&2; exit 1; }

read -r S1 Z1 _ <<<"${PARTS[0]}"
read -r S2 Z2 _ <<<"${PARTS[1]}"
read -r S3 Z3 _ <<<"${PARTS[2]}"

# Zero GPT headers (primary + backup approx)
dd if=/dev/zero of="$RAW" bs=512 seek=1 count=33 conv=notrunc status=none
SZ=$(blockdev --getsz "$RAW" 2>/dev/null || python3 -c "import os; print(os.path.getsize('$RAW')//512)")
dd if=/dev/zero of="$RAW" bs=512 seek=$((SZ - 33)) count=33 conv=notrunc status=none

sfdisk --force "$RAW" <<EOF
label: dos
${S1},${Z1},c
${S2},${Z2},da
${S3},${Z3},da
EOF

# Relabel FAT ESP
LOOP=$(losetup -fP --show "$RAW")
trap 'umount /tmp/neoos-esp 2>/dev/null||true; losetup -d "$LOOP" 2>/dev/null||true' EXIT
mkdir -p /tmp/neoos-esp
# Wait for partition nodes (some hosts need partx after -P).
P1="${LOOP}p1"
for _ in 1 2 3 4 5 6 7 8 9 10; do
  [[ -b "$P1" ]] && break
  partx -u "$LOOP" 2>/dev/null || true
  sleep 0.2
  [[ -b "$P1" ]] || P1="${LOOP}1"
done
[[ -b "$P1" ]] || { echo "finalize: no partition node for $LOOP" >&2; exit 1; }
fatlabel "$P1" NEOOS 2>/dev/null || true

# Do NOT keep ESP mounted across make-bootimg: that script losetups the same
# raw again and mounts p1 itself. Two mounts of one FAT = corrupt KERNEL
# (dirent size set, cluster chain empty → EIO on read).
if [[ -n "$OPENABL_DIR" && -d "$OPENABL_DIR" ]]; then
  mount "$P1" /tmp/neoos-esp
  mkdir -p /tmp/neoos-esp/openabl
  cp -a "$OPENABL_DIR"/. /tmp/neoos-esp/openabl/
  umount /tmp/neoos-esp
fi

if [[ -x "$MAKE_BOOTIMG" ]]; then
  "$MAKE_BOOTIMG" "$RAW" || echo "finalize: make-bootimg deferred (no deploy yet)"
fi

# OpenABL lists \EFI\BOOT\BOOTAA64.EFI alongside /KERNEL; Fedora's EFI stub
# steals the menu and boots the wrong stack. Keep ESP = KERNEL only.
mount "$P1" /tmp/neoos-esp
rm -rf /tmp/neoos-esp/EFI
sync
umount /tmp/neoos-esp
losetup -d "$LOOP"
trap - EXIT
echo "finalize-neoos-image: MBR + NEOOS label on $RAW"
