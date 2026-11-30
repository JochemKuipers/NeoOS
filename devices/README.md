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
- Optional `gamepad.evdev_face` / `gamepad.linux_joydev_face` — face-button map for
  `neoos-osk` and NeoStation (Odin/Thor use Nintendo labels: A=`BTN_EAST`, B=`BTN_SOUTH`).
- Optional `gamepad.evdev_triggers` — analog axes → `lt`/`rt` (Odin has no `BTN_TL2`/`BTN_TR2`).
- Optional `touch` — panel match + `orientation` (`right` = gamescope `--force-orientation right`).
  While OSK is visible the panel is grabbed: pod hits type, elsewhere is re-injected
  so NeoStation stays touchable.
  Active profile is installed as `/etc/neoos/device.json` on the image.
- `README.md` — human notes

NeoOS Image Writer reads these (or the generated `tools/sd-writer/catalog/devices.json`)
to populate **Manufacturer → Device** and resolve the download URL.
