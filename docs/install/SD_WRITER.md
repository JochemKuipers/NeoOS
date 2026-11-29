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
| Linux | MVP (enumerate `/sys/block` removable, `xz\|dd` write) |
| Windows / macOS | Planned (same GUI; platform disk APIs) |

CLI `neoos-write-sd` reuses the same catalog/download for scripting.

## Safety

- Removable disks only
- Explicit confirmation before write (UI busy state + status)
- OpenABL brick warnings in post-write status and [`OPENABL.md`](OPENABL.md)
