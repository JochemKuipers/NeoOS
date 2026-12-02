#!/usr/bin/python3
"""Install the running NeoOS image alongside Android on internal storage.

Derived from Armada armada-installer (GPL); NeoOS partlabels + OpenABL KERNEL.
"""

import argparse
import fcntl
import hashlib
import html
import json
import os
import platform
import re
import select
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import tomllib
from contextlib import contextmanager, suppress
from dataclasses import asdict, dataclass, replace
from pathlib import Path

MIB = 1024**2
GIB = 1024**3
ESP_SIZE, BOOT_SIZE, ROOT_MIN, ANDROID_MIN = 512 * MIB, GIB, 32 * GIB, 8 * GIB
RESERVE = ESP_SIZE + BOOT_SIZE + ROOT_MIN + 64 * MIB
ESP_TYPE = "c12a7328-f81f-11d2-ba4b-00a0c93ec93b"
LINUX_TYPE = "0fc63daf-8483-4772-8e79-3d69d8477de4"
BTRFS_OPTS = "noatime,compress=zstd:1,discard=async"
SELF = "/usr/libexec/neoos/neoos-installer"
BOOTIMG = "/usr/libexec/neoos/neoos-bootimg-update"
ICON = "neoos-installer"
EFIUPDATE = "/usr/libexec/neoos/neoos-efi-update"
SOURCE_KERNEL = Path(os.environ.get("NEOOS_SOURCE_KERNEL", "/boot/efi/KERNEL"))
# OpenABL header-v0 geometry (must match system_files/usr/lib/neoos/bootimg-args).
BOOTIMG_MK_ARGS = [
    "--base",
    "0x10000000",
    "--pagesize",
    "2048",
    "--kernel_offset",
    "0x00008000",
    "--ramdisk_offset",
    "0x06000000",
    "--tags_offset",
    "0x00000100",
    "--header_version",
    "0",
    "--os_version",
    "12.0.0",
]
CMDLINE_MAX = 512
RECOVERY = (
    "To retry from SD, select SD as the boot source in ABL and re-run the installer. "
    "To abandon the internal installation, select UNINSTALL CFW in ABL."
)


class Error(Exception):
    pass


class Cancelled(Exception):
    pass


class Interrupted(Error):
    def __init__(self, signum):
        self.signum = signum
        super().__init__(f"operation interrupted by signal {signum}")


def run(*args, capture=False, check=True, input=None, **kwargs):
    args = [str(arg) for arg in args]
    kwargs.setdefault("stdout", subprocess.PIPE if capture else None)
    kwargs.setdefault("stderr", subprocess.PIPE if capture else None)
    if input is not None:
        kwargs["stdin"] = subprocess.PIPE
    child = subprocess.Popen(args, text=True, **kwargs)
    previous, interrupted = {}, []

    def forward(signum, _frame):
        interrupted.append(signum)
        child.send_signal(signum)

    try:
        for signum in (signal.SIGHUP, signal.SIGINT, signal.SIGTERM):
            previous[signum] = signal.signal(signum, forward)
        out, err = child.communicate(input)
    finally:
        for signum, handler in previous.items():
            signal.signal(signum, handler)
    if interrupted:
        raise Interrupted(interrupted[0])
    if check and child.returncode:
        raise Error(
            f"{shlex.join(args)} failed ({child.returncode})" + (f": {err.strip()}" if err else "")
        )
    return subprocess.CompletedProcess(args, child.returncode, out, err)


def output(*args):
    return run(*args, capture=True).stdout.strip()


def ostree_api():
    import gi

    gi.require_version("OSTree", "1.0")
    from gi.repository import Gio, OSTree

    return Gio, OSTree


def repo_path(repo):
    # Libostree may return a /proc/self/fd path that child processes cannot use.
    return str(Path(repo.get_path().get_path()).resolve(strict=True))


def part_node(device, number):
    return f"{device}{'p' if device[-1].isdigit() else ''}{number}"


@dataclass(frozen=True)
class Partition:
    number: int
    start: int
    end: int
    name: str
    type: str
    uuid: str = ""
    attrs: str = ""


