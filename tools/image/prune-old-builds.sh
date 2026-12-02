#!/usr/bin/bash
# Delete stale NeoOS disk images and untagged/old localhost/neoos container tags.
# Keeps only: current out/bootc-image/image/disk.raw (+ sidecar metadata) and
# the currently labeled localhost/neoos:{lab,dev,desktop} if present.
#
# Usage: prune-old-builds.sh [--containers]
set -euo pipefail

REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
IMG_DIR="$REPO/out/bootc-image/image"
do_containers=0
for a in "$@"; do
  case "$a" in
    --containers) do_containers=1 ;;
    -h | --help)
      echo "usage: prune-old-builds.sh [--containers]"
      exit 0
      ;;
    *)
      echo "unknown: $a" >&2
      exit 2
      ;;
  esac
done

removed=0
if [[ -d "$IMG_DIR" ]]; then
  shopt -s nullglob
  # Keep only the live disk.raw — drop .prev / .bak / .zst / dated copies.
  for f in "$IMG_DIR"/disk.raw.* "$IMG_DIR"/disk.raw.prev "$IMG_DIR"/disk.raw.bak; do
    [[ -e "$f" ]] || continue
    echo "prune: rm $f"
    rm -f "$f"
    removed=$((removed + 1))
  done
fi
if ((do_containers)); then
  newest_src=0
  while IFS= read -r -d '' f; do
    mt=$(stat -c %Y "$f")
    ((mt > newest_src)) && newest_src=$mt
  done < <(
    find "$REPO/Containerfile" "$REPO/system_files" "$REPO/packages/installer" \
      "$REPO/packages/neostation/bundle" "$REPO/packages/neoos-osk/dist" "$REPO/devices" \
      -type f -print0 2>/dev/null
  )
  # Rootful podman first (Kirby bake store), then user podman, then docker.
  engines=()
  if command -v podman >/dev/null 2>&1; then
    if sudo -n podman info >/dev/null 2>&1; then
      engines+=("sudo -n podman")
    fi
    engines+=("podman")
  fi
  command -v docker >/dev/null 2>&1 && engines+=("docker")

  for engine in "${engines[@]}"; do
    # shellcheck disable=SC2086
    $engine image prune -f >/dev/null 2>&1 || true
    while IFS= read -r line; do
      [[ -z "$line" ]] && continue
      ref=${line%% *}
      id=${line##* }
      # shellcheck disable=SC2086
      bid=$($engine inspect -f '{{index .Config.Labels "org.neoos.build_id"}}' "$id" 2>/dev/null || true)
      # shellcheck disable=SC2086
      created=$($engine inspect -f '{{.Created}}' "$id")
      created_epoch=$(date -u -d "$created" +%s 2>/dev/null || echo 0)
      stale=0
      [[ "$ref" == localhost:5000/neoos:* ]] && stale=1
      if [[ -z "$bid" || "$bid" == "unset" || "$bid" == "<no value>" ]]; then
        if ((created_epoch + 60 < newest_src)); then
          stale=1
        fi
      fi
      if ((stale)); then
        echo "prune: $engine rmi $ref (${id:0:12}) bid=${bid:-none} created=$created"
        # shellcheck disable=SC2086
        $engine rmi -f "$id" 2>/dev/null || true
        removed=$((removed + 1))
      fi
    done < <(
      # shellcheck disable=SC2086
      $engine images --format '{{.Repository}}:{{.Tag}} {{.ID}}' 2>/dev/null \
        | grep -E '^localhost/neoos:|^localhost:5000/neoos:' || true
    )
  done
fi

echo "prune: done (removed≈$removed entries)"
