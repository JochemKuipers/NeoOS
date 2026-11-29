# AGENTS.md — NeoOS Image Writer

Avalonia desktop app that downloads the correct NeoOS image for a handheld and
writes an SD card (ROCKNIX Image Burner–style).

## Layout

- `Views/` + `ViewModels/` — MVVM UI
- `Services/` — catalog, disks, download/write
- `Models/` — catalog JSON types
- `catalog/devices.json` — must stay in sync with `devices/<company>/<device>/device.json`

## Rules of thumb

- Manufacturer → Device → Channel (`stable`/`testing`) → removable drive → Write
- Artifact: `NeoOS-<channel>-<image_slug>.img.xz` with manufacturer in slug
- Prefer latest Avalonia / NuGet; keep vulnerability overrides if needed
- See root `AGENTS.md` and `.cursor/rules/image-writer.mdc`
