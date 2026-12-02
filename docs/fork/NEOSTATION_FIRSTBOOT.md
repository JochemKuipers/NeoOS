# NeoOS firstboot OOBE (SteamOS-shaped)

This is the **only** out-of-box experience on NeoOS images. It runs in Game
Mode until done. The stock NeoStation `SetupWizard` (welcome / language / ROM
folder / scan / ES-DE / art pack) is **not** shown on NeoOS — those duplicates
are skipped and library setup lives in Settings.

## SteamOS parity (mapped)

| SteamOS / Deck | NeoOS |
|---|---|
| Welcome / language | Welcome + language |
| Wi‑Fi (+ wired) | Wi‑Fi first; **auto-skip only if Ethernet** (not Wi‑Fi) |
| Timezone | Timezone (geo-detect after network when possible) |
| Steam account | **Local user password** (no shared default) |
| System update | Optional OS update check (`bootc`/channel) |
| Enter Game Mode | Enter NeoStation home (no second wizard) |
| — | Tailscale optional (default Skip) |
| — | Internal install (default Skip; SD only) + carry-over / format SD |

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
  ts --> internal{Internal install?}
  internal -->|Skip default| done[neoos-firstboot complete]
  internal -->|Configure| size[Android GiB slider + destroy ack]
  size -->|Install| apply[neoos-installer apply]
  apply --> fmtSd[Format SD for games?]
  fmtSd -->|Queue or skip| done
  done --> home[NeoStation home]
  gate -->|yes| home
```

### Internal install (optional, skip by default)

Only offered when NeoOS is **booted from SD** and UFS can take an install.
Primary footer action is **Skip**. The body is:

1. Android size **GiB slider** (recommended chips + free drag) when resizing
2. **I AM SURE THIS WILL DESTROY ALL DATA** checkbox → enables
   **INSTALL TO INTERNAL**
3. After success: **Format SD for game storage?** (ack + action queues wipe
   for after internal boot; Skip keeps SD as recovery)
4. Done: open **OpenABL**, set Boot source to **Internal** or **Auto**, then
   Start — **Reboot to OpenABL** (`RebootBootloader`) or normal Restart

Carry-over defaults to **minimal**. Does not flash OpenABL.

Host APIs: `InternalInstallDetect`, `InternalInstallApply`, `FormatSdQueue`,
`FormatSdDetect`, `FormatSdApply`, `RebootBootloader`.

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
