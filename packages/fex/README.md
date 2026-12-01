# FEX packaging

Image recipe installs Fedora `fex-emu` + `fex-emu-rootfs-fedora` + thunks
(`Containerfile`). Current Fedora 44 NEVRA: **2604-1.fc44** (Armada builds
FEX-2611.1 — revisit when Fedora catches up or we vendor an Armada RPM).

Device smoke needs free `/usr` space (rootfs ~1 GiB); SD lab overlays may be
full until internal install (MVP #9).
