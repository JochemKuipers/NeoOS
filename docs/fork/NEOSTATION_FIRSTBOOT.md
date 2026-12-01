# NeoOS firstboot OOBE (SteamOS-shaped)

This is the **OS** out-of-box experience, not the NeoStation ROM/library
`SetupWizard`. On NeoOS it runs **first**, blocking Game Mode until done.

## SteamOS parity (mapped)

| SteamOS / Deck | NeoOS |
|---|---|
| Welcome / language | Welcome + language |
| Wi‑Fi (+ wired) | Wi‑Fi first; **auto-skip only if Ethernet** (not Wi‑Fi) |
| Timezone | Timezone (geo-detect after network when possible) |
| Steam account | **Local user password** (no shared default) |
| System update | Optional OS update check (`bootc`/channel) |
| Enter Game Mode | Enter NeoStation (then app SetupWizard if needed) |
| — | Tailscale optional (default Skip) |
| — | Storage defaults hint |
| — | Internal install (default Skip; SD only) + carry-over |

## Flow

```mermaid
flowchart TD
  boot[Boot Game Mode] --> gate{firstboot-done?}
  gate -->|no| oobe[OsFirstbootWizard]
  oobe --> welcome[Welcome]
  welcome --> lang[Language]
  lang --> net[WiFi or Ethernet OK]
  net --> tz[Timezone geo-detect]
  tz --> pw[Set password]
  pw --> upd[Updates optional]
  upd --> ts[Tailscale skip default]
  ts --> stor[Storage hint]
  stor --> internal{Internal install?}
  internal -->|Skip default| done[neoos-firstboot complete]
  internal -->|Install| preset[Android size preset]
  preset --> carry[Carry-over none / minimal / full]
  carry -->|none| apply[neoos-installer apply]
  carry -->|minimal/full| fmtSd[Format SD for games? skip default]
  fmtSd --> apply
  apply --> done
  done --> appwiz[App SetupWizard if needed]
  gate -->|yes| appwiz
  appwiz --> home[NeoStation home]
```

### Internal install (optional, skip by default)

Only offered when NeoOS is **booted from SD** and UFS can take an install.
Primary action is **Skip**. Choosing Install asks:

1. Android size preset (keep large / balanced / NeoOS large)
2. Carry-over: **none** | **minimal** (NeoStation + Wi‑Fi + SSH; no games/ROMs) |
   **full** (entire `/var/home`)
3. If carry ≠ none: **Format SD for game storage?** (skip default) — queues wipe
   for after internal boot
4. Apply (factory-resets Android userdata when shrinking; does not flash OpenABL)

Then: power off → boot internal. Host APIs: `InternalInstallDetect`,
`InternalInstallApply`, `FormatSdDetect`, `FormatSdApply`.

Same Install path is offered later in **Settings → NeoOS System** when still
on SD. After internal boot, **Format SD for games** appears when an SD is
present and NeoOS is not running from it.

## UX requirements

- Fullscreen Game Mode; reuse `WizardFrame` / language picker patterns.
- Fully gamepad-navigable; B = back where safe; A = confirm.
- OSK for Wi‑Fi, password, and timezone search: NeoStation **split/translucent**
  fields (any focused `TextField` → system `neoos-osk` via Game Mode FocusManager).
- Step dots; can resume mid-flow after reboot (state file).
- Hide NeoOS OOBE entirely on non-NeoOS builds (`GetStatus.neoos != true`).

## Host API (`neoos-host`)

| Method | Role |
|---|---|
| `GetFirstboot` | `{ needed, step, state }` |
| `SetFirstbootStep` | persist resume step id |
| `ApplyLocale` | `{ locale }` → `localectl` |
| `ApplyTimezone` | `{ timezone }` → `timedatectl` |
| `ListTimezones` / `DetectTimezone` | IANA list + geoIP guess after network |
| `ListWifi` / `ConnectWifi` | NetworkManager |
| `NetworkReady` | ethernet or wifi connected |
| `SetUserPassword` | `{ password }` — never log the secret |
| `CheckUpdates` | optional; may return `{ available: bool }` |
| `CompleteFirstboot` | validates password was set → writes flag |
| `InternalInstallDetect` | `{ available, skip_default, presets… }` — hide/skip if not on SD |
| `InternalInstallApply` | `{ preset, carry }` → `neoos-installer --apply` (destructive) |

See `packages/neoos-host/firstboot.md`.
