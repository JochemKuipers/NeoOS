# ADR 0001: Base OS — Fedora bootc (aarch64)

## Status

Accepted

## Context

Need SteamOS-like properties: read-only root, atomic updates, rollback, usable
Desktop. SM8550 handheld peers already ship Fedora bootc (Armada).

## Decision

Build NeoOS as a **Fedora bootc** image for aarch64. Device BSP is a
ROCKNIX-derived kernel/firmware pin layered on top (ADR 0003). Updates via
bootc/ostree deployments plus ABL bootimg sync (ADR 0007).

## Consequences

- Contributor-friendly `Containerfile`.
- Must implement `neoos-bootimg-update` — stock bootc alone is not enough on OpenABL.
- Rejected: Kettle/deckard, mutable Arch-only, Chimera frzr on aarch64, pure ROCKNIX/Batocera, NixOS/Jovian as the base.
