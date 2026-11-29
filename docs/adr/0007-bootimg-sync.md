# ADR 0007: bootc + Android KERNEL sync on OpenABL

## Status

Accepted

## Context

OpenABL does not understand BLS/GRUB. Armada regenerates `/KERNEL` boot.img
after each ostree deployment. Stock bootc alone bricks or fails to boot new
kernels on these devices.

## Decision

Stay on **bootc**. Implement `neoos-bootimg-update` (atomic `.KERNEL.new`,
`KERNEL.BAK` fallback) hooked after successful deployment / on shutdown.
Rollback = previous ostree deployment **and** restore `KERNEL.BAK` if needed.

## Consequences

- Hard M2 bring-up item; must be tested before recommending internal install.
- Document manual ABL recovery when both KERNEL copies fail.
