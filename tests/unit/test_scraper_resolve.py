"""Stub resolver for multi-scraper field sources (M3 fleshes this out)."""
from __future__ import annotations

import unittest


def resolve_field_source(
    field: str,
    *,
    per_game: dict[str, str] | None = None,
    per_field_default: dict[str, str] | None = None,
    kind: str = "retro",
) -> str:
    """Return scraper id for a metadata field.

    kind: 'retro' | 'windows'
    """
    per_game = per_game or {}
    per_field_default = per_field_default or {}
    if field in per_game:
        return per_game[field]
    if field in per_field_default:
        return per_field_default[field]
    if kind == "windows":
        return "steamgriddb"
    # retro default chain head
    return "screenscraper"


class TestScraperResolve(unittest.TestCase):
    def test_retro_default_screenscraper(self) -> None:
        self.assertEqual(resolve_field_source("cover"), "screenscraper")

    def test_windows_default_sgdb(self) -> None:
        self.assertEqual(
            resolve_field_source("cover", kind="windows"), "steamgriddb"
        )

    def test_per_game_override_wins(self) -> None:
        self.assertEqual(
            resolve_field_source(
                "cover",
                per_game={"cover": "thegamesdb"},
                per_field_default={"cover": "screenscraper"},
            ),
            "thegamesdb",
        )

    def test_per_field_default(self) -> None:
        self.assertEqual(
            resolve_field_source(
                "description",
                per_field_default={"description": "thegamesdb"},
            ),
            "thegamesdb",
        )


if __name__ == "__main__":
    unittest.main()
