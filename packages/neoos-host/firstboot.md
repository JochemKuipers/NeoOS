# Firstboot (M1)

Wizard surfaces (NeoStation + `neoos-host`):

1. Language / locale
2. Timezone
3. Wi‑Fi
4. User password (**required** — no default password in public images)
5. Storage defaults hint
6. Tailscale — skipped by default

Flag file: `/var/lib/neoos/firstboot-done` after completion.
See ADR 0010.
