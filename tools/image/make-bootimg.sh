#!/usr/bin/bash
# Assemble OpenABL /KERNEL like Armada post_process/make-bootimg.sh:
#   gzip(BSP Image) + DTBs + Armada initramfs, NeoOS BLS cmdline.
# Usage: make-bootimg.sh <disk.raw|blockdev>
#
# ponytail: stop Frankenstein-ing Fedora initrd; use the pinned Armada
# initramfs that already matches Image 7.2.6 (USB/ADSP bring-up).
set -euo pipefail

RAW="${1:?usage: make-bootimg.sh <disk.raw|blockdev>}"
SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
REPO=$(cd "$SCRIPT_DIR/../.." && pwd)
export NEOOS_LIB="${REPO}/system_files/usr/lib/neoos"
# shellcheck source=/dev/null
source "${NEOOS_LIB}/bootimg-args"
DTB_LIST="${NEOOS_LIB}/supported-dtbs"
MK="${REPO}/system_files/usr/libexec/neoos/mk-neoos-bootimg"
[[ -x "$MK" ]] || chmod +x "$MK"
[[ -r "$DTB_LIST" ]] || { echo "missing $DTB_LIST" >&2; exit 1; }

[[ "$(id -u)" -eq 0 ]] || { echo "run as root" >&2; exit 1; }
[[ -e "$RAW" ]] || { echo "missing $RAW" >&2; exit 1; }

PIN=$(ls -d "$REPO"/vendor/linux-neoos/boot/from-armada-* 2>/dev/null | head -1 || true)
BSP_IMAGE=""
BSP_INITRD=""
if [[ -n "$PIN" ]]; then
  [[ -f "$PIN/Image" ]] && BSP_IMAGE="$PIN/Image"
  [[ -f "$PIN/initramfs-7.2.6.img" ]] && BSP_INITRD="$PIN/initramfs-7.2.6.img"
fi
BSP_DTB="$REPO/vendor/linux-neoos/boot/dtbs"
BSP_MOD=$(ls -d "$REPO"/vendor/linux-neoos/modules/7.2.6 2>/dev/null | head -1 || true)
BSP_FW=$(ls -d "$REPO"/vendor/linux-neoos/firmware 2>/dev/null || true)
# Prefer Armada tree firmware when present (lab clone)
if [[ -d /mnt/storage/neoos-lab/armada/system_files/usr/lib/firmware/qcom/sm8550/ayn/odin2 ]]; then
  ARMADA_FW=/mnt/storage/neoos-lab/armada/system_files/usr/lib/firmware
else
  ARMADA_FW=""
fi

[[ -n "$BSP_IMAGE" && -f "$BSP_IMAGE" ]] || { echo "make-bootimg: missing Armada Image pin under vendor/linux-neoos/boot/from-armada-*" >&2; exit 1; }
[[ -n "$BSP_INITRD" && -f "$BSP_INITRD" ]] || { echo "make-bootimg: missing Armada initramfs pin" >&2; exit 1; }
[[ -d "$BSP_DTB" ]] || { echo "make-bootimg: missing $BSP_DTB" >&2; exit 1; }

WORK=$(mktemp -d)
if [[ -b "$RAW" ]]; then
  LOOP="$RAW"
  trap 'umount "$WORK/p1" 2>/dev/null||true; umount "$WORK/p2" 2>/dev/null||true; umount "$WORK/p3" 2>/dev/null||true; rm -rf "$WORK"' EXIT
else
  LOOP=$(losetup -fP --show "$RAW")
  trap 'umount "$WORK/p1" 2>/dev/null||true; umount "$WORK/p2" 2>/dev/null||true; umount "$WORK/p3" 2>/dev/null||true; losetup -d "$LOOP" 2>/dev/null||true; rm -rf "$WORK"' EXIT
fi
mkdir -p "$WORK/p1" "$WORK/p2" "$WORK/p3"
P1="${LOOP}p1"; P2="${LOOP}p2"; P3="${LOOP}p3"
[[ -b "$P1" ]] || { P1="${LOOP}1"; P2="${LOOP}2"; P3="${LOOP}3"; }

