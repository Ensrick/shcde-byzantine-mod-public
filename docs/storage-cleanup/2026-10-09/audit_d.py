"""Audit older D: generated artifacts while retaining every source and physics bank."""
import collections
import datetime
import hashlib
import json
import os
import subprocess
from pathlib import Path

HERE = Path(__file__).parent
REPO = HERE.parents[2]
ROOT = Path(r'D:\CodexArtReviews')
CURRENT = {
    'icon_bearer_walk_r86', 'icon_bearer_run_r88', 'icon_bearer_idle_r89',
    'icon_bearer_death_arrow_r90d', 'icon_bearer_death_melee_r91',
    'icon_bearer_thrust_r94', 'icon_bearer_victory_r11',
    'icon_bearer_varangian_cut_response_r17', 'icon_bearer_team_r96',
    'sentinel_game_ready_r77', 'sentinel_game_ready_r78',
}
CUTOFF = datetime.datetime(2026, 10, 9).timestamp()
active = subprocess.check_output(['powershell', '-NoProfile', '-Command',
    "Get-CimInstance Win32_Process | Where-Object { $_.Name -match 'blender|python' } | Select-Object Name,ProcessId,CommandLine | ConvertTo-Json -Compress"], text=True)
(HERE / 'D_active_processes.json').write_text(active, encoding='utf-8')
rows = []
protected = []
all_bytes = collections.Counter()
remove_bytes = collections.Counter()
kept_bytes = collections.Counter()
duplicates = []
log_samples = HERE / 'retained_log_summaries'
log_samples.mkdir(exist_ok=True)


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(4 * 1024 * 1024), b''):
            h.update(b)
    return h.hexdigest()


for top in os.scandir(ROOT):
    if not top.is_dir(follow_symlinks=False):
        continue
    scope = Path(top.path)
    # Border Rider is actively exporting and has external physics/motion references.
    excluded = top.name in CURRENT or top.name.startswith('border_rider') or top.name == '_tmp_claude'
    todo = [top.path]
    while todo:
        d = todo.pop()
        with os.scandir(d) as entries:
            for e in entries:
                st = e.stat(follow_symlinks=False)
                if getattr(st, 'st_file_attributes', 0) & 0x400:
                    raise RuntimeError(f'Reparse point in D scope: {e.path}')
                if e.is_dir(follow_symlinks=False):
                    todo.append(e.path)
                    continue
                if not e.is_file(follow_symlinks=False):
                    continue
                p = Path(e.path)
                rel = p.relative_to(scope)
                parts = tuple(x.lower() for x in rel.parts[:-1])
                ext = p.suffix.lower()
                all_bytes[top.name] += st.st_size
                category = None
                if not excluded and st.st_mtime < CUTOFF:
                    # Renderers produce beauty/shadow/topology files under raw and frames.
                    # Deliberately preserve .npz outside raw (some contain cloth/motion banks),
                    # all bphys, all standalone textures, all packed/staged atlases.
                    if 'raw' in parts and ext in {'.png', '.npy', '.npz'}:
                        category = 'older_raw_render'
                    elif ('frames' in parts or 'frames_prefinished' in parts or 'finished' in parts) and ext == '.png':
                        category = 'older_render_frames'
                    elif ext == '.log' and st.st_size > 1024**2:
                        category = 'older_verbose_log'
                        h = sha(p)
                        with open(p, 'rb') as f:
                            head = f.read(4096)
                            f.seek(max(0, st.st_size - 4096))
                            tail = f.read(4096)
                        (log_samples / (h + '.json')).write_text(json.dumps({
                            'path': str(p), 'bytes': st.st_size, 'sha256': h,
                            'first4096': head.decode('utf-8', errors='replace'),
                            'last4096': tail.decode('utf-8', errors='replace')}, indent=2), encoding='utf-8')
                    # Only byte-identical automatic scene backups can be removed;
                    # different earlier source scenes are retained.
                    main_name = None
                    if ext in {'.blend1', '.blend2'}:
                        main_name = p.name[:-1]
                    elif '.blend.bak.v' in p.name:
                        main_name = p.name.split('.bak.v')[0]
                    if main_name:
                        main = p.with_name(main_name)
                        if main.is_file() and main.stat().st_size == st.st_size:
                            h = sha(p)
                            if sha(main) == h:
                                category = 'byte_identical_scene_backup'
                                duplicates.append({'removed': str(p), 'retained': str(main), 'sha256': h})
                    # Completed copies of our exact prior managed-test builds only.
                    if top.name == '_tmp_icon_bearer' and rel.parts and rel.parts[0].startswith((
                            'icon-bearer-controller-', 'icon-chaining-regression-',
                            'icon-cut-clock-regression-', 'icon-presentation-regression-',
                            'icon-victory-regression-', 'icon-serialization-regression-',
                            'icon-guard-regression-')):
                        category = 'completed_icon_bearer_test_copy'
                if category:
                    rows.append([str(p), st.st_size, st.st_mtime_ns, category, str(scope)])
                    remove_bytes[category] += st.st_size
                else:
                    kept_bytes[ext] += st.st_size
                    # Metadata fingerprint of retained sources/caches. Active Border Rider excluded
                    # from later equality assertions because its owner is deliberately still writing.
                    mutable_audit = top.name.startswith('storage_audit_') and p.name == 'progress.json'
                    if not top.name.startswith('border_rider') and not mutable_audit and ext in {'.blend', '.bphys', '.npz', '.npy', '.png', '.jpg', '.jpeg', '.json', '.py'}:
                        protected.append([str(p), st.st_size, st.st_mtime_ns])

# Hash the exact eight approved Icon Bearer scene inputs used by current exporters.
approved = []
for name in sorted(CURRENT):
    if not name.startswith('icon_bearer') or name == 'icon_bearer_team_r96':
        continue
    p = ROOT / name / (name + '_LOCAL.blend')
    if not p.exists():
        raise RuntimeError(f'Missing approved source scene: {p}')
    approved.append({'path': str(p), 'bytes': p.stat().st_size, 'sha256': sha(p)})

(HERE / 'D_files.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')
(HERE / 'D_protected_metadata.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in protected), encoding='utf-8')
(HERE / 'D_approved_scene_hashes.json').write_text(json.dumps(approved, indent=2), encoding='utf-8')
(HERE / 'D_duplicate_proofs.json').write_text(json.dumps(duplicates, indent=2), encoding='utf-8')
plan = {'state': 'VERIFIED_GENERATED_ARTIFACTS', 'files': len(rows),
        'bytes': sum(remove_bytes.values()), 'GiB': round(sum(remove_bytes.values()) / 1024**3, 3),
        'categories_bytes': dict(remove_bytes), 'kept_bytes_by_extension': dict(kept_bytes),
        'protected_metadata_files': len(protected), 'protected_scene_hashes': len(approved),
        'roots': sorted({r[4] for r in rows}), 'excluded_current_rounds': sorted(CURRENT),
        'excluded_active_prefixes': ['border_rider'],
        'author_authorization': 'Just keep whatever we need to make the model and whatever is needed to properly get a new render in-game',
        'sources_and_physics_preserved': True, 'packed_atlases_preserved': True,
        'all_scene_backups_retained_unless_byte_identical': True}
(HERE / 'D_plan.json').write_text(json.dumps(plan, indent=2), encoding='utf-8')
print(json.dumps({k: v for k, v in plan.items() if k not in ('roots', 'kept_bytes_by_extension')}), flush=True)
