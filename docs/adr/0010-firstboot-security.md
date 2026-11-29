# ADR 0010: Firstboot and remote security

## Status

Accepted

## Context

Peer images sometimes ship shared default passwords and open SSH. That is
unacceptable for a public handheld appliance.

## Decision

- Firstboot wizard: language, timezone, Wi‑Fi, **user password**, storage hints,
  optional Tailscale (skipped by default).
- **No shared default password** on published images.
- SSH, Desktop remote (KRDP), and Tailscale are **off by default** on public images.
- Lab/dev images may enable SSH key-only + USB gadget via `NEOOS_LAB=1`; keys in
  gitignored `lab/authorized_keys`.
- Factory reset wipes user data / home; OS deployment retained or reinstall from SD.

## Consequences

- Lab workflow documented in `docs/dev/LAB_DEVICE.md`.
- CI must not accidentally enable remote on public recipes.
