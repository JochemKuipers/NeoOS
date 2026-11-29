# Firstboot OOBE (SteamOS-shaped)

## Steps (UI)

1. Welcome  
2. Language / locale  
3. Timezone  
4. Wi‑Fi (skip if Ethernet up)  
5. User password (**required**)  
6. OS updates (optional / skippable offline)  
7. Tailscale (default **Skip**)  
8. Storage defaults hint  
9. Complete → `/var/lib/neoos/firstboot-done`

Resume state: `/var/lib/neoos/firstboot-state.json`  
`{ "step": "wifi", "locale": "en_US.UTF-8", "timezone": "Europe/Amsterdam" }`

## Security

- No default password in public images.
- `CompleteFirstboot` fails unless `password_set` was recorded in state.
- Remote stays off; Tailscale only if user opts in during step 7.

## Docs

- ADR 0010  
- `docs/fork/NEOSTATION_FIRSTBOOT.md`