@dataclass(frozen=True)
class Table:
    device: str
    sector_size: int
    first: int
    last: int
    disk_id: str
    parts: tuple
    entry_count: int = 128
    unused: tuple = ()

    @classmethod
    def parse(cls, device, data):
        try:
            t = data["partitiontable"]
            sector = t["sectorsize"]
            if (
                t["label"] != "gpt"
                or t["unit"] != "sectors"
                or t["device"] != device
                or type(sector) is not int
                or sector not in (512, 4096)
            ):
                raise ValueError("expected a GPT disk with 512 or 4096 byte sectors")
            first, last = t["firstlba"], t["lastlba"]
            if type(first) is not int or type(last) is not int or not 0 < first < last:
                raise ValueError("invalid usable disk bounds")
            count = t.get("table-length", 128)
            if not re.fullmatch(r"[1-9][0-9]*", str(count)) or int(count) > 2**32 - 1:
                raise ValueError("invalid GPT entry count")
            count = int(count)
            parts, unused = [], []
            for p in t["partitions"]:
                node = p["node"]
                match = re.fullmatch(
                    re.escape(device) + ("p" if device[-1].isdigit() else "") + r"([1-9][0-9]*)",
                    node,
                )
                if not match or int(match[1]) > count:
                    raise ValueError("invalid partition number")
                if p["type"] == "00000000-0000-0000-0000-000000000000":
                    unused.append(int(match[1]))
                    continue
                if type(p["start"]) is not int or type(p["size"]) is not int or p["size"] <= 0:
                    raise ValueError("invalid partition extent or device node")
                if not isinstance(p.get("name", ""), str):
                    raise ValueError("invalid partition name")
                parts.append(
                    Partition(
                        int(match[1]),
                        p["start"],
                        p["start"] + p["size"],
                        p.get("name", ""),
                        p["type"].lower(),
                        p["uuid"].lower(),
                        p.get("attrs", ""),
                    )
                )
            ordered = sorted(parts, key=lambda p: p.start)
            if (
                len({p.number for p in parts} | set(unused)) != len(parts) + len(unused)
                or any(p.start < first or p.end > last + 1 for p in parts)
                or any(a.end > b.start for a, b in zip(ordered, ordered[1:], strict=False))
            ):
                raise ValueError("overlapping or out-of-bounds partitions")
            return cls(
                device,
                sector,
                first,
                last,
                t["id"].lower(),
                tuple(sorted(parts, key=lambda p: p.number)),
                count,
                tuple(sorted(unused)),
            )
        except (KeyError, TypeError, ValueError, AttributeError) as error:
            raise Error(f"Could not validate the partition table: {error}") from error

    def layout(self):
        userdata = [p for p in self.parts if p.name == "userdata"]
        if len(userdata) != 1:
            raise Error("Expected exactly one Android userdata partition")
        userdata = userdata[0]
        tail = tuple(
            sorted((p for p in self.parts if p.start >= userdata.end), key=lambda p: p.start)
        )
        return userdata, tail

    def info(self):
        userdata, tail = self.layout()
        android_gib = (userdata.end - userdata.start) * self.sector_size // GIB
        if tail:
            return dict(
                mode="occupied",
                partition_names=", ".join(
                    f"{part_node(self.device, p.number)} ({p.name or 'unnamed'})" for p in tail
                ),
                android_gib=android_gib,
                linux_gib=sum(p.end - p.start for p in tail) * self.sector_size // GIB,
            )
        maximum = (
            (userdata.end * self.sector_size // MIB * MIB)
            - align_up(userdata.start * self.sector_size)
            - RESERVE
        ) // GIB
        if maximum < ANDROID_MIN // GIB:
            return dict(mode="toosmall", needed_gib=RESERVE // GIB, android_current_gib=android_gib)
        return dict(
            mode="fresh",
            android_min_gib=ANDROID_MIN // GIB,
            android_max_gib=maximum,
            android_current_gib=android_gib,
        )


def align_up(value):
    return (value + MIB - 1) // MIB * MIB


def read_table(device):
    try:
        return Table.parse(device, json.loads(output("sfdisk", "--json", device)))
    except ValueError as error:
        raise Error(f"Invalid partition table output: {error}") from error


def table_fingerprint(table):
    ident = os.stat(table.device).st_rdev
    diskseq = (
        (Path("/sys/dev/block") / f"{os.major(ident)}:{os.minor(ident)}" / "diskseq")
        .read_text()
        .strip()
    )
    data = dict(table=asdict(table), device_id=ident, disk_sequence=diskseq)
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


@dataclass(frozen=True)
class Plan:
    table: Table
    operation: str
    userdata: Partition
    userdata_end: int
    remove: tuple
    create: tuple

    @classmethod
    def make(cls, table, userdata_gib=None):
        userdata, tail = table.layout()
        sector = table.sector_size
        end = max(p.end for p in (userdata, *tail))
        if tail:
            if userdata_gib is not None:
                raise Error("--userdata-gib only applies to a fresh install")
            operation, ud_end = "replace", userdata.end
            start = align_up(ud_end * sector) // sector
        else:
            info = table.info()
            if info["mode"] == "toosmall":
                raise Error("Not enough space for Android and NeoOS")
            if (
                type(userdata_gib) is not int
                or not info["android_min_gib"] <= userdata_gib <= info["android_max_gib"]
            ):
                raise Error(
                    f"Android size must be {info['android_min_gib']}..{info['android_max_gib']} GiB"
                )
            operation = "fresh"
            ud_end = (align_up(userdata.start * sector) + userdata_gib * GIB) // sector
            start = ud_end
        end = end * sector // MIB * MIB // sector
        if (end - start) * sector < ESP_SIZE + BOOT_SIZE + ROOT_MIN:
            raise Error(
                "Space after userdata is too small; use UNINSTALL CFW in ABL, then install with a smaller Android size"
            )
        used = {p.number for p in table.parts if p not in tail}
        preferred = [userdata.number + offset for offset in (1, 2, 3)]
        free = [number for number in range(1, table.entry_count + 1) if number not in used]
        numbers = preferred if all(number in free for number in preferred) else free[:3]
        if len(numbers) != 3:
            raise Error("Not enough free GPT partition slots")
        esp_end, boot_end = start + ESP_SIZE // sector, start + (ESP_SIZE + BOOT_SIZE) // sector
        create = (
            Partition(numbers[0], start, esp_end, "NEOOS", ESP_TYPE),
            Partition(numbers[1], esp_end, boot_end, "NEOOS_BOOT", LINUX_TYPE),
            Partition(numbers[2], boot_end, end, "NEOOS_ROOT", LINUX_TYPE),
        )
        return cls(table, operation, userdata, ud_end, tail, create)

    def describe(self):
        if self.operation == "replace":
            names = ", ".join(
                f"{part_node(self.table.device, p.number)} ({p.name or 'unnamed'})"
                for p in self.remove
            )
            return f"Erase ALL partitions after Android userdata on {self.table.device} ({names}) and install the running NeoOS image? All data in these partitions will be lost. Userdata and earlier partitions stay unchanged."
        size = (self.userdata_end - self.userdata.start) * self.table.sector_size // GIB
        return f"Install the running NeoOS image and resize Android to {size} GiB? All Android user data will be erased."

    def script(self):
        table = self.table
        lines = [
            "label: gpt",
            f"label-id: {table.disk_id}",
            "unit: sectors",
            f"first-lba: {table.first}",
            f"last-lba: {table.last}",
            f"sector-size: {table.sector_size}",
            f"table-length: {table.entry_count}",
        ]
        parts = [
            replace(p, end=self.userdata_end) if p == self.userdata else p
            for p in table.parts
            if p not in self.remove
        ] + list(self.create)
        for p in sorted(parts, key=lambda p: p.number):
            name = re.sub(r'["\\\x00-\x1f]', lambda m: f"\\x{ord(m[0]):02x}", p.name)
            fields = [
                f"start={p.start}",
                f"size={p.end - p.start}",
                f"type={p.type}",
                f'name="{name}"',
            ]
            if p.uuid:
                fields.append("uuid=" + p.uuid)
            if p.attrs:
                fields.append("attrs=" + json.dumps(p.attrs))
            lines.append(part_node(table.device, p.number) + ": " + ", ".join(fields))
        return "\n".join(lines) + "\n"

    def write(self):
        run(
            "sfdisk",
            "--no-reread",
            "--no-tell-kernel",
            "--wipe=never",
            "--wipe-partitions=never",
            self.table.device,
            input=self.script(),
        )

    def verify(self, actual):
        expected = {p.number: p for p in self.table.parts if p not in self.remove}
        expected[self.userdata.number] = replace(self.userdata, end=self.userdata_end)
        new = {p.number: p for p in self.create}
        if (
            (
                actual.device,
                actual.sector_size,
                actual.first,
                actual.last,
                actual.disk_id,
                actual.entry_count,
            )
            != (
                self.table.device,
                self.table.sector_size,
                self.table.first,
                self.table.last,
                self.table.disk_id,
                self.table.entry_count,
            )
            or actual.unused
            or {p.number for p in actual.parts} != expected.keys() | new.keys()
        ):
            raise Error("Partition table does not match the installation plan")
        for p in actual.parts:
            wanted = new.get(p.number)
            if (wanted and replace(p, uuid="", attrs="") != wanted) or (
                not wanted and p != expected[p.number]
            ):
                raise Error(f"Partition {p.number} does not match the installation plan")

    def verify_kernel(self):
        for p in (replace(self.userdata, end=self.userdata_end), *self.create):
            node = part_node(self.table.device, p.number)
            path = Path("/sys/class/block") / Path(self.table.device).name / Path(node).name
            try:
                ident = os.stat(node).st_rdev
                device_id = (path / "dev").read_text().strip()
                # Sysfs uses 512-byte sectors even on 4Kn disks.
                start = int((path / "start").read_text()) * 512
                size = int((path / "size").read_text()) * 512
            except (OSError, ValueError) as error:
                raise Error(
                    f"Could not verify the kernel partition mapping for {node}: {error}"
                ) from error
            if (
                device_id != f"{os.major(ident)}:{os.minor(ident)}"
                or start != p.start * self.table.sector_size
                or size != (p.end - p.start) * self.table.sector_size
            ):
                raise Error(
                    f"Kernel partition mapping for {node} does not match the installation plan"
                )


def discover_device(override=None):
    if override:
        device = str(Path(override).resolve(strict=True))
    else:
        disks = json.loads(output("lsblk", "--json", "--paths", "--output", "NAME,TYPE,PARTLABEL"))[
            "blockdevices"
        ]
        candidates = [
            d["name"]
            for d in disks
            if d["type"] == "disk"
            and any(p.get("partlabel") == "userdata" for p in d.get("children", []))
        ]
        if len(candidates) != 1:
            raise Error(
                "Could not uniquely identify internal storage; use --device or NEOOS_INTERNAL_DEVICE"
            )
        device = candidates[0]
    if not Path(device).is_block_device() or output("lsblk", "-dnro", "TYPE", device) != "disk":
        raise Error(f"{device} is not a whole block device")
    return device


def refuse_boot_disk(device):
    mount = "/sysroot" if Path("/sysroot").is_mount() else "/"
    source = output("findmnt", "--noheadings", "--output", "SOURCE", "--target", mount).split(
        "[", 1
    )[0]
    if not Path(source).is_block_device():
        raise Error("Cannot determine the boot disk; refusing to modify internal storage")
    ancestors = output(
        "lsblk", "--inverse", "--noheadings", "--raw", "--output", "MAJ:MIN", source
    ).splitlines()
    ident = os.stat(device).st_rdev
    if not ancestors or f"{os.major(ident)}:{os.minor(ident)}" in ancestors:
        raise Error("Refusing to modify the disk the running system booted from")


def require_idle(plan):
    parts = list(plan.remove)
    if plan.operation != "replace":
        parts.append(plan.userdata)
    mounted = {
        line.split()[2]
        for path in ("/proc/1/mountinfo", "/proc/self/mountinfo")
        for line in Path(path).read_text().splitlines()
    }
    swaps = {
        os.stat(line.split()[0]).st_rdev
        for line in Path("/proc/swaps").read_text().splitlines()[1:]
    }
    for p in parts:
        node = part_node(plan.table.device, p.number)
        ident = os.stat(node).st_rdev
        key = f"{os.major(ident)}:{os.minor(ident)}"
        if (
            key in mounted
            or ident in swaps
            or any((Path("/sys/dev/block") / key / "holders").iterdir())
        ):
            raise Error(
                f"{node} is in use; unmount it and disable its swap or device mappings before continuing"
            )


@dataclass
class SourceImage:
    repo: object
    checksum: str
    origin: object
    refs: dict

    @classmethod
    def read(cls, repo, deployment):
        _, OSTree = ostree_api()
        from gi.repository import GLib

        if deployment is None or deployment.get_unlocked() != OSTree.DeploymentUnlockedState.NONE:
            raise Error("A locked, booted OSTree deployment is required")
        origin = deployment.get_origin()
        if origin is None or any(
            origin.has_group(g) for g in ("rpmostree", "packages", "overrides", "modules")
        ):
            raise Error("Missing update origin or unsupported local package modifications")
        data, length = origin.to_data()
        origin = type(origin).new()
        origin.load_from_data(data, length, 0)
        ref = origin.get_string("origin", "container-image-reference")
        if not re.fullmatch(
            r"(?:ostree-image-signed:docker://|ostree-unverified-registry:|ostree-unverified-image:)[A-Za-z0-9_./:@+-]+",
            ref,
        ):
            raise Error("Unsupported container update origin")
        registry_ref = re.sub(
            r"^(?:ostree-image-signed:docker://|ostree-unverified-registry:(?:docker://)?|ostree-unverified-image:docker://)",
            "",
            ref,
        )
        if re.fullmatch(
            r"ghcr\.io/(?:armada-os|virtudude)/armada(?::[A-Za-z0-9_.-]+)?(?:@sha256:[0-9a-f]{64})?",
            registry_ref,
        ):
            origin.set_string(
                "origin",
                "container-image-reference",
                "ostree-image-signed:docker://" + registry_ref,
            )
        checksum = deployment.get_csum()
        try:
            metadata = cls.metadata(repo, checksum)
            manifest = json.loads(metadata["ostree.manifest"])
            config = json.loads(metadata["ostree.container.image-config"])
            if (
                not isinstance(config, dict)
                or not re.fullmatch(r"sha256:[0-9a-f]{64}", metadata["ostree.manifest-digest"])
                or manifest["schemaVersion"] != 2
                or not isinstance(manifest["layers"], list)
                or not manifest["layers"]
            ):
                raise ValueError("invalid image metadata")
            refs = {checksum: checksum}
            for layer in manifest["layers"]:
                digest = layer["digest"]
                if not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
                    raise ValueError("invalid layer digest")
                layer_ref = "ostree/container/blob/" + digest.replace(":", "_3A_")
                _, layer_commit = repo.resolve_rev(layer_ref, False)
                cls.metadata(repo, layer_commit)
                refs[layer_ref] = layer_commit
        except (KeyError, TypeError, ValueError, GLib.Error) as error:
            raise Error(
                f"The selected deployment has no supported complete container image: {error}"
            ) from error
        return cls(repo, checksum, origin, refs)

    @staticmethod
    def metadata(repo, checksum):
        _, commit, state = repo.load_commit(checksum)
        if state:
            raise Error(f"Incomplete source commit: {checksum}")
        return commit.unpack()[0]

    def copy(self, target):
        repo = Path(target) / "ostree/repo"
        src = Path(repo_path(self.repo))
        try:
            run(
                "ostree",
                "pull-local",
                "--untrusted",
                "--disable-verify-bindings",
                f"--repo={repo}",
                str(src),
                *self.refs,
            )
            for ref, expected in self.refs.items():
                if output("ostree", "rev-parse", f"--repo={repo}", ref) != expected:
                    raise Error(f"Copied image reference does not match the source: {ref}")
            run("ostree", "fsck", f"--repo={repo}")
        except Error as error:
            # Lab SD trees often hardlink-mutate ostree objects (e.g. firmware under
            # /usr). pull-local then rejects checksums; mirror the repo instead.
            print(
                f"WARNING: ostree pull-local/fsck failed ({error}); mirroring source repo",
                flush=True,
            )
            self._mirror_repo(src, repo)
            for ref, expected in self.refs.items():
                if output("ostree", "rev-parse", f"--repo={repo}", ref) != expected:
                    raise Error(
                        f"Mirrored image reference does not match the source: {ref}"
                    ) from error

    @staticmethod
    def _mirror_repo(src: Path, dst: Path) -> None:
        for name in ("objects", "refs", "state"):
            s, d = src / name, dst / name
            if d.exists():
                shutil.rmtree(d)
            if s.is_dir():
                if shutil.which("rsync"):
                    run("rsync", "-a", f"{s}/", f"{d}/")
                else:
                    d.mkdir(parents=True, exist_ok=True)
                    run(
                        "bash",
                        "-c",
                        f"tar -C {shlex.quote(str(s))} -cf - . | tar -C {shlex.quote(str(d))} -xf -",
                    )
            elif s.exists():
                d.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(s, d)


@contextmanager
def locked_source():
    _, OSTree = ostree_api()
    sysroot = OSTree.Sysroot.new_default()
    sysroot.initialize_with_mount_namespace(None)
    if not sysroot.is_booted():
        raise Error("The installer must run from a booted OSTree system")
    run("mount", "--make-rprivate", "/")
    print("Waiting for the OSTree source lock...", flush=True)
    sysroot.lock()
    try:
        sysroot.load(None)
        _, repo = sysroot.get_repo(None)
        path = repo_path(repo)
        # fsck can mark damaged commits partial, even without repair options.
        run("mount", "--bind", path, path)
        try:
            run("mount", "-o", "remount,bind,ro", path)
            yield SourceImage.read(repo, sysroot.get_booted_deployment())
        finally:
            run("umount", path)
    finally:
        sysroot.unlock()


def base_kargs(directory=Path("/usr/lib/bootc/kargs.d")):
    args = []
    for path in sorted(directory.glob("*.toml")):
        with path.open("rb") as stream:
            data = tomllib.load(stream)
        if "match-architectures" in data and platform.machine() not in data["match-architectures"]:
            continue
        values = data.get("kargs", [])
        if not isinstance(values, list) or any(
            not isinstance(v, str) or any(c.isspace() for c in v) for v in values
        ):
            raise Error(f"Invalid kernel arguments in {path}")
        args.extend(
            v for v in values if not v.startswith(("root=", "boot=", "rootflags=", "ostree="))
        )
    return args


def configure_deployment(target, source, uuids, kargs):
    Gio, OSTree = ostree_api()
    sysroot = OSTree.Sysroot.new(Gio.File.new_for_path(str(target)))
    sysroot.load(None)
    deployments = sysroot.get_deployments()
    if len(deployments) != 1 or deployments[0].get_csum() != source.checksum:
        raise Error("Target does not contain exactly the selected deployment")
    deployment = deployments[0]
    if deployment.get_origin().get_string(
        "origin", "container-image-reference"
    ) != source.origin.get_string("origin", "container-image-reference"):
        raise Error("Target update origin does not match the selected image")
    root = (
        target
        / "ostree/deploy"
        / deployment.get_osname()
        / "deploy"
        / f"{source.checksum}.{deployment.get_deployserial()}"
    )
    (root / "etc/fstab").write_text(
        f"UUID={uuids['boot']} /boot auto ro 0 0\n"
        f"UUID={uuids['esp']} /boot/efi vfat umask=0077,shortname=winnt 0 2\n"
        f"UUID={uuids['root']} /var btrfs {BTRFS_OPTS},subvol=var 0 0\n"
        f"UUID={uuids['root']} /var/home btrfs {BTRFS_OPTS},subvol=home 0 0\n"
    )
    entries = list((target / "boot/loader/entries").glob("*.conf"))
    if len(entries) != 1:
        raise Error("Expected one boot entry for the new installation")
    entry = entries[0]
    fields = dict(line.split(None, 1) for line in entry.read_text().splitlines() if line.strip())
    pointers = [arg for arg in fields.get("options", "").split() if arg.startswith("ostree=")]
    if len(pointers) != 1 or not fields.get("linux") or not fields.get("initrd"):
        raise Error("Incomplete boot entry")
    if (target / pointers[0].split("=", 1)[1].lstrip("/")).resolve(strict=True) != root.resolve():
        raise Error("Boot entry does not reference the selected deployment")
    linux, initrd = (
        fields[key] if fields[key].startswith("/boot/") else "/boot" + fields[key]
        for key in ("linux", "initrd")
    )
    # Keep rootflags minimal on the OpenABL cmdline (commas/colons have bitten ABL
    # length and parsing). Full btrfs opts stay in fstab for /var.
    options = [
        f"root=UUID={uuids['root']}",
        "rw",
        f"boot=UUID={uuids['boot']}",
        "console=tty0",
        *kargs,
        "rootflags=subvol=root",
        "ostree.prepare-root.composefs=0",
        pointers[0],
    ]
    entry.write_text(
        f"title NeoOS\nversion {fields.get('version', '1')}\noptions {' '.join(options)}\n"
        f"linux {linux}\ninitrd {initrd}\nfdtdir {Path(linux).parent}/dtb\n"
    )


def neoos_bootimg_cmdline(options: str) -> str:
    """Mirror system_files/usr/lib/neoos/bootimg-args neoos_bootimg_cmdline()."""
    ostree_arg = ""
    rest: list[str] = []
    rflags: list[str] = []
    for token in options.split():
        if token == "console=ttyS0":
            continue
        if token.startswith("ostree="):
            ostree_arg = token
        elif token.startswith("rootflags="):
            rflags.append(token.removeprefix("rootflags="))
        else:
            rest.append(token)
    if not ostree_arg:
        raise Error("BLS options need ostree=")
    if rflags:
        joined = ",".join(rflags).replace(",space_cache=v2", "").replace("space_cache=v2,", "")
        rest.append(f"rootflags={joined}")
    return ostree_arg + ((" " + " ".join(rest)) if rest else "")


def ensure_neoos_kargs(options: str) -> str:
    """Add NeoOS OpenABL necessities if missing (composefs off, quiet splash, console)."""
    tokens = options.split()
    # Prefer minimal rootflags on the boot.img cmdline.
    normalized: list[str] = []
    for t in tokens:
        if t.startswith("rootflags="):
            normalized.append("rootflags=subvol=root")
        else:
            normalized.append(t)
    joined = f" {' '.join(normalized)} "
    if " ostree.prepare-root.composefs=0 " not in joined:
        normalized.append("ostree.prepare-root.composefs=0")
    if " console=tty0 " not in joined:
        normalized.append("console=tty0")
    if " quiet " not in joined:
        normalized.extend(["quiet", "loglevel=3"])
    if " vt.global_cursor_default=" not in joined:
        normalized.append("vt.global_cursor_default=0")
    # SD/UFS: Armada initrd hangs on splash without rootwait (OpenABL bring-up).
    for extra in (
        "rootwait",
        "rootdelay=15",
        "rd.timeout=180",
        "clk_ignore_unused",
        "pd_ignore_unused",
        "allow_mismatched_32bit_el0",
        "fw_devlink=permissive",
        "pcie_ports=compat",
        "firmware_class.path=/var/lib/neoos/firmware",
    ):
        key = extra.split("=", 1)[0]
        if f" {key}=" in joined or f" {extra} " in joined or joined.endswith(f" {extra}"):
            continue
        if f" {key} " in joined:
            continue
        normalized.append(extra)
        joined = f" {' '.join(normalized)} "
    return " ".join(normalized)


def _copy_tree(src: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        shutil.rmtree(dest)
    if shutil.which("rsync"):
        run("rsync", "-a", f"{src}/", f"{dest}/")
    else:
        shutil.copytree(src, dest, symlinks=True)


def stage_bsp_overlay(target: Path) -> None:
    """Copy live Armada BSP modules/firmware into the new deploy (image make-bootimg parity)."""
    deploys = sorted((target / "ostree/deploy/default/deploy").glob("*.0"))
    if not deploys:
        raise Error("No ostree deploy directory to stage BSP into")
    usr = deploys[-1] / "usr"
    src_mod = Path("/usr/lib/modules/7.2.6")
    if src_mod.is_dir():
        dest = usr / "lib/modules/7.2.6"
        print("Staging BSP modules 7.2.6 into the internal deploy...", flush=True)
        _copy_tree(src_mod, dest)
        for name in ("vmlinuz", "initramfs.img"):
            (dest / name).unlink(missing_ok=True)
        shutil.rmtree(dest / "dtb", ignore_errors=True)
        load = usr / "lib/modules-load.d"
        load.mkdir(parents=True, exist_ok=True)
        (load / "neoos-adsp.conf").write_text("qcom_q6v5_pas\n")
    for rel in ("firmware/qcom", "firmware/ath12k", "firmware/qca"):
        src = Path("/usr/lib") / rel
        if src.is_dir():
            dest = usr / "lib" / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            if shutil.which("rsync"):
                run("rsync", "-a", f"{src}/", f"{dest}/")
            else:
                shutil.copytree(src, dest, dirs_exist_ok=True, symlinks=True)


def stage_session_from_live(target: Path) -> None:
    """Copy session units from the running SD /usr into the deploy.

    Lab images often carry neoos-session-boot / NeoStation via bootc-usr-ovl that
    is not in the ostree commit. Without this, internal boots to a dead getty.
    """
    deploys = sorted((target / "ostree/deploy/default/deploy").glob("*.0"))
    if not deploys:
        return
    usr = deploys[-1] / "usr"
    pairs = [
        (
            "/usr/lib/systemd/user/neoos-session-boot.service",
            "lib/systemd/user/neoos-session-boot.service",
        ),
        ("/usr/lib/systemd/user/neoos-gamemode.service", "lib/systemd/user/neoos-gamemode.service"),
        ("/usr/lib/systemd/user/neoos-desktop.service", "lib/systemd/user/neoos-desktop.service"),
        (
            "/usr/lib/systemd/user/neoos-gamepad-desktop.service",
            "lib/systemd/user/neoos-gamepad-desktop.service",
        ),
        (
            "/usr/lib/systemd/user/neoos-gamepad-mouse.service",
            "lib/systemd/user/neoos-gamepad-mouse.service",
        ),
        (
            "/usr/lib/systemd/system/neoos-kill-splash.service",
            "lib/systemd/system/neoos-kill-splash.service",
        ),
        ("/usr/bin/neoos-session-select", "bin/neoos-session-select"),
        ("/usr/libexec/neoos/neoos-gamepad-desktop", "libexec/neoos/neoos-gamepad-desktop"),
        ("/usr/libexec/neoos/neoos-gamepad-mouse", "libexec/neoos/neoos-gamepad-mouse"),
    ]
    copied = 0
    for src_s, rel in pairs:
        src = Path(src_s)
        if not src.is_file():
            continue
        dest = usr / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
        if src.stat().st_mode & 0o111:
            dest.chmod(dest.stat().st_mode | 0o111)
        copied += 1
    # Ensure gamemode uses seatd even if we copied an older unit.
    gm = usr / "lib/systemd/user/neoos-gamemode.service"
    if gm.is_file() and "LIBSEAT_BACKEND=seatd" not in gm.read_text():
        text = gm.read_text()
        if "[Service]\n" in text:
            gm.write_text(
                text.replace(
                    "[Service]\n",
                    "[Service]\nEnvironment=LIBSEAT_BACKEND=seatd\n",
                    1,
                )
            )
    if copied:
        print(f"Staged {copied} live session files into the internal deploy...", flush=True)


def finalize_appliance(target: Path) -> None:
    """Make internal boot reach Game Mode without a lab SD overlay."""
    deploys = sorted((target / "ostree/deploy/default/deploy").glob("*.0"))
    if not deploys:
        raise Error("No deploy to finalize")
    root = deploys[-1]
    print("Finalizing appliance session (seatd, linger, splash kill)...", flush=True)

    # composefs must stay off so staged BSP modules/firmware are visible.
    conf = root / "etc/ostree/prepare-root.conf"
    conf.parent.mkdir(parents=True, exist_ok=True)
    conf.write_text("[composefs]\nenabled = no\n[sysroot]\nreadonly = true\n")

    # Hostname (ostree seed may leave this empty / Armada-branded).
    (root / "etc/hostname").write_text("neoos\n")

    # Device profile (Nintendo face map for Odin/Thor). Prefer live, else share.
    etc_neoos = root / "etc/neoos"
    etc_neoos.mkdir(parents=True, exist_ok=True)
    dest_dev = etc_neoos / "device.json"
    for src in (
        Path("/etc/neoos/device.json"),
        Path("/usr/share/neoos/devices/ayn/odin2/device.json"),
    ):
        if src.is_file():
            shutil.copy2(src, dest_dev)
            print(f"Staged device.json from {src}", flush=True)
            break

    # Enable system units in the deployment's /etc.
    wants = root / "etc/systemd/system/multi-user.target.wants"
    wants.mkdir(parents=True, exist_ok=True)
    for unit in ("seatd.service", "neoos-kill-splash.service"):
        src = Path("/usr/lib/systemd/system") / unit
        # Prefer unit we just staged into the deploy.
        staged = root / "usr/lib/systemd/system" / unit
        if not staged.is_file() and unit == "neoos-kill-splash.service":
            staged.parent.mkdir(parents=True, exist_ok=True)
            staged.write_text(
                "[Unit]\nDescription=NeoOS free DRM from Armada/NeoOS splash\n"
                "DefaultDependencies=no\nAfter=systemd-user-sessions.service\n"
                "Before=graphical.target\n\n[Service]\nType=oneshot\n"
                "ExecStart=/bin/bash -c 'pkill -9 -x armada-splash 2>/dev/null; "
                'pkill -9 -f "@armada-splash" 2>/dev/null; '
                'pkill -9 -x "@neoos-splash-spin" 2>/dev/null; '
                'pkill -9 -x "@neoos-splash-escape" 2>/dev/null; true\'\n'
                "RemainAfterExit=yes\n\n[Install]\nWantedBy=multi-user.target\n"
            )
        if src.is_file() or staged.is_file() or unit == "seatd.service":
            (wants / unit).unlink(missing_ok=True)
            (wants / unit).symlink_to(f"/usr/lib/systemd/system/{unit}")

    # Keep getty masked on the appliance image (seatd owns DRM).
    getty_mask = root / "etc/systemd/system/getty@tty1.service"
    getty_mask.parent.mkdir(parents=True, exist_ok=True)
    if not getty_mask.exists():
        getty_mask.symlink_to("/dev/null")

    # Appliance login user is often created on the live SD (OOBE) and is NOT in
    # the ostree /etc seed — without it linger/Game Mode never starts (black screen).
    ensure_appliance_user(root)

    # Linger + session-boot for the appliance shell user only.
    # neoos-lab is SSH/lab — enabling Game Mode there races seatd/DRM with neoos
    # and used to hide NeoOS System/Restart (no neoos-host sudoers).
    linger = target / "var/lib/systemd/linger"
    linger.mkdir(parents=True, exist_ok=True)
    homes = target / "var/home"
    user = "neoos"
    home = homes / user
    if not home.is_dir():
        # Ensure neoos home exists for firstboot / linger.
        home.mkdir(parents=True, exist_ok=True)
    (linger / user).touch()
    # Drop lab linger so a leftover neoos-lab Game Mode cannot steal the seat.
    (linger / "neoos-lab").unlink(missing_ok=True)
    wants_user = home / ".config/systemd/user/default.target.wants"
    wants_user.mkdir(parents=True, exist_ok=True)
    boot_unit = "neoos-session-boot.service"
    if not (root / "usr/lib/systemd/user" / boot_unit).is_file():
        boot_unit = "neoos-gamemode.service"
    link = wants_user / boot_unit
    link.unlink(missing_ok=True)
    link.symlink_to(f"/usr/lib/systemd/user/{boot_unit}")
    lab_wants = homes / "neoos-lab/.config/systemd/user/default.target.wants"
    if lab_wants.is_dir():
        (lab_wants / "neoos-session-boot.service").unlink(missing_ok=True)
        (lab_wants / "neoos-gamemode.service").unlink(missing_ok=True)
    # Ownership: whole home must be neoos — root-owned ~/.config/neoos from
    # carry/install makes session-boot fail (splash already dead → long black).
    try:
        uid, gid = _user_ids(root, user)
        if uid is None:
            st = home.stat()
            uid, gid = st.st_uid, st.st_gid
        for dirpath, dirnames, filenames in os.walk(home):
            shutil.chown(dirpath, user=uid, group=gid)
            for name in dirnames + filenames:
                shutil.chown(Path(dirpath) / name, user=uid, group=gid)
    except (LookupError, KeyError, OSError, PermissionError):
        pass


def _user_ids(deploy_root: Path, user: str) -> tuple[int | None, int | None]:
    for line in (deploy_root / "etc/passwd").read_text().splitlines():
        if line.startswith(f"{user}:"):
            parts = line.split(":")
            return int(parts[2]), int(parts[3])
    return None, None


def ensure_appliance_user(deploy_root: Path) -> None:
    """Ensure ``neoos`` exists in deploy /etc with DRM/seat groups (from live if present)."""
    passwd_p = deploy_root / "etc/passwd"
    shadow_p = deploy_root / "etc/shadow"
    group_p = deploy_root / "etc/group"
    passwd = passwd_p.read_text().splitlines() if passwd_p.is_file() else []
    shadow = shadow_p.read_text().splitlines() if shadow_p.is_file() else []
    group = group_p.read_text().splitlines() if group_p.is_file() else []

    live_pw = next(
        (
            entry
            for entry in Path("/etc/passwd").read_text().splitlines()
            if entry.startswith("neoos:")
        ),
        "neoos:x:1001:1001::/var/home/neoos:/bin/bash",
    )
    live_sh = next(
        (
            entry
            for entry in Path("/etc/shadow").read_text().splitlines()
            if entry.startswith("neoos:")
        ),
        "neoos:!:20787:0:99999:7:::",
    )

    if not any(entry.startswith("neoos:") for entry in passwd):
        passwd.append(live_pw)
    else:
        passwd = [live_pw if entry.startswith("neoos:") else entry for entry in passwd]
    if not any(entry.startswith("neoos:") for entry in shadow):
        shadow.append(live_sh)
    else:
        shadow = [live_sh if entry.startswith("neoos:") else entry for entry in shadow]
    if not any(entry.startswith("neoos:") for entry in group):
        group.append("neoos:x:1001:")

    def _with_member(line: str, user: str) -> str:
        parts = line.split(":")
        while len(parts) < 4:
            parts.append("")
        members = [m for m in parts[3].split(",") if m]
        if user not in members:
            members.append(user)
        parts[3] = ",".join(members)
        return ":".join(parts)

    # Ensure DRM/seat/wheel membership for neoos (and wheel for neoos-lab).
    have = {entry.split(":", 1)[0]: i for i, entry in enumerate(group)}
    defaults = {
        "wheel": "wheel:x:10:",
        "video": "video:x:39:",
        "render": "render:x:105:",
        "input": "input:x:104:",
        "seat": "seat:x:976:",
    }
    for name, stub in defaults.items():
        if name in have:
            line = group[have[name]]
        else:
            # Prefer live gid/members when available.
            live = next(
                (
                    entry
                    for entry in Path("/etc/group").read_text().splitlines()
                    if entry.startswith(f"{name}:")
                ),
                stub,
            )
            group.append(live)
            have[name] = len(group) - 1
            line = group[have[name]]
        line = _with_member(line, "neoos")
        if name == "wheel":
            line = _with_member(line, "neoos-lab")
        group[have[name]] = line

    passwd_p.write_text("\n".join(passwd) + "\n")
    shadow_p.write_text("\n".join(shadow) + "\n")
    group_p.write_text("\n".join(group) + "\n")
    print("Ensured appliance user neoos + DRM/seat groups in deploy /etc", flush=True)


def rewrite_openabl_kernel(source_kernel: Path, dest_kernel: Path, options: str) -> None:
    """Repack the running SD /KERNEL with a new cmdline (keeps Armada Image+DTBs+initrd)."""
    if not source_kernel.is_file():
        raise Error(f"Source OpenABL KERNEL missing: {source_kernel}")
    cmdline = neoos_bootimg_cmdline(ensure_neoos_kargs(options))
    if len(cmdline) > CMDLINE_MAX:
        raise Error(f"OpenABL cmdline {len(cmdline)}B > {CMDLINE_MAX}B")
    with tempfile.TemporaryDirectory(prefix="neoos-repack.") as scratch:
        scratch_path = Path(scratch)
        run("unpack_bootimg", "--boot_img", source_kernel, "--out", scratch_path)
        kernel = scratch_path / "kernel"
        ramdisk = scratch_path / "ramdisk"
        if not kernel.is_file() or not ramdisk.is_file():
            raise Error("unpack_bootimg did not produce kernel/ramdisk")
        out = scratch_path / "KERNEL.new"
        run(
            "mkbootimg",
            "--kernel",
            kernel,
            "--ramdisk",
            ramdisk,
            *BOOTIMG_MK_ARGS,
            "--os_patch_level",
            time.strftime("%Y-%m"),
            "--cmdline",
            cmdline,
            "-o",
            out,
        )
        dest_kernel.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(out, dest_kernel)


class Installation:
    def __init__(self, plan):
        self.plan = plan
        self.changed = False
        self.mounts = []
        self.work = None

    def mount(self, source, target, options=None):
        target.mkdir(parents=True, exist_ok=True)
        self.mounts.append(target)
        try:
            run("mount", *(["-o", options] if options else []), source, target)
        except BaseException:
            if not target.is_mount():
                self.mounts.remove(target)
            raise

    def close(self):
        failed = False
        for target in reversed(self.mounts):
            try:
                run("umount", target)
            except (Error, OSError) as error:
                failed = True
                print(f"ERROR: cleanup: {error}", file=sys.stderr)
        if self.work and not failed:
            shutil.rmtree(self.work)
        if failed:
            raise Error("Could not unmount the installation filesystems; do not remove storage")

    def partition(self):
        plan = self.plan
        refuse_boot_disk(plan.table.device)
        if read_table(plan.table.device) != plan.table:
            raise Error("The partition table changed after inspection; start the installer again")
        require_idle(plan)
        self.changed = True
        plan.write()
        run("partprobe", plan.table.device)
        run("udevadm", "settle")
        plan.verify(read_table(plan.table.device))
        plan.verify_kernel()
        if plan.operation != "replace":
            run(
                "dd",
                "if=/dev/zero",
                f"of={part_node(plan.table.device, plan.userdata.number)}",
                "bs=1M",
                "count=8",
                "conv=fsync",
                "status=none",
            )

    def deploy(self, source, kargs):
        plan = self.plan
        esp, boot, root = [part_node(plan.table.device, p.number) for p in plan.create]
        self.work = Path(tempfile.mkdtemp(prefix="neoos-install.", dir="/run"))
        target, top = self.work / "target", self.work / "top"
        print("Preparing the internal filesystems...", flush=True)
        run("mkfs.btrfs", "-f", "-L", "root", root)
        self.mount(root, top)
        for name in ("root", "var", "home"):
            run("btrfs", "subvolume", "create", top / name)
        run("umount", top)
        self.mounts.remove(top)
        self.mount(root, target, BTRFS_OPTS + ",subvol=root")
        self.mount(root, target / "var", BTRFS_OPTS + ",subvol=var")
        self.mount(root, target / "var/home", BTRFS_OPTS + ",subvol=home")
        run("ostree", "admin", "init-fs", "--modern", target)
        run(
            "mkfs.vfat",
            "-F",
            "16",
            "-S",
            plan.table.sector_size,
            "-s",
            16384 // plan.table.sector_size,
            "-n",
            "NEOOS",
            esp,
        )
        run("mkfs.ext4", "-F", "-L", "boot", boot)
        self.mount(boot, target / "boot")
        self.mount(esp, target / "boot/efi")
        uuids = {
            name: output("blkid", "-s", "UUID", "-o", "value", node)
            for name, node in (("root", root), ("boot", boot), ("esp", esp))
        }
        if not all(re.fullmatch(r"[A-Za-z0-9-]+", value) for value in uuids.values()):
            raise Error("Could not determine filesystem UUIDs")
        repo = target / "ostree/repo"
        run("ostree", "config", f"--repo={repo}", "set", "sysroot.bootloader", "none")
        run("ostree", "config", f"--repo={repo}", "set", "sysroot.bootprefix", "true")
        run("ostree", "config", f"--repo={repo}", "set", "sysroot.readonly", "true")
        run("ostree", "admin", "os-init", f"--sysroot={target}", "default")
        print("Copying and verifying the selected image...", flush=True)
        source.copy(target)
        origin = self.work / "origin"
        origin.write_text(source.origin.to_data()[0])
        run(
            "ostree",
            "admin",
            "deploy",
            "--no-merge",
            f"--origin-file={origin}",
            f"--sysroot={target}",
            "--os=default",
            source.checksum,
        )
        seed = target / ".neoos-var-seed"
        run("ostree", "checkout", f"--repo={repo}", "--subpath=/var", source.checksum, seed)
        run("cp", "-a", f"{seed}/.", f"{target}/var/")
        shutil.rmtree(seed)
        configure_deployment(target, source, uuids, kargs)
        stage_bsp_overlay(target)
        stage_session_from_live(target)
        finalize_appliance(target)
        carry = getattr(self, "carry_mode", "none")
        if carry and carry not in {"none", "skip", "no"}:
            from neoos_installer_carry import carry_over

            print(f"Carrying over user data ({carry})...", flush=True)
            result = carry_over(target, carry)
            print(f"Carry-over complete: {result.get('files', 0)} files", flush=True)
        if getattr(self, "format_sd_pending", False):
            from neoos_installer_sd_format import write_pending

            path = write_pending(target)
            print(f"Queued SD→game-storage format after internal boot ({path})", flush=True)
        print("Writing the internal boot files...", flush=True)
        esp_mnt = target / "boot/efi"
        boot_mnt = target / "boot"
        entries = list((boot_mnt / "loader/entries").glob("*.conf"))
        if len(entries) != 1:
            raise Error("Expected one boot entry after deploy")
        options_line = ""
        for line in entries[0].read_text().splitlines():
            if line.startswith("options "):
                options_line = line.split(None, 1)[1]
                break
        if not options_line:
            raise Error("Boot entry has no options line")
        rewrite_openabl_kernel(SOURCE_KERNEL, esp_mnt / "KERNEL", options_line)
        if Path(EFIUPDATE).is_file():
            run(
                EFIUPDATE,
                env=dict(
                    os.environ,
                    ESP=str(esp_mnt),
                    BOOTROOT=str(boot_mnt),
                    SYSROOT=str(target),
                ),
            )
        else:
            loader = esp_mnt / "loader"
            loader.mkdir(parents=True, exist_ok=True)
            (loader / "loader.conf").write_text("default *\ntimeout 0\n")
        kernel = esp_mnt / "KERNEL"
        if not kernel.is_file() or not kernel.stat().st_size:
            raise Error("The internal boot file KERNEL was not created")

    def recovery(self):
        android = (
            " Android userdata and earlier partitions are unchanged."
            if self.plan.operation == "replace"
            else ""
        )
        return (
            "Internal storage was modified."
            + android
            + " Do not boot internal storage. "
            + RECOVERY
        )


@contextmanager
def operation(plan):
    job = Installation(plan)
    failure = None
    try:
        yield job
    except BaseException as error:
        failure = error
        raise
    finally:
        try:
            job.close()
        except (Error, OSError) as error:
            if failure is None:
                failure = error
                raise
        finally:
            if failure is not None and job.changed:
                print("ERROR: " + job.recovery(), file=sys.stderr)


@contextmanager
def inhibit_sleep():
    # Starting systemd-inhibit does not mean logind has granted the lock.
    child = subprocess.Popen(
        [
            "systemd-inhibit",
            "--what=sleep:idle:shutdown",
            "--who=NeoOS Installer",
            "--why=installer operation in progress",
            "--mode=block",
            sys.executable,
            "-c",
            "import time; print('ready', flush=True); time.sleep(2147483647)",
        ],
        stdout=subprocess.PIPE,
        start_new_session=True,
    )
    try:
        if (
            not select.select([child.stdout], [], [], 10)[0]
            or child.stdout.readline() != b"ready\n"
        ):
            raise Error("Could not inhibit sleep and shutdown; installation was not started")
        yield
    finally:
        if child.poll() is None:
            os.killpg(child.pid, signal.SIGTERM)
        child.wait()
        child.stdout.close()


def require_commands():
    needed = [
        "sfdisk",
        "lsblk",
        "findmnt",
        "partprobe",
        "udevadm",
        "dd",
        "systemd-inhibit",
        "mount",
    ]
    needed += [
        "btrfs",
        "mkfs.btrfs",
        "mkfs.ext4",
        "mkfs.vfat",
        "umount",
        "ostree",
        "blkid",
        "cp",
        "rsync",
        "unpack_bootimg",
        "mkbootimg",
    ]

    missing = [name for name in needed if not shutil.which(name) and not Path(name).is_file()]
    if missing:
        raise Error("Missing required tools: " + ", ".join(missing))


def execute(args):
    if os.geteuid() != 0:
        raise Error("This command must run as root")
    if args.command == "preflight":
        started = time.monotonic()
        with inhibit_sleep(), locked_source() as source:
            print("Checking the complete source repository...", flush=True)
            try:
                run("ostree", "fsck", f"--repo={repo_path(source.repo)}")
                print(f"Validated source commit: {source.checksum}", flush=True)
            except Error as error:
                print(
                    f"WARNING: source ostree fsck failed ({error}); "
                    "install will mirror the repo (hardlink-mutated objects are common on lab SD).",
                    flush=True,
                )
                print(f"Using source commit: {source.checksum}", flush=True)
        print(
            f"Source preflight completed in {time.monotonic() - started:.1f} seconds; internal storage was not touched.",
            flush=True,
        )
        return
    device = discover_device(args.device)
    table = read_table(device)
    if args.command == "detect":
        info = table.info()
        info.update(device=device, table_fingerprint=table_fingerprint(table))
        print(json.dumps(info) if args.json else "\n".join(f"{k}={v}" for k, v in info.items()))
        return
    if args.expect_table is not None and args.expect_table != table_fingerprint(table):
        raise Error(
            "The target device or partition table changed after confirmation; start the installer again"
        )
    require_commands()
    refuse_boot_disk(device)
    with open("/run/neoos-installer.lock", "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise Error("Another installation is already running") from error
        size = getattr(args, "userdata_gib", None)
        if args.command == "install" and table.info()["mode"] == "fresh" and size is None:
            if args.assume_yes:
                raise Error("Specify --userdata-gib for an unattended fresh install")
            info = table.info()
            try:
                size = int(
                    input(
                        f"New Android size in GiB ({info['android_min_gib']}..{info['android_max_gib']}): "
                    )
                )
            except ValueError as error:
                raise Error("Android size must be an integer") from error
        plan = Plan.make(table, size)
        print(plan.describe(), flush=True)
        if not args.assume_yes and input("Proceed? [y/N]: ").strip().lower() not in ("y", "yes"):
            raise Cancelled()
        require_idle(plan)
        with inhibit_sleep():
            kargs = base_kargs()
            with locked_source() as source, operation(plan) as job:
                job.carry_mode = getattr(args, "carry", "none") or "none"
                job.format_sd_pending = bool(getattr(args, "format_sd", False))
                job.partition()
                job.deploy(source, kargs)
                os.sync()
        if bool(getattr(args, "format_sd", False)):
            print(
                "Install complete. Power off, boot from internal (SD can stay inserted). "
                "NeoOS will offer to wipe the SD for game storage.",
                flush=True,
            )
        else:
            print("Install complete. Power off, remove the SD card, then power on.", flush=True)


def choose_android_size(minimum, maximum, total):
    import gi

    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    from gi.repository import Adw, Gio, Gtk

    selected = []
    app = Adw.Application(
        application_id="org.neoos.Installer.Size", flags=Gio.ApplicationFlags.NON_UNIQUE
    )

    def activate(application):
        window = Adw.MessageDialog(
            application=application, title="NeoOS Installer", heading="NeoOS Installer"
        )
        window.set_default_size(480, -1)
        window.set_icon_name(ICON)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        box.append(Gtk.Label(label="Choose how to split internal storage", wrap=True))
        sizes = Gtk.Label()
        box.append(sizes)
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        minus, plus = Gtk.Button(), Gtk.Button()
        slider = Gtk.Scale.new_with_range(
            Gtk.Orientation.HORIZONTAL, minimum, max(maximum, minimum + 1), 1
        )
        slider.set_draw_value(False)
        slider.set_digits(0)
        slider.set_round_digits(0)
        slider.set_hexpand(True)
        slider.set_value(min(maximum, 32))
        slider.set_sensitive(maximum > minimum)
        for button, icon, tooltip in (
            (minus, "list-remove-symbolic", "Decrease Android storage by 1 GiB"),
            (plus, "list-add-symbolic", "Increase Android storage by 1 GiB"),
        ):
            button.set_child(Gtk.Image(icon_name=icon, pixel_size=16))
            button.set_size_request(56, 56)
            button.set_tooltip_text(tooltip)
            button.update_property([Gtk.AccessibleProperty.LABEL], [tooltip])
        for widget in (minus, slider, plus):
            row.append(widget)
        box.append(row)

        def changed(*_):
            value = max(minimum, min(maximum, round(slider.get_value())))
            sizes.set_text(f"Android: {value} GiB     NeoOS: {total - value} GiB")
            minus.set_sensitive(value > minimum)
            plus.set_sensitive(value < maximum)

        slider.connect("value-changed", changed)
        minus.connect(
            "clicked", lambda _: slider.set_value(max(minimum, round(slider.get_value()) - 1))
        )
        plus.connect(
            "clicked", lambda _: slider.set_value(min(maximum, round(slider.get_value()) + 1))
        )
        changed()
        window.set_extra_child(box)
        window.add_response("cancel", "Cancel")
        window.add_response("continue", "Continue")
        window.set_default_response("continue")
        window.set_close_response("cancel")

        def respond(dialog, response):
            if response == "continue":
                selected.append(max(minimum, min(maximum, round(slider.get_value()))))
            dialog.destroy()

        window.connect("response", respond)
        window.present()

    app.connect("activate", activate)
    app.run([])
    if not selected:
        raise Cancelled()
    return selected[0]


class Gui:
    def __init__(self, device):
        self.command = ["sudo", SELF, *(["--device", device] if device else [])]

    def dialog(self, kind, text, *options):
        return run(
            "zenity",
            "--" + kind,
            "--title=NeoOS Installer",
            "--width=480",
            "--text=" + html.escape(text),
            *options,
            capture=True,
            check=False,
        )

    def confirm(self, text, label):
        if self.dialog("question", text, "--ok-label=" + label, "--cancel-label=Cancel").returncode:
            raise Cancelled()

    def progress(self, command):
        fd, name = tempfile.mkstemp(
            prefix="neoos-installer.",
            suffix=".log",
            dir="/run" if os.geteuid() == 0 else f"/run/user/{os.getuid()}",
        )
        with os.fdopen(fd, "w") as stream:
            progress = subprocess.Popen(
                [
                    "zenity",
                    "--progress",
                    "--pulsate",
                    "--auto-close",
                    "--no-cancel",
                    "--title=NeoOS Installer",
                    "--text=Working, do not power off…",
                ],
                stdin=subprocess.PIPE,
                text=True,
            )
            try:
                progress.stdin.write("0\n")
                progress.stdin.flush()
                result = run(
                    *self.command,
                    *command,
                    "--assume-yes",
                    stdout=stream,
                    stderr=subprocess.STDOUT,
                    check=False,
                )
            finally:
                with suppress(BrokenPipeError):
                    progress.stdin.close()
                progress.wait()
        if result.returncode:
            with open(name, "rb") as log:
                log.seek(max(0, os.fstat(log.fileno()).st_size - 4096))
                recent = "\n".join(log.read().decode(errors="replace").splitlines()[-12:])
            raise Error(
                f"Operation failed.\n\n{recent}\n\nFull log (available until reboot): {name}\n\n"
                "If internal storage was modified: " + RECOVERY
            )

    def start(self):
        info = json.loads(output(*self.command, "detect", "--json"))
        self.command = ["sudo", SELF, "--device", info["device"]]
        mode = info["mode"]
        if mode == "toosmall":
            raise Error(
                f"Internal storage is too small. NeoOS needs about {info['needed_gib']} GiB alongside Android."
            )
        if mode == "fresh":
            self.confirm(
                "Install NeoOS alongside Android?\n\nInstalling NeoOS will factory-reset Android and erase all Android user data.",
                "Continue",
            )
            minimum, maximum = info["android_min_gib"], info["android_max_gib"]
            gib = choose_android_size(minimum, maximum, info["android_current_gib"])
            self.confirm(
                f"Resize Android to {gib} GiB and install NeoOS? All Android user data will be erased.",
                "Install",
            )
            command = ["install", "--userdata-gib", str(gib)]
        elif mode == "occupied":
            self.confirm(
                "Replace the existing installation?\n\n"
                "Internal storage already has space in use alongside Android. Installing NeoOS will replace everything in that space.\n\n"
                "All data in that space will be erased. Android and its user data will be kept.\n\n"
                f"Partitions to erase: {info['partition_names']}",
                "Replace with NeoOS",
            )
            command = ["install"]
        else:
            raise Error("Unknown internal storage layout")
        self.progress([*command, "--expect-table", info["table_fingerprint"]])
        if (
            self.dialog(
                "question",
                "Operation complete. Power off and remove the SD card before booting internal storage.",
                "--ok-label=Power off",
                "--cancel-label=Close",
            ).returncode
            == 0
        ):
            run("sudo", "systemctl", "poweroff")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, epilog="To uninstall, select UNINSTALL CFW in ABL."
    )
    parser.add_argument("--device", default=os.environ.get("NEOOS_INTERNAL_DEVICE"))
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("gui", help="desktop installer")
    commands.add_parser("detect", help="inspect internal storage without changing it").add_argument(
        "--json", action="store_true"
    )
    commands.add_parser(
        "preflight", help="validate the running source without touching internal storage"
    )
    install = commands.add_parser("install", help="install the running image")
    install.add_argument("--userdata-gib", type=int)
    install.add_argument("--expect-table", help="require the target fingerprint returned by detect")
    install.add_argument(
        "--carry",
        choices=("none", "minimal", "full"),
        default="none",
        help="copy live SD user state onto internal (none|minimal|full)",
    )
    install.add_argument(
        "--format-sd",
        action="store_true",
        help="after install: queue wiping the installer SD for game storage (runs on internal boot)",
    )
    install.add_argument("-y", "--assume-yes", action="store_true")
    args = parser.parse_args(argv)

    def interrupt(signum, _frame):
        raise Interrupted(signum)

    for signum in (signal.SIGHUP, signal.SIGINT, signal.SIGTERM):
        signal.signal(signum, interrupt)
    try:
        if args.command == "gui":
            Gui(args.device).start()
        else:
            execute(args)
        return 0
    except Cancelled:
        print("Aborted.")
        return 0
    except Exception as error:
        print(f"ERROR: {error}", file=sys.stderr)
        if args.command == "gui":
            Gui(args.device).dialog("error", str(error))
        return 128 + error.signum if isinstance(error, Interrupted) else 1


if __name__ == "__main__":
    sys.exit(main())