mount "$P2" "$WORK/p2"
DEPLOY=""
for d in "$WORK/p2/ostree"/default-*; do
  [[ -e "$d" ]] || continue
  DEPLOY=$(basename "$d")
  break
done
[[ -n "$DEPLOY" ]] || { echo "make-bootimg: no ostree deploy yet"; exit 0; }
BLS=$(neoos_default_bls_entry "$WORK/p2")
[[ -n "$BLS" ]] || { echo "make-bootimg: no BLS"; exit 1; }

# BLS options + one NeoOS necessity: composefs=0. We layer BSP modules/firmware
# into the deploy dir; with composefs on, ostree mounts the committed image and
# those files are invisible → ADSP never loads → USB-C host dead.
OPTIONS_LINE=$(sed -n 's/^options //p' "$BLS" | head -1)
case " $OPTIONS_LINE " in
  *" ostree.prepare-root.composefs=0 "*) ;;
  *) OPTIONS_LINE="${OPTIONS_LINE} ostree.prepare-root.composefs=0" ;;
esac
# Quiet console + cursor off; NeoOS-branded Armada splash (dies at switch-root).
case " $OPTIONS_LINE " in
  *" quiet "*) ;;
  *) OPTIONS_LINE="${OPTIONS_LINE} quiet loglevel=3" ;;
esac
case " $OPTIONS_LINE " in
  *" vt.global_cursor_default="*) ;;
  *) OPTIONS_LINE="${OPTIONS_LINE} vt.global_cursor_default=0" ;;
esac
# SD/UFS bring-up: without rootwait the Armada initrd can hang forever on splash.
for _k in rootwait rootdelay=15 rd.timeout=180 clk_ignore_unused pd_ignore_unused \
  allow_mismatched_32bit_el0 fw_devlink=permissive pcie_ports=compat \
  firmware_class.path=/var/lib/neoos/firmware; do
  case " $OPTIONS_LINE " in
    *" ${_k%%=*}="* | *" $_k "*) ;;
    *) OPTIONS_LINE="${OPTIONS_LINE} ${_k}" ;;
  esac
done

echo "make-bootimg: Armada Image + Armada initramfs → NeoOS BLS cmdline"
echo "  image=$BSP_IMAGE"
echo "  initrd=$BSP_INITRD ($(stat -c%s "$BSP_INITRD") bytes)"

# NEOOS_REBRAND_SPLASH=0 keeps pristine Armada initrd (recovery).
if [[ "${NEOOS_REBRAND_SPLASH:-1}" == 1 ]]; then
  REBRAND="$SCRIPT_DIR/rebrand-armada-splash-initrd.sh"
  [[ -x "$REBRAND" ]] || chmod +x "$REBRAND"
  "$REBRAND" "$BSP_INITRD" "$WORK/initrd-neosplash"
  BSP_INITRD="$WORK/initrd-neosplash"
fi

"$MK" "$WORK/KERNEL" \
  --kernel "$BSP_IMAGE" \
  --ramdisk "$BSP_INITRD" \
  --dtb-dir "$BSP_DTB" \
  --options "$OPTIONS_LINE"

