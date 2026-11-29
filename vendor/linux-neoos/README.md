# linux-neoos (ROCKNIX-derived kernel pin)

Rebuild and pin the SM8550 kernel + DTBs + firmware **here**. Do not
runtime-depend on Armada images (ADR 0003).

## Expected layout (when pinned)

```
vendor/linux-neoos/
  SOURCE.txt          # upstream ROCKNIX commit / tag + date
  sha256sums.txt
  boot/
    Image / Image.gz
    dtbs/ayn-odin2*.dtb
    dtbs/ayn-thor*.dtb
  firmware/           # Qualcomm blobs with license notes → NOTICE
```

## Bring-up checklist

1. Record ROCKNIX commit SHA used for SM8550.
2. Build Image + DTBs for `ayn-odin2` (then `ayn-thor`).
3. Wire `mk-neoos-bootimg` for OpenABL `/KERNEL` (ADR 0007).
4. Drop provenance hashes into `manifests/packages.json` → `runtime_pins.linux_neoos`.

**Hardware required** for validation: Odin 2.
