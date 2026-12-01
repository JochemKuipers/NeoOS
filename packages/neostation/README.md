# neoos-neostation RPM

Builds NeoStation (`frontends/neostation`) into a native RPM providing
`/usr/bin/neostation` (Game Mode: `--game-mode`).

## linux-arm64 (Odin)

Image bakes **recompile** frontends first (`just rebuild-frontends`): NeoStation
via Kirby (`NEOOS_NEOSTATION_BUILD=kirby`, default) or qemu
(`NEOOS_NEOSTATION_BUILD=qemu`), plus `neoos-osk` into `packages/neoos-osk/dist/`.

```bash
just rebuild-frontends   # compile + stage NeoStation + OSK
just build-image         # rebuild-frontends, then bootc image
# or: NEOOS_NEOSTATION_BUILD=qemu just build-image
```

Or package with `neostation.spec` (same `/usr/lib/neostation/` layout).

Flutter pin: **3.47.9** (`.fvmrc` in the submodule). Image:
`packages/neostation/Dockerfile.flutter-arm`.

## Host-arch (dev)

```bash
just build-neostation   # needs flutter on PATH
```
