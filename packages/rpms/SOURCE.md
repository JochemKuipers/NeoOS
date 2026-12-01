# NeoOS input / SSC RPMs

Pinned aarch64 RPMs for the Game Mode + gyro stack. Rebuild from the lab
device when upgrading:

```bash
# on device (rpmrebuild installed)
rpmrebuild -b -d /tmp/neoos-rpms inputplumber hexagonrpc libssc
# on host
scp root@DEVICE:/tmp/neoos-rpms/aarch64/*.rpm packages/rpms/
sha256sum packages/rpms/*.rpm > packages/rpms/sha256sums.txt
```

| Package | NEVR | Provenance |
|---|---|---|
| `inputplumber` | `0.83.0-1.fc44.armada` | Armada build of ShadowBlip InputPlumber **with SSC FastRPC patches** (upstream PR [#590](https://github.com/ShadowBlip/InputPlumber/pull/590) still open; stock GitHub RPMs lack gyro) |
| `hexagonrpc` | `0.5.0-1.102302.fc44.armada` | Armada / linux-msm hexagonrpc |
| `libssc` | `0.4.4-1.102302.fc44.armada` | Armada / DylanVanAssche libssc |

Hashes: [`sha256sums.txt`](sha256sums.txt).

**Revisit:** rebase Armada SSC patches onto InputPlumber ≥0.85 once PR 590
lands (or maintain a NeoOS patch series).
