"""Android / NeoOS size presets for neoos-installer (docs/install/INTERNAL_INSTALL.md)."""

from __future__ import annotations

MIN_ANDROID_GIB = 8
MIN_NEOOS_GIB = 32


def shrinkable_window_gib(userdata_free_gib: float, android_used_gib: float) -> float:
    """GiB that can move from Android userdata into NeoOS (floor at min Android)."""
    return max(0.0, userdata_free_gib + android_used_gib - MIN_ANDROID_GIB)


def allocate(
    preset: str,
    *,
    userdata_total_gib: float,
    android_used_gib: float,
    custom_android_gib: float | None = None,
) -> tuple[float, float]:
    """Return (android_gib, neoos_gib). Raises ValueError if NeoOS would be too small."""
    free = max(0.0, userdata_total_gib - android_used_gib)
    window = shrinkable_window_gib(free, android_used_gib)
    # NeoOS gets everything we shrink from Android + current free (simplified model).
    # android_used stays; we only decide new android size >= max(used, MIN).
    floor_android = max(MIN_ANDROID_GIB, android_used_gib)

    if preset == "keep_android_large":
        android = userdata_total_gib - MIN_NEOOS_GIB
        android = max(floor_android, android)
    elif preset == "balanced":
        android = floor_android + window * 0.5
    elif preset == "neoos_large":
        android = floor_android
    elif preset == "custom":
        if custom_android_gib is None:
            raise ValueError("custom_android_gib required")
        android = float(custom_android_gib)
        if android < floor_android or android > userdata_total_gib - MIN_NEOOS_GIB:
            raise ValueError("custom Android size out of range")
    else:
        raise ValueError(f"unknown preset: {preset}")

    neoos = userdata_total_gib - android
    if neoos < MIN_NEOOS_GIB:
        raise ValueError(f"NeoOS would be {neoos:.1f} GiB (< {MIN_NEOOS_GIB})")
    return round(android, 1), round(neoos, 1)
