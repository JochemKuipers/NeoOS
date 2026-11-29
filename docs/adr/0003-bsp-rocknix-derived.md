# ADR 0003: Device BSP — ROCKNIX-derived, rebuilt and pinned

## Status

Accepted

## Context

SM8550 handheld Linux depends on patched kernels, DTBs, firmware, and OpenABL.
ROCKNIX is the canonical BSP source; Armada consumes it but we must not
runtime-depend on Armada images or copy ROCKNIX branding.

## Decision

Rebuild and pin kernel + firmware under `vendor/` / `packages/linux-neoos`
with provenance hashes. Ship device overlays in
`devices/<company>/<device>/` (e.g. `devices/ayn/odin2`).
Document OpenABL install and ABL backup as first-class (brick risk).

## Consequences

- Extra maintenance vs consuming Armada wholesale.
- NOTICE must list proprietary Qualcomm firmware.
- No ROCKNIX CC BY-NC-SA artwork or branding in NeoOS.
