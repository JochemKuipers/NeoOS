# neoos-installer

On-device SD → internal installer with Android size presets.
See `docs/install/INTERNAL_INSTALL.md`.

```bash
./neoos-installer --preview --preset balanced --userdata-total-gib 200 --android-used-gib 10
./neoos-installer --preview --preset custom --custom-android-gib 40 …
```

- Size math: `neoos_installer_presets.py` (unit-tested)
- `--apply` refuses off-device until live UFS probing lands
