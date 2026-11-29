"""neoos-installer size presets."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "packages/installer"))
from neoos_installer_presets import MIN_NEOOS_GIB, allocate  # noqa: E402


class TestInstallerPresets(unittest.TestCase):
    def test_neoos_large(self) -> None:
        android, neoos = allocate("neoos_large", userdata_total_gib=200, android_used_gib=10)
        self.assertEqual(android, 10)
        self.assertEqual(neoos, 190)

    def test_keep_android_refuses_tiny_neoos(self) -> None:
        with self.assertRaises(ValueError):
            allocate(
                "keep_android_large",
                userdata_total_gib=40,
                android_used_gib=20,
            )

    def test_balanced_splits_window(self) -> None:
        android, neoos = allocate("balanced", userdata_total_gib=200, android_used_gib=10)
        self.assertGreaterEqual(neoos, MIN_NEOOS_GIB)
        self.assertAlmostEqual(android + neoos, 200.0, places=0)

    def test_custom(self) -> None:
        android, neoos = allocate(
            "custom",
            userdata_total_gib=200,
            android_used_gib=10,
            custom_android_gib=50,
        )
        self.assertEqual(android, 50)
        self.assertEqual(neoos, 150)


if __name__ == "__main__":
    unittest.main()
