"""neoos_bootimg_cmdline / installer helpers — pure logic tests."""

from __future__ import annotations

import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BOOTIMG_ARGS = ROOT / "system_files/usr/lib/neoos/bootimg-args"


def cmdline(options: str) -> tuple[int, str]:
    script = f"""
set -e
source "{BOOTIMG_ARGS}"
neoos_bootimg_cmdline '{options}'
"""
    p = subprocess.run(["bash", "-c", script], capture_output=True, text=True)
    return p.returncode, p.stdout


class TestBootimgCmdline(unittest.TestCase):
    def test_ostree_leads(self) -> None:
        rc, out = cmdline("root=UUID=x ostree=/ostree/boot.1/foo quiet")
        self.assertEqual(rc, 0)
        self.assertTrue(out.startswith("ostree=/ostree/boot.1/foo"))
        self.assertIn("root=UUID=x", out)

    def test_missing_ostree_fails(self) -> None:
        rc, _ = cmdline("root=UUID=x quiet")
        self.assertNotEqual(rc, 0)

    def test_drops_ttyS0(self) -> None:
        rc, out = cmdline("ostree=/o console=ttyS0 quiet")
        self.assertEqual(rc, 0)
        self.assertNotIn("ttyS0", out)


if __name__ == "__main__":
    unittest.main()
