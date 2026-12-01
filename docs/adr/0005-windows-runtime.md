# ADR 0005: Windows runtime — FEX + Proton ARM64

## Status

Accepted — FEX pin Fedora **2604-1.fc44**; GE-Proton **11-16** aarch64 fetch path
ready. Device smoke still provisional (lab `/usr` full until internal install).

## Context

Windows/PC games on aarch64 need FEX + ARM64 Proton. Peers prove viability;
exact best Proton build varies.

## Decision

- Ship **FEX** and **both** GE-Proton aarch64 and CachyOS Proton 11 lineage in base.
- Wrappers: `neoos-run-windows`, `neoos-import-windows`; NeoStation selects runtime.
- Heroic + Steam in image for acquire/launch only.
- Prefer 64-bit titles in docs; 32-bit is best-effort.
- Freeze NEVRAs/hashes in `manifests/packages.json` after first device smoke.

## Consequences

- Image size grows; update story must refresh Proton pins carefully.
- Compatibility will never be Deck-complete on Adreno 740 — document honestly.
