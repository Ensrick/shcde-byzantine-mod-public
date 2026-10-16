"""Fail-closed storage guards for regenerable preview output; never source or installs.

Backups are pruned only after the caller reports a successful replacement and its
current manifests/referenced files pass readback. The newest two old generations
are retained subject to a combined 2 GiB budget; an oversized old generation is
discarded rather than silently making the budget unbounded.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[3]
OUT = REPO / "runtime" / "preview" / "out"
GIB = 1024 ** 3
MAX_COPIES = 2
MAX_BYTES = 2 * GIB
ALLOWED = {".png", ".json", ".tsv", ".npz", ".npy", ".log", ".err", ".txt", ".sha256"}


class UnsafeOutput(ValueError):
    pass


def _plain(path: Path):
    """Check lexical ancestors before resolving: resolving first hides junctions."""
    for ancestor in reversed((path, *path.parents)):
        try:
            info = ancestor.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise UnsafeOutput(f"Link/reparse point refused: {ancestor}")
        if stat.S_ISREG(info.st_mode) and info.st_nlink != 1:
            raise UnsafeOutput(f"Hardlinked file refused: {ancestor}")


def confined(path, out_root=OUT):
    path, out_root = Path(os.path.abspath(path)), Path(os.path.abspath(out_root))
    _plain(out_root)
    _plain(path)
    resolved, root = path.resolve(), out_root.resolve()
    if not resolved.is_relative_to(root) or resolved == root:
        raise UnsafeOutput(f"Output must stay strictly below {root}: {path}")
    return resolved


def inventory(path, out_root=OUT):
    path = confined(path, out_root)
    files, directories = [], [path]
    if not path.is_dir():
        raise UnsafeOutput(f"Missing output directory: {path}")
    pending = [path]
    while pending:
        folder = pending.pop()
        for child in folder.iterdir():
            _plain(child)
            info = child.lstat()
            if stat.S_ISDIR(info.st_mode):
                pending.append(child)
                directories.append(child)
            elif stat.S_ISREG(info.st_mode) and child.suffix.lower() in ALLOWED:
                files.append((child, info))
            else:
                raise UnsafeOutput(f"Unexpected/non-derived asset refused: {child}")
    return files, directories


def _git_protected(repo, parent):
    relative = parent.relative_to(repo).as_posix()
    result = subprocess.run(["git", "-C", str(repo), "ls-files", "-z", "--cached",
                             "--others", "--exclude-standard", "--", relative],
                            capture_output=True, check=True)
    return {os.path.normcase(str(repo / os.fsdecode(item)))
            for item in result.stdout.split(b"\0") if item}


def _read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _reference(folder, name):
    if not isinstance(name, str) or not name or Path(name).is_absolute():
        raise UnsafeOutput(f"Invalid manifest reference in {folder}: {name!r}")
    result = folder / name
    if not result.resolve().is_relative_to(folder.resolve()) or not result.is_file():
        raise UnsafeOutput(f"Missing/escaping manifest reference: {result}")
    return result


def verify_current(current, kind, out_root=OUT):
    files, _ = inventory(current, out_root)
    if kind == "atlas":
        manifest = _read_json(current / "manifest.json")
        if manifest.get("roundTrip") != "every crop read back identical" or not manifest.get("pages"):
            raise UnsafeOutput("Current atlas has no successful round-trip receipt")
        pairs = [(_reference(current, "frames.tsv"), manifest["framesSha256"])]
        for page in manifest["pages"]:
            pairs.extend([(_reference(current, page["name"]), page["sha256"]),
                          (_reference(current, page["mask"]), page["maskSha256"])])
        for path, expected in pairs:
            with path.open('rb') as handle:
                actual = hashlib.file_digest(handle, "sha256").hexdigest()
            if actual.lower() != expected.lower():
                raise UnsafeOutput(f"Current atlas hash differs: {path}")
    else:
        manifests = [p for p, _ in files if p.name == "frames.json"]
        if not manifests:
            raise UnsafeOutput("Current generation has no frame manifests")
        for path in manifests:
            data = _read_json(path)
            if not data.get("frames"):
                raise UnsafeOutput(f"Empty frame manifest: {path}")
            if kind == "frames":
                if not data.get("finish") or _read_json(path.parent / "clipping.json"):
                    raise UnsafeOutput(f"Current finished frames failed verification: {path}")
            for frame in data["frames"]:
                for key in (("image", "mask") if kind == "frames" else ("image", "raw_mask", "shadow")):
                    _reference(path.parent, frame[key])
    return files


def _family(current, kind, out_root):
    relative = current.relative_to(out_root.resolve())
    parts = relative.parts
    if kind in ("raw", "frames"):
        if len(parts) != 2 or parts[1] != kind or parts[0] in ("old", "units"):
            raise UnsafeOutput("Only out/<work>/raw or frames backup families are supported")
        return current.parent, current.name
    if kind == "atlas" and len(parts) == 3 and parts[0] == "units":
        return out_root / "old" / parts[1], parts[2]
    raise UnsafeOutput("Only out/units/<Unit>/<atlas> backup families are supported")


def retained_versions(versions):
    """Return version IDs to retain, with arithmetic budgets (no giant test files)."""
    kept, used = [], 0
    for version, size in sorted(versions, reverse=True):
        if len(kept) < MAX_COPIES and used + size <= MAX_BYTES:
            kept.append(version)
            used += size
    return kept, used


def next_backup_version(parent, basename):
    """Never reuse pruned version numbers while a newer generation survives."""
    parent = Path(parent)
    pattern = re.compile(re.escape(basename) + r'\.bak\.v([1-9][0-9]*)$')
    versions = [int(match[1]) for path in parent.iterdir()
                if (match := pattern.fullmatch(path.name))] if parent.exists() else []
    return max(versions, default=0) + 1


def prune_backups(current, kind, *, verified_success=False, repo=REPO, out_root=OUT):
    """No-op on failed generation; otherwise validate the entire family before deleting."""
    if not verified_success:
        return {"status": "generation_not_verified", "removed": [], "kept": []}
    repo, out_root = Path(repo).resolve(), Path(out_root)
    removed, removed_files = [], 0
    try:
        current = confined(current, out_root)
        parent, basename = _family(current, kind, out_root)
        verify_current(current, kind, out_root)
        if not parent.exists():
            return {"status": "ok", "removed": [], "kept": []}
        confined(parent, out_root)
        protected = _git_protected(repo, parent)
        pattern = re.compile(re.escape(basename) + r"\.bak\.v([1-9][0-9]*)$")
        backups = []
        for folder in parent.iterdir():
            match = pattern.fullmatch(folder.name)
            if not match:
                continue
            files, directories = inventory(folder, out_root)
            if any(os.path.normcase(str(path)) in protected for path, _ in files):
                raise UnsafeOutput(f"Tracked or dirty/unignored file in backup family: {folder}")
            backups.append((int(match[1]), folder, files, directories))
        # Version is generation order; mtimes survive copies and are not authoritative.
        backups.sort(key=lambda item: item[0], reverse=True)
        retained, used = retained_versions([(b[0], sum(s.st_size for _, s in b[2])) for b in backups])
        kept, remove = [], []
        for backup in backups:
            if backup[0] in retained:
                kept.append(backup[1])
            else:
                remove.append(backup)
        # Recheck the whole removal set before the first unlink. No recursive delete,
        # no traversal through links, and fail closed if another writer changed it.
        protected_now = _git_protected(repo, parent)
        for _, folder, files, _ in remove:
            fresh, _ = inventory(folder, out_root)
            expected = {str(p): (s.st_size, s.st_mtime_ns, s.st_ino) for p, s in files}
            if {str(p): (s.st_size, s.st_mtime_ns, s.st_ino) for p, s in fresh} != expected:
                raise UnsafeOutput(f"Backup changed during retention: {folder}")
            if any(os.path.normcase(str(path)) in protected_now for path, _ in fresh):
                raise UnsafeOutput(f"Backup became Git-protected: {folder}")
        for _, folder, files, directories in remove:
            for path, info in files:
                _plain(path)
                now = path.lstat()
                if (now.st_size, now.st_mtime_ns, now.st_ino) != (info.st_size, info.st_mtime_ns, info.st_ino):
                    raise UnsafeOutput(f"Backup changed before unlink: {path}")
                path.unlink()
                removed_files += 1
            for directory in sorted(directories, key=lambda p: len(p.parts), reverse=True):
                _plain(directory)
                directory.rmdir()
            removed.append(str(folder))
        return {"status": "ok", "removed": removed, "removed_files": removed_files,
                "kept": [str(p) for p in kept], "kept_bytes": used}
    except (UnsafeOutput, OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        return {"status": "partial_failure" if removed_files else "skipped_unsafe_family",
                "reason": str(exc), "removed": removed, "removed_files": removed_files, "kept": []}


def preflight(required_gib, *, path=None):
    """Check storage before generating output, without running retention.

    Confined preview assets use FreeSpace (20 GiB reserve plus estimated output).
    Art review callers omit path and use Check, which also enforces review caps.
    """
    if path is not None:
        confined(path)
    mode = 'FreeSpace' if path is not None else 'Check'
    if not math.isfinite(required_gib) or required_gib <= 0:
        raise UnsafeOutput("A finite positive output-size estimate is required")
    script = REPO.parent / ".storage-maintenance" / "Invoke-AIStorageMaintenance.ps1"
    if not script.is_file():
        raise UnsafeOutput(f"Global storage preflight missing: {script}")
    subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                    "-File", str(script), "-Mode", mode, "-RequiredGiB", format(required_gib, ".6f")],
                   check=True, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))


def render_estimate(frame_count, width, height):
    # Four RGBA copies (raw beauty/mask + finished beauty/mask), shadow geometry
    # allowance, plus 25% for packed pages/metadata. No files are allocated here.
    if min(frame_count, width, height) <= 0:
        raise UnsafeOutput("Render dimensions and frame count must be positive")
    return max(0.25, frame_count * (width * height * 16 + 1024 ** 2) * 1.25 / GIB)


def frame_count(unit, blocks):
    if unit == 'hoplite_b3':
        path = REPO / 'art' / 'hoplite' / 'sprites' / 'carrier.py'
        method = 'block_frames'
    else:
        if not re.fullmatch('[a-z0-9_]+', unit):
            raise UnsafeOutput('Invalid preview unit name')
        path = Path(__file__).with_name(f'unit_{unit}.py')
        method = 'frames'
    spec = importlib.util.spec_from_file_location('_preview_storage_count', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return sum(len(getattr(module, method)(block)) for block in blocks)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("preflight")
    check.add_argument("--path", type=Path, required=True)
    counts = check.add_mutually_exclusive_group(required=True)
    counts.add_argument("--frame-count", type=int)
    counts.add_argument("--unit")
    check.add_argument("--blocks", nargs='+')
    check.add_argument("--width", type=int, required=True)
    check.add_argument("--height", type=int, required=True)
    prune = commands.add_parser("prune")
    prune.add_argument("--current", type=Path, required=True)
    prune.add_argument("--kind", choices=["raw", "frames", "atlas"], required=True)
    prune.add_argument("--verified-success", action="store_true")
    version = commands.add_parser('next-version')
    version.add_argument('--parent', type=Path, required=True)
    version.add_argument('--basename', required=True)
    args = parser.parse_args()
    if args.command == "preflight":
        if args.unit and not args.blocks:
            parser.error('--unit requires --blocks')
        count = frame_count(args.unit, args.blocks) if args.unit else args.frame_count
        preflight(render_estimate(count, args.width, args.height), path=args.path)
    elif args.command == 'prune':
        print(json.dumps(prune_backups(args.current, args.kind, verified_success=args.verified_success)))
    else:
        parent = confined(args.parent)
        confined(parent / args.basename)
        print(next_backup_version(parent, args.basename))


if __name__ == "__main__":
    main()
