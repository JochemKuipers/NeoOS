# Windows / Proton import (NeoOS)

Host CLIs already in the image:

- `neoos-import-windows` — register EXE / installer into the library prefix
- `neoos-run-windows` — launch via FEX + system Proton

## NeoStation UI (fork)

Add a Game Mode / Desktop action: **Import Windows game**

1. Pick EXE or Windows installer  
2. Choose/create Wine/Proton prefix (default under `~/NeoOS/prefixes/`)  
3. Create library entry (kind=`windows`)  
4. Optional SteamGridDB art via `SteamGridDbClient`  
5. Launch through `neoos-run-windows`

Heroic / Steam remain acquire clients only — they must call the same system
Proton/FEX paths (no private runtimes in Game Mode).

## Status

- Host stubs: `system_files/usr/bin/neoos-{import,run}-windows`  
- UI wiring: next (this doc is the fork contract)
