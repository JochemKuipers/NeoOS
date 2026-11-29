# Device overlays

Layout: `devices/<company>/<device>/`

```
devices/
  ayn/
    odin2/     # AYN Odin 2
    thor/      # AYN Thor
```

Each device directory has at least:

- `device.json` — id, display name, manufacturer, `image_slug` (`<manufacturer>-<device>`, e.g. `ayn-odin2`)
- `README.md` — human notes

NeoOS Image Writer reads these (or the generated `tools/sd-writer/catalog/devices.json`)
to populate **Manufacturer → Device** and resolve the download URL.
