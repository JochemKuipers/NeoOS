"""neoos-import-windows registers a JSON library entry."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "system_files/usr/bin/neoos-import-windows"


class TestWindowsImport(unittest.TestCase):
    def test_registers_json(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            home = Path(td)
            exe = home / "game.exe"
            exe.write_bytes(b"MZ")
            env = os.environ.copy()
            env["HOME"] = str(home)
            env["NEOOS_WINDOWS_PREFIX"] = str(home / "pfx")
            p = subprocess.run(
                ["bash", str(SCRIPT), str(exe)],
                capture_output=True,
                text=True,
                env=env,
                check=True,
            )
            data = json.loads(p.stdout)
            self.assertEqual(data["kind"], "windows")
            self.assertEqual(data["path"], str(exe.resolve()))
            self.assertTrue((home / "NeoOS/library/windows" / f"{data['id']}.json").is_file())


if __name__ == "__main__":
    unittest.main()
