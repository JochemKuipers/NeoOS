# ADR 0010: Firstboot OOBE and remote security

## Status

Accepted (OOBE expanded 2026-11-29)

## Context

SteamOS/Deck first boot is a controller-first Game Mode wizard: language →
timezone → Wi‑Fi → account → updates, then the shell. Peer images that ship
shared passwords and open SSH are unacceptable. NeoStation already has an
**app** setup wizard (ROM folders); NeoOS needs a separate **OS** OOBE that
feels like SteamOS before that.

## Decision

### Experience (SteamOS-shaped)

Run **inside NeoStation Game Mode** on first boot (blocking, gamepad + OSK):

1. Welcome (NeoOS branding — not Valve)
2. Language / locale
3. Timezone
4. Wi‑Fi (list → password → connect; Ethernet skip-ahead if up)
5. Device user password (**required**; no shared default like `deck`/`armada`)
6. Optional: check OS updates (skip allowed offline)
7. Optional: Tailscale — **default Skip**
8. Storage defaults hint (retro→SD, Windows→internal, etc.)
9. Finish → mark firstboot done → existing NeoStation app setup wizard if needed

UX rules: fullscreen Game Mode, D-pad/A/B navigation, on-screen keyboard for
secrets, progress dots, resume after reboot (Wi‑Fi remembered; don’t re-ask
completed steps).

### Security

- No shared default password on published images.
- SSH / KRDP / Tailscale **off by default** on public images.
- Lab: `NEOOS_LAB=1` may enable SSH key-only + USB gadget.
- Factory reset clears firstboot flag + user data as documented.

### Implementation split

- **UI:** NeoStation `OsFirstbootWizard` (fork), only when `neoos-host` reports
  NeoOS + firstboot needed.
- **Ops:** `neoos-host` + `neoos-firstboot` apply locale/tz/wifi/password/flag.
- Flag: `/var/lib/neoos/firstboot-done`; step state under
  `/var/lib/neoos/firstboot-state.json` for resume.

## Consequences

- App SetupWizard stays for library/ROM onboarding; OS OOBE always runs first on NeoOS.
- Desktop first login (if user boots Desktop before completing OOBE) should
  redirect to Game Mode firstboot or show the same wizard — prefer Game Mode.
