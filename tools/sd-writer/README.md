# NeoOS Image Writer

Cross-platform GUI (Avalonia) modeled on the ROCKNIX Image Burner flow:

1. **Manufacturer** → **Device** → **Channel** (`stable` / `testing`)
2. Select a **removable** SD drive
3. **Download** the matching release artifact and **write** + sync

## Catalog

Device list comes from `catalog/devices.json` (generated from
`devices/<company>/<device>/device.json` in the NeoOS tree).

Artifact naming: `NeoOS-<channel>-<manufacturer>-<device>.img.xz`
(e.g. `NeoOS-stable-ayn-odin2.img.xz`) under GitHub Releases.

## Develop

```bash
cd tools/sd-writer
dotnet run
```

Linux MVP for disk enumeration and write (`xz | dd`). Windows/mac disk APIs
land when those host packages are cut.

## CLI

`neoos-write-sd` supports both catalog download and direct local image writes for
lab bring-up. GUI remains the primary UX.

Examples:

```bash
# Catalog mode (GitHub Releases)
./neoos-write-sd --manufacturer ayn --device odin2 --channel stable --disk /dev/sdX

# Direct image mode (bypass releases URL)
./neoos-write-sd --image /path/to/NeoOS-stable-ayn-odin2.img.xz --disk /dev/sdX
```
