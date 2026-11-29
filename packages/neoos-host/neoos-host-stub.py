#!/usr/bin/env python3
"""Dev copy of neoos-host — keep in sync with system_files/usr/libexec/neoos/neoos-host."""

from __future__ import annotations

import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HOST = ROOT / "system_files/usr/libexec/neoos/neoos-host"
sys.argv[0] = str(HOST)
runpy.run_path(str(HOST), run_name="__main__")
