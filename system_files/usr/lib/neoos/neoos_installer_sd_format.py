"""Format the installer SD as a single game-storage volume (ext4 NEOOS_GAMES).

Must not run while that SD is the live root. After SD→internal install, write a
pending flag onto the target; once booted from internal, FormatSdApply wipes the
card for ROMs/games.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

PENDING_NAME = "pending-sd-format"
GAMES_LABEL = "NEOOS_GAMES"


def _run(cmd: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, check=check, text=True, capture_output=True)


def _output(cmd: list[str]) -> str:
    return _run(cmd, check=True).stdout.strip()


def root_block_device() -> str | None:
    """Whole-disk node that backs ``/`` (e.g. ``/dev/mmcblk0``), or None."""
    try:
        src = _output(["findmnt", "-no", "SOURCE", "/"])
    except (OSError, subprocess.CalledProcessError):
        return None
    node = src.split("[", 1)[0].strip()
    if not node.startswith("/dev/"):
        return None
    # Resolve partition → disk via sysfs
    name = Path(node).name  # mmcblk0p3 / sda4
    sys_dev = Path("/sys/class/block") / name
    if not sys_dev.exists():
        return None
    if (sys_dev / "partition").is_file():
        parent = sys_dev.resolve().parent.name
        return f"/dev/{parent}"
    return f"/dev/{name}"


def list_mmc_disks() -> list[str]:
    """Removable-style SD whole disks (skip boot*/rpmb partitions)."""
    block = Path("/sys/class/block")
    if not block.is_dir():
        return []
    out: list[str] = []
    for entry in sorted(block.iterdir()):
        name = entry.name
        if not name.startswith("mmcblk"):
            continue
        if "boot" in name or "rpmb" in name:
            continue
        if (entry / "partition").is_file():
            continue
        out.append(f"/dev/{name}")
    return out


def pick_format_disk() -> str | None:
    """First mmc disk that is not the live root disk."""
    root = root_block_device()
    for disk in list_mmc_disks():
        if root and disk == root:
            continue
        return disk
    return None


def disk_size_gib(disk: str) -> float:
    try:
        sectors = int((Path("/sys/class/block") / Path(disk).name / "size").read_text())
        return round(sectors * 512 / (1024**3), 1)
    except (OSError, ValueError):
        return 0.0


def pending_path(var_lib: Path | None = None) -> Path:
    base = var_lib or Path(os.environ.get("NEOOS_VAR_LIB", "/var/lib/neoos"))
    return base / PENDING_NAME


def write_pending(target_sysroot: Path, *, disk_hint: str | None = None) -> Path:
    """Create pending flag on the *internal* install (``target/var/lib/neoos``)."""
    neoos = target_sysroot / "var/lib/neoos"
    neoos.mkdir(parents=True, exist_ok=True)
    path = neoos / PENDING_NAME
    payload = {"label": GAMES_LABEL, "disk_hint": disk_hint}
    path.write_text(json.dumps(payload) + "\n", encoding="utf-8")
    return path


def clear_pending(var_lib: Path | None = None) -> None:
    p = pending_path(var_lib)
    if p.is_file():
        p.unlink()


def detect(*, var_lib: Path | None = None) -> dict:
    root = root_block_device()
    disk = pick_format_disk()
    pending = pending_path(var_lib).is_file()
    booted_from_sd = bool(root and "mmcblk" in root)
    can_now = disk is not None and not booted_from_sd
    return {
        "available": disk is not None,
        "can_format_now": can_now,
        "pending": pending,
        "booted_from_sd": booted_from_sd,
        "disk": disk,
        "root_disk": root,
        "size_gib": disk_size_gib(disk) if disk else 0.0,
        "label": GAMES_LABEL,
        "skip_default": True,
    }


def _umount_disk(disk: str) -> None:
    name = Path(disk).name
    # Unmount partitions deepest-first
    mounts: list[tuple[int, str]] = []
    try:
        findmnt = _output(["findmnt", "-rn", "-o", "TARGET,SOURCE"])
    except (OSError, subprocess.CalledProcessError):
        findmnt = ""
    for line in findmnt.splitlines():
        parts = line.split()
        if len(parts) < 2:
            continue
        target, source = parts[0], parts[1]
        src_node = source.split("[", 1)[0]
        if Path(src_node).name.startswith(name):
            mounts.append((target.count("/"), target))
    for _, target in sorted(mounts, reverse=True):
        _run(["umount", "-R", target], check=False)


def format_sd_for_games(disk: str | None = None, *, var_lib: Path | None = None) -> dict:
    """Wipe *disk* and create one ext4 partition labeled NEOOS_GAMES."""
    info = detect(var_lib=var_lib)
    if info["booted_from_sd"]:
        raise RuntimeError("cannot format SD while booted from it — boot internal first")
    disk = disk or info["disk"]
    if not disk:
        raise RuntimeError("no SD card found")
    root = info["root_disk"]
    if root and disk == root:
        raise RuntimeError("refusing to format the root disk")

    _umount_disk(disk)
    _run(["wipefs", "-a", disk], check=False)
    # Single Linux partition spanning the card (sfdisk matches neoos-installer).
    script = "label: gpt\n,+,L\n"
    proc = subprocess.run(
        ["sfdisk", "--wipe", "always", disk],
        input=script,
        text=True,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError((proc.stderr or proc.stdout or "sfdisk failed").strip())
    part = f"{disk}p1" if "mmcblk" in disk or "nvme" in disk else f"{disk}1"
    # Wait for udev
    _run(["udevadm", "settle"], check=False)
    if not Path(part).exists():
        raise RuntimeError(f"partition {part} missing after sfdisk")
    _run(["mkfs.ext4", "-F", "-L", GAMES_LABEL, part])
    clear_pending(var_lib)
    return {
        "ok": True,
        "disk": disk,
        "partition": part,
        "label": GAMES_LABEL,
        "size_gib": disk_size_gib(disk),
    }