# Stage modules + firmware into ostree deploy /usr (Armada layout)
if [[ -b "$P3" ]]; then
  mount "$P3" "$WORK/p3" 2>/dev/null || mount -o subvol=root "$P3" "$WORK/p3"
  DEP=$(ls -d "$WORK/p3/ostree/deploy/default/deploy/"*.0 2>/dev/null | head -1 || true)
  STAGE_USR="${DEP:+$DEP/usr}"
  [[ -n "$STAGE_USR" && -d "$STAGE_USR" ]] || STAGE_USR="$WORK/p3/usr"

  if [[ -n "$BSP_MOD" && -d "$BSP_MOD" ]]; then
    mkdir -p "$STAGE_USR/lib/modules"
    rm -rf "$STAGE_USR/lib/modules/7.2.6"
    cp -a "$BSP_MOD" "$STAGE_USR/lib/modules/7.2.6"
    rm -f "$STAGE_USR/lib/modules/7.2.6"/vmlinuz \
      "$STAGE_USR/lib/modules/7.2.6"/initramfs.img
    rm -rf "$STAGE_USR/lib/modules/7.2.6"/dtb
    mkdir -p "$STAGE_USR/lib/modules-load.d"
    printf '%s\n' qcom_q6v5_pas >"$STAGE_USR/lib/modules-load.d/neoos-adsp.conf"
    echo "make-bootimg: modules → $STAGE_USR/lib/modules/7.2.6"
  fi

  mkdir -p "$STAGE_USR/lib/firmware"
  if [[ -n "$ARMADA_FW" ]]; then
    rsync -a "$ARMADA_FW/qcom/" "$STAGE_USR/lib/firmware/qcom/"
    [[ -d "$ARMADA_FW/ath12k" ]] && rsync -a "$ARMADA_FW/ath12k" "$STAGE_USR/lib/firmware/"
    [[ -d "$ARMADA_FW/qca" ]] && rsync -a "$ARMADA_FW/qca" "$STAGE_USR/lib/firmware/"
    echo "make-bootimg: firmware → $STAGE_USR/lib/firmware (from armada tree)"
  elif [[ -n "$BSP_FW" && -d "$BSP_FW" ]]; then
    rsync -a "$BSP_FW"/ "$STAGE_USR/lib/firmware/"
    echo "make-bootimg: firmware → $STAGE_USR/lib/firmware (vendor pin)"
  fi
  # Armada tree omits a740 SQE/GMU; Turnip needs them under qcom/ (early -2 is OK; loads after rootfs).
  mkdir -p "$STAGE_USR/lib/firmware/qcom"
  for f in a740_sqe.fw gmu_gen70200.bin; do
    if [[ -f "$REPO/vendor/linux-neoos/firmware/qcom/$f" ]]; then
      cp -a "$REPO/vendor/linux-neoos/firmware/qcom/$f" "$STAGE_USR/lib/firmware/qcom/$f"
      echo "make-bootimg: +qcom/$f (vendor pin)"
    fi
  done

  # USB host role helper — install but do not enable. Lab images enable
  # neoos-usb-gadget (device role); auto-enabling host fights that Conflicts=.
  install -D -m0755 "$REPO/system_files/usr/libexec/neoos/neoos-usb-host" \
    "$STAGE_USR/libexec/neoos/neoos-usb-host"
  install -D -m0644 "$REPO/system_files/usr/lib/systemd/system/neoos-usb-host.service" \
    "$STAGE_USR/lib/systemd/system/neoos-usb-host.service"
  echo "make-bootimg: staged neoos-usb-host.service (disabled)"
  umount "$WORK/p3"
fi

mount "$P1" "$WORK/p1" || true
mount -o remount,rw "$WORK/p1" 2>/dev/null || {
  umount "$WORK/p1" 2>/dev/null || true
  mount -o rw "$P1" "$WORK/p1"
}
# Android will trash ESP; keep KERNEL only
find "$WORK/p1" -mindepth 1 -maxdepth 1 ! -name 'KERNEL' ! -name '.neoos-bootimg.id' ! -name 'NEOOS_BSP_BUILD' -exec rm -rf {} +
cp -a "$WORK/KERNEL" "$WORK/p1/KERNEL"
[[ -f "$WORK/KERNEL.content-id" ]] && cp -a "$WORK/KERNEL.content-id" "$WORK/p1/.neoos-bootimg.id"
echo "neoos-bsp $(date -u +%Y%m%dT%H%M%SZ) $(sha256sum "$WORK/KERNEL" | awk '{print $1}')" >"$WORK/p1/NEOOS_BSP_BUILD"
sync
ls -lh "$WORK/p1/KERNEL"
echo "make-bootimg: staged /KERNEL on $RAW ($(stat -c%s "$WORK/p1/KERNEL") bytes)"
