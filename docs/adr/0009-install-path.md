# ADR 0009: Install path — SD writer then optional internal

## Status

Accepted

## Context

Users need a safe path from zero to booting NeoOS, then optionally installing
alongside Android without bricking ABL.

## Decision

1. Host **NeoOS Image Writer** GUI (`tools/sd-writer`, Avalonia): manufacturer →
   device → channel → download matching image → removable disk write + verify,
   OpenABL next-steps (ROCKNIX Image Burner–style).
2. Boot from SD; optional on-device **`neoos-installer`** to internal UFS.
3. Android size presets: Keep Android large | Balanced | NeoOS large | Custom.
   Floors: Android ≥8 GiB, NeoOS root ≥~32 GiB (Armada-proven).
4. Shrink userdata warns of Android factory reset; reuse prior Linux region when present.

## Consequences

- OpenABL flash remains human-gated (brick risk).
- SD remains recovery media after internal install.
