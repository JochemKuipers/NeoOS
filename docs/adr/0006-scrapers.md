# ADR 0006: Multi-scraper metadata

## Status

Accepted (re-check ToS before 1.0)

## Context

Upstream NeoStation uses ScreenScraper only. Need TGDB fallback for retro and
SteamGridDB for Windows/PC, with per-field / per-game mix.

## Decision

- Retro order: ScreenScraper → TheGamesDB.
- Windows/PC: SteamGridDB first.
- Per-field, per-game overrides; scrape selected fields only.
- Project TGDB API key; SGDB project or user key (user override in settings).
- Local cache; NOTICE + in-app attribution; no CDN rehost.

## Consequences

- Maintainers must request TGDB project key before scraper milestone.
- Re-verify SGDB/TGDB ToS before public 1.0.
