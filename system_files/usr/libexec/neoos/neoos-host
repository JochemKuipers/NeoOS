#!/usr/bin/env python3
"""Minimal neoos-host stub — real D-Bus service in M1+.

Exposes the method names NeoStation will call so the fork can develop against
a stable surface before privileged backends exist.
"""
from __future__ import annotations

import json
import sys

METHODS = {
    "GetStatus": lambda: {"remote_ssh": False, "remote_desktop": False, "tailscale": False},
    "ListWifi": lambda: [],
    "GetDefaultSession": lambda: "gamemode",
}


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[1] in {"-h", "--help"}:
        print("Usage: neoos-host-stub <Method> [json-args]", file=sys.stderr)
        print("Methods:", ", ".join(sorted(METHODS)), file=sys.stderr)
        return 2
    name = argv[1]
    if name not in METHODS:
        print(json.dumps({"error": f"unknown method: {name}"}))
        return 1
    print(json.dumps(METHODS[name]()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
