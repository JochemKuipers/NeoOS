"""Tests for neoos-host surface."""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

HOST = Path(__file__).resolve().parents[2] / "system_files/usr/libexec/neoos/neoos-host"
FIRSTBOOT = Path(__file__).resolve().parents[2] / "system_files/usr/libexec/neoos/neoos-firstboot"


class TestNeoosHost(unittest.TestCase):
    def _run(self, *args: str, env: dict | None = None) -> str:
        e = os.environ.copy()
        if env:
            e.update(env)
        return subprocess.check_output(["python3", str(HOST), *args], env=e, text=True)

    def test_get_status_remote_off(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env = {
                "HOME": tmp,
                "XDG_STATE_HOME": str(Path(tmp) / "state"),
                "XDG_CONFIG_HOME": str(Path(tmp) / "config"),
            }
            data = json.loads(self._run("GetStatus", env=env))
            self.assertFalse(data["remote_ssh"])
            self.assertFalse(data["remote_desktop"])
            self.assertFalse(data["tailscale"])
            self.assertTrue(data["neoos"])
            self.assertEqual(data["default_session"], "gamemode")

    def test_default_session_gamemode(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env = {
                "HOME": tmp,
                "XDG_STATE_HOME": str(Path(tmp) / "state"),
                "XDG_CONFIG_HOME": str(Path(tmp) / "config"),
            }
            self.assertEqual(
                json.loads(self._run("GetDefaultSession", env=env)), "gamemode"
            )

    def test_set_remote_persists(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env = {
                "HOME": tmp,
                "XDG_STATE_HOME": str(Path(tmp) / "state"),
                "XDG_CONFIG_HOME": str(Path(tmp) / "config"),
            }
            out = json.loads(
                self._run("SetRemote", '{"remote_ssh": true}', env=env)
            )
            self.assertTrue(out["remote_ssh"])
            status = json.loads(self._run("GetStatus", env=env))
            self.assertTrue(status["remote_ssh"])
            self.assertFalse(status["tailscale"])


class TestFirstboot(unittest.TestCase):
    def test_bash_syntax(self) -> None:
        subprocess.run(["bash", "-n", str(FIRSTBOOT)], check=True)


if __name__ == "__main__":
    unittest.main()
