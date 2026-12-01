# Proton ARM64 pins

| Flavor | Pin | Fetch |
|---|---|---|
| GE-Proton aarch64 | **GE-Proton11-16** (dir `GE-Proton11-16-aarch64`) | `just fetch-proton-ge` → `packages/proton/dist/` || CachyOS Proton | TBD after first smoke | Armada `proton-cachyos` package lineage |

Tarballs are **gitignored** (~650 MiB). Image bake:

```bash
just fetch-proton-ge
just build-image          # or NEOOS_PROTON=1 when wiring COPY
```

`neoos-run-windows --proton ge|cachy` resolves `/usr/share/neoos/proton/…`.
