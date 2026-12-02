#!/usr/bin/bash
# Refuse localhost/neoos:<tag> if it is missing, unstamped, or older than sources.
# Prevents baking/flashing a stale cached tag (the Nov-29-on-internal failure mode).
#
# Usage: require-fresh-container.sh [lab|dev|desktop]
# Escape: NEOOS_ALLOW_STALE=1 (prints a loud warning; still requires the image exist).
set -euo pipefail

TAG="${1:-${NEOOS_IMAGE_TAG:-lab}}"
REF="localhost/neoos:${TAG}"
REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
cd "$REPO"

# Prefer rootful podman — bootc-image-builder reads /var/lib/containers (sudo).
engine=""
podman_bin=(podman)
if command -v podman >/dev/null 2>&1; then
  if sudo -n podman image exists "$REF" 2>/dev/null; then
    engine=podman
    podman_bin=(sudo -n podman)
  elif podman image exists "$REF" 2>/dev/null; then
    engine=podman
    podman_bin=(podman)
  fi
fi
if [[ -z $engine ]] && command -v docker >/dev/null 2>&1 && docker image inspect "$REF" >/dev/null 2>&1; then
  engine=docker
fi
if [[ -z $engine ]]; then
  echo "require-fresh: missing $REF — rebuild with just build-lab / build-image first" >&2
  exit 1
fi

inspect() {
  if [[ $engine == podman ]]; then
    "${podman_bin[@]}" inspect -f "$1" "$REF"
  else
    docker inspect -f "$1" "$REF"
  fi
}

build_id=$(inspect '{{index .Config.Labels "org.neoos.build_id"}}' 2>/dev/null || true)
created=$(inspect '{{.Created}}')
image_id=$(inspect '{{.Id}}')

# Newest tree input that must be baked in.
newest=0
while IFS= read -r -d '' f; do
  mt=$(stat -c %Y "$f")
  ((mt > newest)) && newest=$mt
done < <(
  find Containerfile system_files packages/installer devices \
    packages/neostation/bundle packages/neoos-osk/dist \
    -type f -print0 2>/dev/null
)
if ((newest == 0)); then
  newest=$(stat -c %Y Containerfile)
fi

# Staged Flutter bundle must be the NeoOS fork (not upstream stock).
bundle_so=packages/neostation/bundle/lib/libapp.so
if [[ -f $bundle_so ]]; then
  if ! strings "$bundle_so" | grep -q NeoOsHostService; then
    echo "require-fresh: $bundle_so lacks NeoOsHostService — run just rebuild-frontends" >&2
    exit 1
  fi
  mt=$(stat -c %Y "$bundle_so")
  ((mt > newest)) && newest=$mt
fi

created_epoch=$(date -u -d "$created" +%s 2>/dev/null || date -u -jf '%Y-%m-%dT%H:%M:%S' "${created%%.*}" +%s)
# 60s skew for filesystem/container clock noise
if ((created_epoch + 60 < newest)); then
  msg="require-fresh: $REF created $created is older than sources (mtime $(date -u -d "@$newest" +%Y-%m-%dT%H:%M:%SZ))"
  if [[ "${NEOOS_ALLOW_STALE:-0}" == 1 ]]; then
    echo "WARNING: $msg — NEOOS_ALLOW_STALE=1, continuing" >&2
  else
    echo "$msg" >&2
    echo "rebuild the container on this host, then retry (or NEOOS_ALLOW_STALE=1)" >&2
    exit 1
  fi
fi

if [[ -z "${build_id:-}" || "$build_id" == "unset" || "$build_id" == "<no value>" ]]; then
  msg="require-fresh: $REF has no org.neoos.build_id label (old/cached image)"
  if [[ "${NEOOS_ALLOW_STALE:-0}" == 1 ]]; then
    echo "WARNING: $msg — NEOOS_ALLOW_STALE=1, continuing" >&2
  else
    echo "$msg" >&2
    echo "rebuild with Justfile (passes --build-arg NEOOS_BUILD_ID=…)" >&2
    exit 1
  fi
fi

printf 'require-fresh: ok %s id=%s build_id=%s created=%s\n' \
  "$REF" "${image_id:0:12}" "${build_id:-none}" "$created"
