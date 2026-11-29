# neoos-neostation RPM

Builds NeoStation (`frontends/neostation`) into a native RPM providing
`/usr/bin/neostation` (Game Mode: `--game-mode`).

## linux-arm64 (Odin)

```bash
just build-neostation-arm      # → out/neostation/bundle/
just stage-neostation-bundle   # → packages/neostation/bundle/ (Containerfile COPY)
just build-image               # stages then builds bootc image
```

Or package with `neostation.spec` (same `/usr/lib/neostation/` layout).

Flutter pin: **3.47.9** (`.fvmrc` in the submodule). Image:
`packages/neostation/Dockerfile.flutter-arm`.

## Host-arch (dev)

```bash
just build-neostation   # needs flutter on PATH
```
