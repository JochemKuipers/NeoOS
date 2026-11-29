# Contributing to NeoOS

## Principles

- Small, focused changes. Prefer fixing root cause over layering workarounds.
- **Prefer latest stable** dependencies, SDKs, base images, and Actions when adding or bumping them; do not leave stale pins without a comment.
- No Valve trademarks or Steam Game Mode UI assets.
- No ROCKNIX branding / CC BY-NC-SA artwork.
- Remote management stays **off** in public image recipes unless the user enables it.
- Lab SSH keys belong in `lab/` (gitignored), never in public trees.

## Agent / AI sessions

- Start from [`AGENTS.md`](AGENTS.md) and `.cursor/rules/`.
- Nested `AGENTS.md` under `devices/`, `frontends/`, `tools/sd-writer/` for area-specific notes.

## Workflow

1. Branch from `main`.
2. Conventional commits: `feat`, `fix`, `chore`, `docs`, `refactor`, `test`.
3. Document hardware assumptions in ADRs when you change architecture.
4. Update `docs/PACKAGES.md` / `manifests/packages.json` when adding packages.

## Submodule (NeoStation)

```bash
git submodule update --init --recursive
# work in frontends/neostation, commit there, then bump the pin in NeoOS
```

## Building

See `Justfile` and `Containerfile`. Full aarch64 image builds need an aarch64
host or qemu; device validation needs an Odin 2 (see `docs/testing/ODIN2_MVP.md`).

## License

By contributing you agree your NeoOS tree contributions are GPL-2.0-or-later
unless noted otherwise. NeoStation submodule changes follow GPL-3.0.
