"""Carry live SD user state onto an internal install target.

minimal — NeoStation config/DB/themes, SSH keys, Wi‑Fi; skip game/ROM bulk.
full    — entire /var/home plus the same system credentials.
none    — no-op.
"""

from __future__ import annotations

import contextlib
import os
import shutil
from pathlib import Path

# Directory names skipped in *minimal* mode (case-insensitive match on any path part).
_MINIMAL_SKIP_DIR_NAMES = frozenset(
    {
        "proton",
        "steam",
        "steamapps",
        "compatdata",
        "pfx",
        "prefix",
        "roms",
        "rom",
        "games",
        "game",
        "downloads",
        "cache",
        ".cache",
        "mesa_shader_cache",
        "flatpak",
        "containers",
        "podman",
        "docker",
    }
)

# Per-file ceiling for minimal copies (blocks multi‑GB dumps under user-data).
_MINIMAL_MAX_FILE_BYTES = 48 * 1024 * 1024


def _should_skip_minimal(path: Path, root: Path) -> bool:
    try:
        rel_parts = path.relative_to(root).parts
    except ValueError:
        rel_parts = path.parts
    for part in rel_parts:
        if part.lower() in _MINIMAL_SKIP_DIR_NAMES:
            return True
    return bool(path.is_file() and path.stat().st_size > _MINIMAL_MAX_FILE_BYTES)


def _copy_file(src: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest, follow_symlinks=False)


def _copy_tree_filtered(src: Path, dest: Path, *, minimal: bool) -> int:
    """Return number of files copied."""
    if not src.exists():
        return 0
    count = 0
    if src.is_file():
        if minimal and _should_skip_minimal(src, src.parent):
            return 0
        _copy_file(src, dest)
        return 1
    for dirpath, dirnames, filenames in os.walk(src, followlinks=False):
        current = Path(dirpath)
        if minimal:
            dirnames[:] = [
                d
                for d in dirnames
                if d.lower() not in _MINIMAL_SKIP_DIR_NAMES
                and not _should_skip_minimal(current / d, src)
            ]
        rel = current.relative_to(src)
        dest_dir = dest / rel
        dest_dir.mkdir(parents=True, exist_ok=True)
        with contextlib.suppress(OSError):
            shutil.copystat(current, dest_dir, follow_symlinks=False)
        for name in filenames:
            s = current / name
            if minimal and _should_skip_minimal(s, src):
                continue
            if s.is_symlink() or s.is_file():
                _copy_file(s, dest_dir / name)
                count += 1
    return count


def _copy_nm(dest_root: Path) -> int:
    src = Path("/etc/NetworkManager/system-connections")
    dest = dest_root / "etc/NetworkManager/system-connections"
    if not src.is_dir():
        return 0
    n = _copy_tree_filtered(src, dest, minimal=False)
    for conf in dest.glob("*"):
        if conf.is_file():
            conf.chmod(0o600)
    return n


def _copy_ssh_keys(dest_var: Path) -> int:
    n = 0
    root_src = Path("/var/roothome/.ssh")
    if not root_src.is_dir():
        root_src = Path("/root/.ssh")
    if root_src.is_dir():
        n += _copy_tree_filtered(root_src, dest_var / "roothome/.ssh", minimal=False)
    home = Path("/var/home")
    if not home.is_dir():
        return n
    for user_home in home.iterdir():
        if not user_home.is_dir():
            continue
        ssh = user_home / ".ssh"
        if ssh.is_dir():
            n += _copy_tree_filtered(
                ssh, dest_var / "home" / user_home.name / ".ssh", minimal=False
            )
    return n


def _copy_homes(dest_var: Path, *, minimal: bool) -> int:
    src_home = Path("/var/home")
    dest_home = dest_var / "home"
    if not src_home.is_dir():
        return 0
    n = 0
    for user_home in src_home.iterdir():
        if not user_home.is_dir():
            continue
        dest_user = dest_home / user_home.name
        if minimal:
            # Curated NeoStation + shell config; never game bulk.
            for rel in (
                "user-data",
                ".config/neoos",
                ".config/systemd/user",
                ".config/gamescope",
                ".local/share/com.neogamelab.neostation",
                ".local/share/keyrings",
            ):
                s = user_home / rel
                if s.exists():
                    n += _copy_tree_filtered(s, dest_user / rel, minimal=True)
            # Dotfiles that are tiny and useful
            for name in (".bashrc", ".profile", ".bash_profile"):
                s = user_home / name
                if s.is_file():
                    n += _copy_tree_filtered(s, dest_user / name, minimal=True)
        else:
            n += _copy_tree_filtered(user_home, dest_user, minimal=False)
    return n


def carry_over(target_sysroot: Path, mode: str) -> dict:
    """Copy live credentials/settings into *target_sysroot* (mounted install root).

    *target_sysroot* is the installer's target mount (has ``var/`` and deploy ``etc/``).
    NetworkManager connections are written into the booted deployment's ``etc`` when
    present, else ``target_sysroot/etc``.
    """
    mode = (mode or "none").strip().lower()
    if mode in {"", "none", "skip", "no"}:
        return {"ok": True, "mode": "none", "files": 0}
    if mode not in {"minimal", "full"}:
        raise ValueError("carry mode must be none|minimal|full")

    var = target_sysroot / "var"
    var.mkdir(parents=True, exist_ok=True)

    deploys = sorted((target_sysroot / "ostree/deploy/default/deploy").glob("*.0"))
    etc_root = deploys[-1] if deploys else target_sysroot

    files = 0
    files += _copy_nm(etc_root)
    files += _copy_ssh_keys(var)
    files += _copy_homes(var, minimal=(mode == "minimal"))

    # Preserve neoos lab/state flags that are not firstboot-done.
    src_neoos = Path("/var/lib/neoos")
    if src_neoos.is_dir():
        dest_neoos = var / "lib/neoos"
        dest_neoos.mkdir(parents=True, exist_ok=True)
        for item in src_neoos.iterdir():
            if item.name in {"firstboot-done"}:
                continue
            if mode == "minimal" and item.name in {"lab"}:
                files += _copy_tree_filtered(item, dest_neoos / item.name, minimal=True)
            elif mode == "full" or item.name in {"lab", "firstboot-state.json"}:
                files += _copy_tree_filtered(item, dest_neoos / item.name, minimal=False)

    return {"ok": True, "mode": mode, "files": files}
