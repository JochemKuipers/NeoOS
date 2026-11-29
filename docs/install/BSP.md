# BSP / image build (M2)

## Kernel

See [`vendor/linux-neoos/README.md`](../../vendor/linux-neoos/README.md).
Pin ROCKNIX-derived SM8550 sources with hashes in `manifests/packages.json`.

## bootc image

```bash
just build-image          # public
just build-lab            # NEOOS_LAB=1 — SSH + USB gadget
```

Lab keys: copy `lab/authorized_keys` into the build context as
`/tmp/lab-authorized_keys` (never commit the key file).

## OpenABL KERNEL sync

After each ostree deploy, `neoos-bootimg-update` regenerates `/KERNEL` on the
ESP (ADR 0007). Stub is in-tree; `mk-neoos-bootimg` arrives with the kernel pin.

## Flash path

1. NeoOS Image Writer (or `tools/sd-writer/neoos-write-sd`)
2. OpenABL backup + flash ([OPENABL.md](OPENABL.md)) — **human-gated**
3. Boot SD → OOBE → `neoos-hwcheck` / `neoos-smoke`

**Needs Odin 2** for real validation.
