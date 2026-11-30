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
  stor --> done[neoos-firstboot complete]
  done --> appwiz[App SetupWizard if needed]
  gate -->|yes| appwiz
  appwiz --> home[NeoStation home]
```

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

See `packages/neoos-host/firstboot.md`.
