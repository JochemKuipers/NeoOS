# Multi-scraper metadata (NeoOS)

## Sources

| Source | Use |
|---|---|
| ScreenScraper | Retro default (existing) |
| TheGamesDB | Retro fallback / per-field |
| SteamGridDB | Windows/PC art |
| NeoAssets | Existing NeoStation provider |

## Mix rules

Resolver: `lib/utils/scraper_field_resolve.dart`

1. Per-game field override  
2. Per-field default  
3. Library default (retro → ScreenScraper, windows → SteamGridDB)  
4. Retro miss → TheGamesDB in the fallback chain  

## Keys / ToS

- SGDB: user or project API key in settings; attribute; local cache  
- TGDB: **project** API key (request when scrape work starts)  
- Re-check ToS before 1.0 (ADR 0006)

## Status

- Resolver + tests: done  
- Clients: `lib/services/scrapers/{steamgriddb,thegamesdb}_client.dart` + `test_pure/scrapers_client_test.dart`  
- Metadata settings UI for per-field mix + live API keys: next  
- TGDB: request **project** API key before enabling scrape in CI/release builds
