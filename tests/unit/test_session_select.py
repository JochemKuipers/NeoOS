"""Tests for neoos-session-select stub and frontend.conf."""
from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SESSION_BIN = ROOT / "system_files/usr/bin/neoos-session-select"
FRONTEND_CONF = ROOT / "system_files/usr/share/gamescope-session-plus/sessions.d/neoos.conf"


class TestFrontendConf(unittest.TestCase):
    def test_clientcmd_is_neostation_game_mode(self) -> None:
        text = FRONTEND_CONF.read_text(encoding="utf-8")
        self.assertIn('CLIENTCMD="/usr/bin/neostation --game-mode"', text)


class TestSessionSelect(unittest.TestCase):
    def test_bash_syntax(self) -> None:
        subprocess.run(["bash", "-n", str(SESSION_BIN)], check=True)

    def test_default_status_is_gamemode(self) -> None:
        env = os.environ.copy()
        with tempfile.TemporaryDirectory() as tmp:
            env["HOME"] = tmp
            env["XDG_CONFIG_HOME"] = str(Path(tmp) / ".config")
            out = subprocess.check_output(
                [str(SESSION_BIN), "status"], env=env, text=True
            )
            self.assertIn("default=gamemode", out)

    def test_set_default_desktop(self) -> None:
        env = os.environ.copy()
        with tempfile.TemporaryDirectory() as tmp:
            env["HOME"] = tmp
            env["XDG_CONFIG_HOME"] = str(Path(tmp) / ".config")
            subprocess.run(
                [str(SESSION_BIN), "set-default", "desktop"],
                env=env,
                check=True,
                capture_output=True,
            )
            out = subprocess.check_output(
                [str(SESSION_BIN), "status"], env=env, text=True
            )
            self.assertIn("default=desktop", out)


if __name__ == "__main__":
    unittest.main()
