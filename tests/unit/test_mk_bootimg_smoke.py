"""Smoke: mk-neoos-bootimg packs ANDROID! header (needs mkbootimg + vendor DTBs)."""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MK = ROOT / "system_files/usr/libexec/neoos/mk-neoos-bootimg"
KERNEL = ROOT / "vendor/linux-neoos/boot/from-rocknix-20261101/KERNEL"
DTB_DIR = ROOT / "vendor/linux-neoos/boot/dtbs"


@unittest.skipUnless(KERNEL.is_file(), "ROCKNIX KERNEL extract missing (lab)")
@unittest.skipUnless(DTB_DIR.is_dir(), "DTBs missing")
class TestMkBootimgSmoke(unittest.TestCase):
    def test_packs_android_header(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            ramdisk = td_path / "ramdisk.img"
            subprocess.run(
                "echo | cpio -o -H newc 2>/dev/null | gzip -n > ramdisk.img",
                shell=True,
                cwd=td,
                check=True,
            )
            dtb_list = td_path / "dtbs.txt"
            dtb_list.write_text("qcs8550-ayn-odin2\n")
            out = td_path / "KERNEL"
            env = {
                **dict(**{k: v for k, v in __import__("os").environ.items()}),
                "NEOOS_LIB": str(ROOT / "system_files/usr/lib/neoos"),
                "NEOOS_DTB_LIST": str(dtb_list),
            }
            subprocess.run(
                [
                    "bash",
                    str(MK),
                    str(out),
                    "--kernel",
                    str(KERNEL),
                    "--ramdisk",
                    str(ramdisk),
                    "--dtb-dir",
                    str(DTB_DIR),
                    "--options",
                    "ostree=/ostree/boot.1/neoos/0 quiet",
                ],
                check=True,
                env=env,
            )
            self.assertTrue(out.read_bytes().startswith(b"ANDROID!"))


if __name__ == "__main__":
    unittest.main()
