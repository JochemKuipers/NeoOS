#!/usr/bin/bash
# Remount bootc usr overlay so lab upper survives reboot until image bake.
# ponytail: drop once neoos-neostation is in the flashed container image.
set -euo pipefail
OVL=/ostree/deploy/default/var/tmp/bootc-usr-ovl
[[ -d $OVL/upper && -d $OVL/work ]] || exit 0
if findmnt -no FSTYPE /usr 2>/dev/null | grep -qi overlay; then
  exit 0
fi
mount -t overlay neoos-usr \
  -o "lowerdir=/usr,upperdir=$OVL/upper,workdir=$OVL/work" \
  /usr || {
  findmnt -no FSTYPE /usr 2>/dev/null | grep -qi overlay && exit 0
  exit 1
}
