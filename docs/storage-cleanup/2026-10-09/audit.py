"""Inventory authorized generated files; never delete or follow reparse points."""
import collections
import datetime
import hashlib
import json
import os
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).parent
TEMP = Path(os.environ['TEMP'])
ACTIVE = subprocess.check_output([
    'powershell', '-NoProfile', '-Command',
    "Get-CimInstance Win32_Process | Where-Object { $_.Name -match 'blender|python|Stronghold' } | Select-Object Name,ProcessId,CommandLine | ConvertTo-Json -Compress"
], text=True)
(OUT / 'active_processes.json').write_text(ACTIVE, encoding='utf-8')


def ordinary_files(root):
    root = Path(root)
    if not root.exists():
        return
    todo = [root]
    while todo:
        p = todo.pop()
        s = p.stat(follow_symlinks=False)
        if getattr(s, 'st_file_attributes', 0) & 0x400:
            raise RuntimeError(f'Reparse point in cleanup scope: {p}')
        if p.is_dir():
            with os.scandir(p) as entries:
                for e in entries:
                    st = e.stat(follow_symlinks=False)
                    if getattr(st, 'st_file_attributes', 0) & 0x400:
                        raise RuntimeError(f'Reparse point in cleanup scope: {e.path}')
                    if e.is_dir(follow_symlinks=False):
                        todo.append(Path(e.path))
                    elif e.is_file(follow_symlinks=False):
                        yield Path(e.path), st
        else:
            yield p, s


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1024 * 1024), b''):
            h.update(b)
    return h.hexdigest()


tracked = {p.lower().replace('/', '\\') for p in subprocess.check_output(
    ['git', 'ls-files', '-z'], cwd=REPO).decode('utf-8').split('\0') if p}
plan = json.loads((REPO / 'art/hoplite/storage_audit_2026-10-05/cleanup_plan.json').read_text(encoding='utf-8'))
targets = [(REPO / c['path'], c['category']) for c in plan['candidates']]
base = REPO / 'runtime/preview/out'
for pat in ['icon_bearer_attacks/raw/*.bak*', 'icon_bearer_attacks/frames.bak*',
            'icon_bearer_attacks/thrust.r20_fresh.bak*', 'old/IconBearerAttacks/*',
            'old/identity_units/IconBearerAttacks/*']:
    targets += [(p, 'icon_bearer_old_render') for p in base.glob(pat)]
prefixes = ('icon-bearer-controller-', 'icon-chaining-regression-', 'icon-cut-clock-regression-',
            'icon-presentation-regression-', 'icon-victory-regression-',
            'icon-serialization-regression-', 'icon-guard-regression-')
targets += [(p, 'icon_bearer_completed_test') for p in TEMP.iterdir()
            if p.name.startswith(prefixes) and p.is_dir()]

protected = []
receipt = json.loads((REPO / 'runtime/icon-bearer/installed.json').read_text(encoding='utf-8-sig'))
game = Path(r'C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition')
for root in [REPO / receipt['backup'], game / receipt['target'],
             REPO / 'runtime/preview/out/identity_units/IconBearerAttacks',
             REPO / 'runtime/preview/out/identity_units/IconBearerVictory']:
    if not root.exists():
        raise RuntimeError(f'Missing protected root: {root}')
    for p, s in ordinary_files(root):
        protected.append({'path': str(p), 'bytes': s.st_size, 'sha256': sha(p)})
(OUT / 'protected_C.json').write_text(json.dumps(protected, indent=2), encoding='utf-8')

rows = []
summary = collections.Counter()
kept = collections.Counter()
bulk = {'.png', '.npy', '.npz', '.exr', '.tga', '.jpg', '.jpeg', '.tif', '.tiff'}
cutoff = datetime.datetime(2026, 10, 9, 0, 0).timestamp()
for root, category in targets:
    full = os.path.abspath(root)
    if not (full.lower().startswith(str(REPO).lower() + os.sep) or
            full.lower().startswith(str(TEMP).lower() + os.sep)):
        raise RuntimeError(f'Unexpected boundary: {full}')
    for p, st in ordinary_files(root):
        if st.st_mtime >= cutoff:
            raise RuntimeError(f'New write in historical batch: {p}')
        if p.is_relative_to(REPO) and str(p.relative_to(REPO)).lower() in tracked:
            raise RuntimeError(f'Tracked deletion candidate: {p}')
        remove = category in ('installer_test_fixture', 'verbose_render_log', 'icon_bearer_completed_test') or p.suffix.lower() in bulk
        if remove:
            rows.append([str(p), st.st_size, st.st_mtime_ns, category, str(root)])
            summary[category] += st.st_size
        else:
            kept[category] += st.st_size
(OUT / 'C_files.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')
result = {'state': 'VERIFIED_FOR_AUTHORIZED_REMOVAL', 'files': len(rows),
          'bytes': sum(summary.values()), 'GiB': round(sum(summary.values()) / 1024**3, 3),
          'categories_bytes': dict(summary), 'retained_metadata_bytes': dict(kept),
          'protected_files': len(protected), 'manifest': 'C_files.jsonl',
          'author_authorization': 'Go ahead and remove the verified C: batch, keeping the current assets and latest rollback.',
          'roots': [str(p) for p, _ in targets]}
(OUT / 'C_plan.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
print(json.dumps({k: v for k, v in result.items() if k != 'roots'}), flush=True)
