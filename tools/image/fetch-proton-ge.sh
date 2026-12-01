#!/usr/bin/bash
# Download pinned GE-Proton aarch64 into packages/proton/dist (gitignored).
# Usage: tools/image/fetch-proton-ge.sh
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
# pin: bump VERSION + SHA512 together (keep-deps-current — latest GE aarch64)
VERSION="${NEOOS_PROTON_GE_VERSION:-GE-Proton11-16}"
# Upstream aarch64 tarball extracts as ${VERSION}-aarch64/
DIR="${VERSION}-aarch64"
BASE_URL="https://github.com/GloriousEggroll/proton-ge-custom/releases/download/${VERSION}"
TAR="${DIR}.tar.gz"
SHA_FILE="${DIR}.sha512sum"
DST="${ROOT}/packages/proton/dist"
mkdir -p "$DST"

if [[ -x "${DST}/${DIR}/proton" ]]; then
	ln -sfn "${DIR}" "${DST}/current"
	echo "already present: ${DST}/${DIR}"
	exit 0
fi

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
curl -fsSL -o "${tmp}/${TAR}" "${BASE_URL}/${TAR}"
curl -fsSL -o "${tmp}/${SHA_FILE}" "${BASE_URL}/${SHA_FILE}"
(
	cd "$tmp"
	sha512sum -c "$SHA_FILE"
)
tar -C "$DST" -xzf "${tmp}/${TAR}"
test -x "${DST}/${DIR}/proton"
ln -sfn "${DIR}" "${DST}/current"
echo "staged ${DST}/${DIR} (symlink current → ${DIR})"
