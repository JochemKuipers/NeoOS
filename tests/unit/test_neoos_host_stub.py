"""Tests for neoos-host stub surface."""
from __future__ import annotations

import json
import subprocess
import unittest
from pathlib import Path

STUB = Path(__file__).resolve().parents[2] / "packages/neoos-host/neoos-host-stub.py"


class TestNeoosHostStub(unittest.TestCase):
    def test_get_status_remote_off(self) -> None:
        out = subprocess.check_output(["python3", str(STUB), "GetStatus"], text=True)
        data = json.loads(out)
        self.assertFalse(data["remote_ssh"])
        self.assertFalse(data["remote_desktop"])
        self.assertFalse(data["tailscale"])

    def test_default_session_gamemode(self) -> None:
        out = subprocess.check_output(
            ["python3", str(STUB), "GetDefaultSession"], text=True
        )
        self.assertEqual(json.loads(out), "gamemode")


if __name__ == "__main__":
    unittest.main()
