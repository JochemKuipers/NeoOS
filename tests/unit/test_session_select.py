"""Tests for neoos-session-select and frontend.conf."""
from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SESSION_BIN = ROOT / "system_files/usr/bin/neoos-session-select"
FRONTEND_CONF = ROOT / "system_files/usr/share/gamescope-session-plus/sessions.d/neoos.conf"
NESTED = ROOT / "system_files/usr/bin/neoos-nested-launch"


class TestFrontendConf(unittest.TestCase):
    def test_clientcmd_is_neostation_game_mode(self) -> None:
        text = FRONTEND_CONF.read_text(encoding="utf-8")
        self.assertIn('CLIENTCMD="/usr/bin/neostation --game-mode"', text)


class TestSessionSelect(unittest.TestCase):
    def test_bash_syntax(self) -> None:
        subprocess.run(["bash", "-n", str(SESSION_BIN)], check=True)
        subprocess.run(["bash", "-n", str(NESTED)], check=True)

    def test_default_status_is_gamemode(self) -> None:
        env = os.environ.copy()
        with tempfile.TemporaryDirectory() as tmp:
            env["HOME"] = tmp
            env["XDG_CONFIG_HOME"] = str(Path(tmp) / ".config")
            env["XDG_RUNTIME_DIR"] = str(Path(tmp) / "run")
            Path(env["XDG_RUNTIME_DIR"]).mkdir()
            out = subprocess.check_output(
                [str(SESSION_BIN), "status"], env=env, text=True
            )
            self.assertIn("default=gamemode", out)
            self.assertIn("pending=none", out)

    def test_set_default_desktop(self) -> None:
        env = os.environ.copy()
        with tempfile.TemporaryDirectory() as tmp:
            env["HOME"] = tmp
            env["XDG_CONFIG_HOME"] = str(Path(tmp) / ".config")
            env["XDG_RUNTIME_DIR"] = str(Path(tmp) / "run")
            Path(env["XDG_RUNTIME_DIR"]).mkdir()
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

    def test_switch_writes_pending(self) -> None:
        env = os.environ.copy()
        with tempfile.TemporaryDirectory() as tmp:
            env["HOME"] = tmp
            conf = Path(tmp) / ".config"
            run = Path(tmp) / "run"
            conf.mkdir()
            run.mkdir()
            env["XDG_CONFIG_HOME"] = str(conf)
            env["XDG_RUNTIME_DIR"] = str(run)
            subprocess.run(
                [str(SESSION_BIN), "desktop"],
                env=env,
                check=True,
                capture_output=True,
            )
            pending = (conf / "neoos" / "pending-session").read_text().strip()
            self.assertEqual(pending, "desktop")


class TestNestedLaunch(unittest.TestCase):
    def test_runs_command(self) -> None:
        out = subprocess.check_output(
            [str(NESTED), "--", "bash", "-c", "echo nested-ok"], text=True
        )
        self.assertEqual(out.strip(), "nested-ok")


if __name__ == "__main__":
    unittest.main()
