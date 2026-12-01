"""Unit tests for SD game-storage pending flag helpers."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "packages/installer"))

from neoos_installer_sd_format import (  # noqa: E402
    GAMES_LABEL,
    PENDING_NAME,
    clear_pending,
    pending_path,
    write_pending,
)


class TestSdFormatPending(unittest.TestCase):
    def test_write_and_clear_pending(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = write_pending(root, disk_hint="/dev/mmcblk0")
            self.assertTrue(path.is_file())
            self.assertEqual(path.name, PENDING_NAME)
            self.assertIn(GAMES_LABEL, path.read_text())
            clear_pending(root / "var/lib/neoos")
            self.assertFalse(pending_path(root / "var/lib/neoos").is_file())


if __name__ == "__main__":
    unittest.main()
