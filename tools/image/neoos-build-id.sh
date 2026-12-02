#!/usr/bin/bash
# Print a unique NeoOS image build id: <gitsha12>-<UTC>.
# Usage: neoos-build-id.sh
set -euo pipefail
REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
sha=$(git -C "$REPO" rev-parse --short=12 HEAD 2>/dev/null || printf 'nogit')
printf '%s-%s\n' "$sha" "$(date -u +%Y%m%dT%H%M%SZ)"
