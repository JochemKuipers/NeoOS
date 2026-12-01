#!/usr/bin/bash
# Rebrand Armada initrd splash to NeoOS (Anta ASP + spinner).
# Same sail as Armada: KillMode=none + @argv0 so the drawer lasts until
# neoos-gamemode pkills it. (Earlier "DRM wedge" was a bad cpio repack /
# sysroot failure hidden under the splash — pristine Armada sails fine.)
# Usage: rebrand-armada-splash-initrd.sh <in-initrd> <out-initrd>
set -euo pipefail

IN="${1:?usage: $0 <in-initrd> <out-initrd>}"
OUT="${2:?usage: $0 <in-initrd> <out-initrd>}"
[[ -f "$IN" ]] || { echo "missing $IN" >&2; exit 1; }

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
FONT="${NEOOS_SPLASH_FONT:-$SCRIPT_DIR/assets/Anta-Regular.ttf}"
STATUS_FONT="${NEOOS_SPLASH_STATUS_FONT:-$SCRIPT_DIR/assets/DejaVuSansMono.ttf}"
[[ -f "$FONT" ]] || { echo "rebrand-armada-splash: missing $FONT" >&2; exit 1; }
[[ -f "$STATUS_FONT" ]] || { echo "rebrand-armada-splash: missing $STATUS_FONT" >&2; exit 1; }

WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT

python3 - "$IN" "$WORK" <<'PY'
import sys
inp, work = sys.argv[1], sys.argv[2]
data = open(inp, "rb").read()
mark = b"TRAILER!!!"
t = data.find(mark)
if t < 0:
    raise SystemExit("no early cpio TRAILER in initrd")
end = t + len(mark)
while end < len(data) and data[end] == 0:
    end += 1
open(f"{work}/early.cpio", "wb").write(data[:end])
open(f"{work}/inner.bin", "wb").write(data[end:])
print(f"early={end} inner={len(data)-end}")
PY

if ! zstd -q -t "$WORK/inner.bin" 2>/dev/null; then
  echo "rebrand-armada-splash: expected zstd inner cpio" >&2
  exit 1
fi
zstd -d -q -c "$WORK/inner.bin" >"$WORK/inner.cpio"
mkdir -p "$WORK/root"
# fakeroot keeps ownership/mode faithful across extract+repack (lab sysroot break).
fakeroot bash -c "cd \"$WORK/root\" && cpio -id --quiet <\"$WORK/inner.cpio\""

SPLASH_DIR="$WORK/root/usr/share/armada/splash"
[[ -d "$SPLASH_DIR" ]] || { echo "rebrand-armada-splash: no Armada splash dir in initrd" >&2; exit 1; }
[[ -x "$WORK/root/usr/libexec/armada/armada-splash" ]] || {
  echo "rebrand-armada-splash: armada-splash binary missing" >&2
  exit 1
}

# ASP1 = magic + u32le w/h + RGBA8. Tight NeoOS glyph; drawer centers via --layout group.
python3 - "$FONT" "$SPLASH_DIR/splash.asp" <<'PY'
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

font_path, out = Path(sys.argv[1]), Path(sys.argv[2])
# Bone on transparent — drawer --bg paints #000611 behind.
fg = (245, 240, 230, 255)
font = ImageFont.truetype(str(font_path), 200)
probe = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
bbox = probe.textbbox((0, 0), "NeoOS", font=font)
tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
pad_x, pad_y = 16, 12
canvas = Image.new("RGBA", (tw + pad_x * 2, th + pad_y * 2), (0, 0, 0, 0))
draw = ImageDraw.Draw(canvas)
draw.text((pad_x - bbox[0], pad_y - bbox[1]), "NeoOS", font=font, fill=fg)
w, h = canvas.size
out.write_bytes(b"ASP1" + struct.pack("<II", w, h) + canvas.tobytes("raw", "RGBA"))
print(f"asp1 {w}x{h} NeoOS -> {out} ({out.stat().st_size} bytes)")
PY

# Status/spinner font must cover braille; Armada's Noto mono subset does not.
rm -f "$SPLASH_DIR/font.ttf"
cp -a "$STATUS_FONT" "$SPLASH_DIR/font.ttf"

