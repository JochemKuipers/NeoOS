#!/usr/bin/bash
# Strip Armada initrd splash (holds DRM master past switch-root via KillMode=none).
# Usage: strip-armada-splash-initrd.sh <in-initrd> <out-initrd>
#
# ponytail: delete splash for NeoOS; NeoOS-branded splash can replace assets later
# without bringing back KillMode=none DRM hold.
set -euo pipefail

IN="${1:?usage: $0 <in-initrd> <out-initrd>}"
OUT="${2:?usage: $0 <in-initrd> <out-initrd>}"
[[ -f "$IN" ]] || { echo "missing $IN" >&2; exit 1; }

WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT

python3 - "$IN" "$WORK" <<'PY'
import sys
inp, work = sys.argv[1], sys.argv[2]
data = open(inp, "rb").read()
# Early uncompressed cpio ends at first TRAILER!!!
mark = b"TRAILER!!!"
t = data.find(mark)
if t < 0:
    raise SystemExit("no early cpio TRAILER in initrd")
end = t + len(mark)
# 4-byte align pad after trailer
while end < len(data) and data[end] == 0:
    end += 1
open(f"{work}/early.cpio", "wb").write(data[:end])
open(f"{work}/inner.bin", "wb").write(data[end:])
print(f"early={end} inner={len(data)-end}")
PY

# Inner is zstd cpio (Armada 7.2.6)
if ! zstd -q -t "$WORK/inner.bin" 2>/dev/null; then
  echo "strip-armada-splash: expected zstd inner cpio" >&2
  exit 1
fi
zstd -d -q -c "$WORK/inner.bin" >"$WORK/inner.cpio"
mkdir -p "$WORK/root"
# Extract; GNU cpio
( cd "$WORK/root" && cpio -id --quiet <"$WORK/inner.cpio" )

rm -f \
  "$WORK/root/usr/libexec/armada/armada-splash" \
  "$WORK/root/usr/libexec/armada/armada-splash-launcher" \
  "$WORK/root/usr/lib/systemd/system/armada-splash-initrd.service" \
  "$WORK/root/usr/lib/systemd/system/initrd.target.wants/armada-splash-initrd.service" \
  "$WORK/root/usr/lib/systemd/system/dracut-pre-mount.service.d/armada-splash.conf"
rm -rf \
  "$WORK/root/usr/share/armada/splash" \
  "$WORK/root/usr/lib/dracut/modules.d/91armada-splash"

# Repack newc cpio + zstd
( cd "$WORK/root" && find . -print0 | cpio -o0 -H newc --quiet ) >"$WORK/inner-stripped.cpio"
zstd -q -f -o "$WORK/inner-stripped.zst" "$WORK/inner-stripped.cpio"
cat "$WORK/early.cpio" "$WORK/inner-stripped.zst" >"$OUT"
echo "strip-armada-splash: wrote $OUT ($(stat -c%s "$OUT") bytes; was $(stat -c%s "$IN"))"
