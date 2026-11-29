"""SteamOS-shaped firstboot host/flag tests."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HOST = ROOT / "system_files/usr/libexec/neoos/neoos-host"
FIRSTBOOT = ROOT / "system_files/usr/libexec/neoos/neoos-firstboot"


class TestFirstbootOobe(unittest.TestCase):
    def test_scripts_syntax(self) -> None:
        subprocess.run(["bash", "-n", str(FIRSTBOOT)], check=True)

    def test_complete_requires_password(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env = {
                **os.environ,
                "HOME": tmp,
                "XDG_STATE_HOME": str(Path(tmp) / "state"),
                "XDG_CONFIG_HOME": str(Path(tmp) / "config"),
                "NEOOS_VAR_LIB": str(Path(tmp) / "var"),
                "PATH": f"{FIRSTBOOT.parent}:{os.environ.get('PATH', '')}",
            }
            # Put neoos-firstboot on PATH via symlink in tmp/bin
            bindir = Path(tmp) / "bin"
            bindir.mkdir()
            (bindir / "neoos-firstboot").symlink_to(FIRSTBOOT)
            env["PATH"] = f"{bindir}:{env['PATH']}"

            out = subprocess.run(
                ["python3", str(HOST), "CompleteFirstboot"],
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(out.returncode, 0)
            self.assertIn("password", out.stdout.lower() + out.stderr.lower())

    def test_flow_marks_done(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            var = Path(tmp) / "var"
            bindir = Path(tmp) / "bin"
            bindir.mkdir()
            (bindir / "neoos-firstboot").symlink_to(FIRSTBOOT)
            env = {
                **os.environ,
                "HOME": tmp,
                "XDG_STATE_HOME": str(Path(tmp) / "state"),
                "XDG_CONFIG_HOME": str(Path(tmp) / "config"),
                "NEOOS_VAR_LIB": str(var),
                "PATH": f"{bindir}:{os.environ.get('PATH', '')}",
            }

            def call(method: str, args: str = "{}") -> dict:
                raw = subprocess.check_output(
                    ["python3", str(HOST), method, args], env=env, text=True
                )
                return json.loads(raw)

            fb = call("GetFirstboot")
            self.assertTrue(fb["needed"])
            call("SetFirstbootStep", '{"step":"password"}')
            # Simulate password mark without real chpasswd
            subprocess.check_call(
                [str(FIRSTBOOT), "mark-password"],
                env={**env, "NEOOS_VAR_LIB": str(var)},
            )
            done = call("CompleteFirstboot")
            self.assertTrue(done.get("ok"))
            self.assertTrue((var / "firstboot-done").is_file())
            fb2 = call("GetFirstboot")
            self.assertFalse(fb2["needed"])


if __name__ == "__main__":
    unittest.main()
