# NeoOS Image Writer (SD card)

Host **GUI** app (`tools/sd-writer`, Avalonia) — same idea as the ROCKNIX
Image Burner: pick device, download the right image, write the SD card.

## Flow

1. Select **Manufacturer** (e.g. AYN)
2. Select **Device** (e.g. Odin 2, Thor)
3. Select **Channel** (`stable` / `testing`)
4. Select **removable** target drive only
5. **Write image to drive** → download artifact → verify checksum when published → write + fsync
6. Show OpenABL next steps when the device requires it

## Artifact naming

`NeoOS-<channel>-<image_slug>.img.xz` from GitHub Releases.  
`image_slug` is `<manufacturer>-<device>` (e.g. `ayn-odin2`) from
`devices/<company>/<device>/device.json`.

Catalog: `tools/sd-writer/catalog/devices.json` (mirrors the devices tree).

## Platforms

| Host | Status |
|---|---|
| Linux | Enumerate `/sys/block` (removable=1 or USB-attached); `xz\|dd` write with pkexec/sudo escalate |
| Windows / macOS | Planned (same GUI; platform disk APIs) |

CLI `neoos-write-sd` reuses the same catalog/download for scripting.

## Safety

- Removable / USB-attached whole disks only (no `loop`/`dm`/`md`, no partitions)
- Explicit confirmation before write (UI busy state + status)
- Privilege escalate only after an unprivileged write hits EACCES
- OpenABL brick warnings in post-write status and [`OPENABL.md`](OPENABL.md)
