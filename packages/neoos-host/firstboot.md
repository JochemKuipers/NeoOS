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
9. Internal install (default **Skip**; SD boot only) → optional preset +
   carry-over `none|minimal|full` → if carry ≠ none, optional format-SD
   (skip default; queues wipe for after internal boot)  
10. Complete → `/var/lib/neoos/firstboot-done`

Resume state: `/var/lib/neoos/firstboot-state.json`  
`{ "step": "wifi", "locale": "en_US.UTF-8", "timezone": "Europe/Amsterdam" }`

## Security

- No default password in public images.
- Appliance login user is **`neoos`** (created locked at image bake; OOBE
  `SetUserPassword` unlocks via `chpasswd`). Override with `NEOOS_USER`.
- `CompleteFirstboot` fails unless `password_set` was recorded in state.
- Remote stays off; Tailscale only if user opts in during step 7.
- Lab images may also have `neoos-lab` for SSH keys; that is separate from OOBE.

## Host methods (internal install)

- `InternalInstallDetect` → `{ available, skip_default: true, presets, carry_options }`
- `InternalInstallApply` → `{ preset, carry, format_sd? }` (destructive)
- `FormatSdDetect` / `FormatSdApply` → wipe installer SD → `ext4` `NEOOS_GAMES`
  (only when root is not on that SD)

`minimal` copies NeoStation config, Wi‑Fi (NM), SSH keys — not games/ROMs/Proton.
`full` copies `/var/home` plus the same credentials.
`format_sd` writes `pending-sd-format` on the internal install; run Apply after
booting internal with the SD present.

## Docs

- ADR 0010  
- `docs/fork/NEOSTATION_FIRSTBOOT.md`
- `docs/install/INTERNAL_INSTALL.md`
