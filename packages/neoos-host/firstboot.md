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
- Appliance login user is **`neoos`** (created locked at image bake; OOBE
  `SetUserPassword` unlocks via `chpasswd`). Override with `NEOOS_USER`.
- `CompleteFirstboot` fails unless `password_set` was recorded in state.
- Remote stays off; Tailscale only if user opts in during step 7.
- Lab images may also have `neoos-lab` for SSH keys; that is separate from OOBE.

## Docs

- ADR 0010  
- `docs/fork/NEOSTATION_FIRSTBOOT.md`