mkdir -p "$WORK/root/usr/libexec/neoos"
# ASCII status spinner (stb_truetype tofu'd braille).
cat >"$WORK/root/usr/libexec/neoos/neoos-splash-spin" <<'SPIN'
#!/usr/bin/bash
# Writes /run/armada/splash/status; run as @neoos-splash-spin to survive switch-root.
set -u
frames=("|" "/" "-" "\\")
i=0
while true; do
  printf '%s\n' "${frames[i]}" > /run/armada/splash/status
  i=$(( (i + 1) % ${#frames[@]} ))
  sleep 0.25
done
SPIN
chmod 755 "$WORK/root/usr/libexec/neoos/neoos-splash-spin"

# VolUp+VolDown escape hatch (static aarch64; initrd has no python/dd).
ESCAPE_SRC="$SCRIPT_DIR/neoos-splash-escape.c"
ESCAPE_BIN="$WORK/root/usr/libexec/neoos/neoos-splash-escape"
CROSS="${NEOOS_AARCH64_CC:-aarch64-linux-gnu-gcc}"
command -v "$CROSS" >/dev/null || { echo "rebrand-armada-splash: need $CROSS for splash-escape" >&2; exit 1; }
"$CROSS" -static -Os -s -o "$ESCAPE_BIN" "$ESCAPE_SRC"
chmod 755 "$ESCAPE_BIN"

UNIT="$WORK/root/usr/lib/systemd/system/armada-splash-initrd.service"
if [[ -f "$UNIT" ]]; then
  sed -i \
    -e 's/Preparing Armada/Preparing NeoOS/g' \
    -e 's/Preparing NeoStation/Preparing NeoOS/g' \
    -e 's/Description=Armada splash/Description=NeoOS splash (Armada drawer)/g' \
    "$UNIT"
  # Keep stock KillMode=none (continuous sail until Game Mode pkills drawer).
fi

LAUNCHER="$WORK/root/usr/libexec/armada/armada-splash-launcher"
if [[ -f "$LAUNCHER" ]]; then
  # Centered group layout, NeoOS chrome bg, status-line spinner (drawer polls every 250ms).
  cat >"$LAUNCHER" <<'LAUNCH'
#!/usr/bin/bash
# NeoOS splash launcher (Armada DRM drawer, NeoOS branding).
set -u

[[ -r /etc/armada/splash.conf ]] && source /etc/armada/splash.conf

printf '\033[?25l\033[H\033[2J\033[3J' > /dev/tty0 2>/dev/null || true

eval "$(/usr/libexec/armada/device-env)" 2>/dev/null || true

bl="${ARMADA_PRIMARY_BACKLIGHT:+/sys/class/backlight/${ARMADA_PRIMARY_BACKLIGHT}}"
if [[ -z "$bl" ]]; then
    bls=(/sys/class/backlight/*)
    (( ${#bls[@]} == 1 )) && [[ -d "${bls[0]}" ]] && bl="${bls[0]}"
fi
if [[ -n "$bl" && -r "$bl/max_brightness" && -w "$bl/brightness" ]]; then
    printf '%s' "$(( $(cat "$bl/max_brightness") * 3 / 4 ))" > "$bl/brightness" 2>/dev/null || true
fi

case "${ARMADA_PANEL_ORIENTATION:-normal}" in
    right) rot=90 ;;
    left) rot=270 ;;
    upsidedown) rot=180 ;;
    *) rot=0 ;;
esac

for ((i = 0; i < 100; i++)); do
    [[ "$(cat /sys/class/graphics/fb0/name 2>/dev/null)" == msmdrmfb ]] && break
    sleep 0.1
done

backend=(--backend fbdev)
[[ -n "${ARMADA_PRIMARY_CONNECTOR:-}" ]] && backend=(--backend drm --connector "$ARMADA_PRIMARY_CONNECTOR")

argv0=armada-splash
[[ -e /etc/initrd-release ]] && { argv0=@armada-splash; exec 2>>/run/armada/drawer.log; }

mkdir -p /run/armada/splash
# @argv0 so systemd does not reap these at switch-root (same as the drawer).
if [[ -x /usr/libexec/neoos/neoos-splash-spin ]]; then
  if [[ -e /etc/initrd-release ]]; then
    setsid bash -c 'exec -a @neoos-splash-spin /usr/libexec/neoos/neoos-splash-spin' \
      >/dev/null 2>&1 &
  else
    /usr/libexec/neoos/neoos-splash-spin >/dev/null 2>&1 &
  fi
fi

if [[ -x /usr/libexec/neoos/neoos-splash-escape ]]; then
  if [[ -e /etc/initrd-release ]]; then
    setsid bash -c 'exec -a @neoos-splash-escape /usr/libexec/neoos/neoos-splash-escape' \
      >/dev/null 2>&1 &
  else
    /usr/libexec/neoos/neoos-splash-escape >/dev/null 2>&1 &
  fi
fi

read -r -a extra <<<"${ARMADA_SPLASH_ARGS:-}"

exec -a "$argv0" /usr/libexec/armada/armada-splash "${backend[@]}" --rotate "$rot" --keep-vt \
    --layout group \
    --bg 0x000611 \
    --logo-height 160 \
    --text-height 28 \
    --gap 24 \
    --image /usr/share/armada/splash/splash.asp \
    --status /run/armada/splash/status \
    --font /usr/share/armada/splash/font.ttf \
    "${extra[@]}"
LAUNCH
  chmod 755 "$LAUNCHER"
fi

fakeroot bash -c "cd \"$WORK/root\" && find . -print0 | cpio -o0 -H newc --quiet" >"$WORK/inner-rebrand.cpio"
# Match Armada frame style (zstd CLI default XXH64 check).
zstd -q -f -T0 -o "$WORK/inner-rebrand.zst" "$WORK/inner-rebrand.cpio"
cat "$WORK/early.cpio" "$WORK/inner-rebrand.zst" >"$OUT"
echo "rebrand-armada-splash: wrote $OUT ($(stat -c%s "$OUT") bytes; was $(stat -c%s "$IN"))"
