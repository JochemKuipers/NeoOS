# ADR 0004: Licensing

## Status

Accepted

## Context

Multi-upstream stack (Fedora, ROCKNIX lineage, NeoStation GPL-3, proprietary
firmware, Steam client). Need clear redistribution rules.

## Decision

- NeoOS integration / packaging / docs authored here: **GPL-2.0-or-later**.
- NeoStation submodule: **GPL-3.0** (source offer + modification notices).
- Deliverables: `LICENSE.md`, `LICENSES/NOTICE`, `docs/THIRD_PARTY.md`.
- No Valve trademarks/UI assets as NeoOS branding; no ROCKNIX branding.

## Consequences

- Public releases must include NOTICE and third-party table.
- Firmware redistribution limited by Qualcomm terms.
