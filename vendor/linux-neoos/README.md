# linux-neoos (SM8550 BSP pin)

Rebuild and pin the SM8550 kernel + DTBs + firmware **here**. Do not
runtime-depend on Armada images at boot (ADR 0003) — pin extracted binaries.

## Expected layout (when pinned)

```
vendor/linux-neoos/
  SOURCE.txt
  sha256sums.txt
  boot/
    from-armada-20261109/Image   # preferred (7.2.6)
    from-rocknix-20261101/       # fallback (7.2.0)
    dtbs/*.dtb
  modules/7.2.6/
  firmware/{ath12k,qca,qcom}/
```

## Bring-up checklist

1. [x] Record provenance — see `SOURCE.txt` (Armada 20261109 → 7.2.6; ROCKNIX 20261101 fallback).
2. [x] Extract Image + DTBs + modules + slim firmware.
3. [x] Wire `mk-neoos-bootimg` / `make-bootimg.sh` (Armada preferred).
4. [x] Provenance in `manifests/packages.json` → `runtime_pins.linux_neoos`.
5. [ ] Cross-build/rebuild Image from ROCKNIX sparse tree (replace Armada extract).
6. [ ] `just build-image` aarch64 + finalize disk.raw → flashable NeoOS SD.

**Hardware:** Odin 2 OpenABL; prefer Armada-sized `/KERNEL` (~Armada reference 83M works).

## Lab upstream checkout

`/mnt/storage/neoos-lab/armada` — shallow clone of https://github.com/armada-os/armada (USB/ADSP reference; not a runtime dependency).
