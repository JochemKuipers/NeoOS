"""Carry-over path filters for neoos-installer."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "packages/installer"))
from neoos_installer_carry import _should_skip_minimal  # noqa: E402


class TestCarryMinimalFilter(unittest.TestCase):
    def test_skips_roms_and_proton_dirs(self) -> None:
        root = Path("/var/home/neoos/user-data")
        self.assertTrue(_should_skip_minimal(root / "roms" / "nes" / "a.nes", root))
        self.assertTrue(_should_skip_minimal(root / "Proton" / "pfx", root))

    def test_allows_sqlite(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            db = root / "data.sqlite"
            db.write_bytes(b"x" * 100)
            self.assertFalse(_should_skip_minimal(db, root))

    def test_skips_huge_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            big = root / "blob.bin"
            big.write_bytes(b"0" * (49 * 1024 * 1024))
            self.assertTrue(_should_skip_minimal(big, root))


if __name__ == "__main__":
    unittest.main()
