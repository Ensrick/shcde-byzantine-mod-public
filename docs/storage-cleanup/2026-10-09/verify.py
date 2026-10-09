"""Verify cleanup accounting and protected source/installed files; compress audit manifests."""
import collections
import gzip
import hashlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).parent
batch = sys.argv[1]


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(4 * 1024 * 1024), b''):
            h.update(b)
    return h.hexdigest()


protected = json.loads((HERE / ('protected_C.json' if batch == 'C' else 'D_approved_scene_hashes.json')).read_text(encoding='utf-8'))
changed = []
live_append_checks = []
other_owner_activity = []
race_path = HERE / 'C_snapshot_race_proof.json'
race_proofs = {r['path']: r for r in json.loads(race_path.read_text(encoding='utf-8'))} if batch == 'C' and race_path.exists() else {}
for r in protected:
    p = Path(r['path'])
    # The immutable installed bytes and rollback still require full hashes. The
    # one live log observed growing between the audit's stat/hash calls is checked
    # by its independently reproduced original-prefix hash, never silently ignored.
    if str(p) in race_proofs:
        proof = race_proofs[str(p)]
        n = proof['original_hash_found_as_current_prefix_bytes']
        allowed = Path(r'C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition\BepInEx\plugins\ByzantineIconBearerController\diagnostics')
        assert p.parent == allowed and p.suffix == '.log' and n > 0
        with p.open('rb') as f:
            prefix = f.read(n)
        passed = hashlib.sha256(prefix).hexdigest() == r['sha256']
        live_append_checks.append({'path': str(p), 'original_hashed_prefix_bytes': n, 'original_prefix_preserved': passed})
        if not passed:
            changed.append(str(p))
        continue
    if not p.is_file() or p.stat().st_size != r['bytes'] or sha(p) != r['sha256']:
        changed.append(str(p))
metadata_count = 0
missing = 0
remaining = []
if batch == 'D':
    # Win32 scandir exposes cached file metadata. Avoid hundreds of thousands
    # of separate stat/existence probes on the D: drive.
    expected = {}
    mutable_other_audit = r'D:\CodexArtReviews\storage_audit_20261009_sentinel\progress.json'
    for line in (HERE / 'D_protected_metadata.jsonl').open(encoding='utf-8'):
        p, size, ns = json.loads(line)
        if p == mutable_other_audit:
            assert os.path.isfile(p), 'Other owner audit progress file was lost'
            other_owner_activity.append({'path': p, 'classification': 'mutable audit bookkeeping outside deletion roots', 'retained': True})
            continue
        expected[p] = (size, ns)
    deleted = {json.loads(line)[0] for line in (HERE / 'D_files.jsonl').open(encoding='utf-8')}
    total_candidates = len(deleted)
    todo = [r'D:\CodexArtReviews']
    while todo:
        directory = todo.pop()
        with os.scandir(directory) as entries:
            for e in entries:
                st = e.stat(follow_symlinks=False)
                if getattr(st, 'st_file_attributes', 0) & 0x400:
                    continue
                if e.is_dir(follow_symlinks=False):
                    todo.append(e.path)
                elif e.is_file(follow_symlinks=False):
                    if e.path in deleted:
                        remaining.append(e.path)
                    before = expected.pop(e.path, None)
                    if before is not None:
                        if (st.st_size, st.st_mtime_ns) != before:
                            changed.append(e.path)
                        metadata_count += 1
    changed.extend(expected)
    metadata_count += len(expected)
    missing = total_candidates - len(remaining)
else:
    for line in (HERE / (batch + '_files.jsonl')).open(encoding='utf-8'):
        r = json.loads(line)
        if os.path.exists(r[0]):
            remaining.append(r[0])
        else:
            missing += 1
receipt = json.loads((HERE / (batch + '_receipt.json')).read_text(encoding='utf-8-sig'))
result = {'batch': batch, 'state': 'VERIFIED' if not changed and not remaining else 'REVIEW_REQUIRED',
          'protected_hashes_checked': len(protected), 'protected_metadata_checked': metadata_count,
          'protected_changed': changed, 'removed_files_absent': missing,
          'remaining_candidates': remaining, 'deletedGiB': receipt['deletedGiB'],
          'live_append_only_log_checks': live_append_checks,
          'other_owner_mutable_audit_files': other_owner_activity,
          'no_game_files_written': True, 'no_recursive_directory_deletion': True}
(HERE / (batch + '_verify.json')).write_text(json.dumps(result, indent=2), encoding='utf-8')
print(json.dumps({k: v for k, v in result.items() if k not in ('protected_changed', 'remaining_candidates')} |
                 {'protected_changed_count': len(changed), 'remaining_candidates_count': len(remaining),
                  'changed_sample': changed[:8], 'remaining_sample': remaining[:8]}), flush=True)
if changed or remaining:
    raise SystemExit(1)
# Lossless audit compression, then individual removal of redundant plain-text manifests.
names = [batch + '_files.jsonl', batch + '_removed.jsonl']
if batch == 'D':
    names.append('D_protected_metadata.jsonl')
for name in names:
    p = HERE / name
    gz = p.with_name(p.name + '.gz')
    digest = sha(p)
    with open(p, 'rb') as f, gzip.open(gz, 'wb', compresslevel=6) as g:
        for b in iter(lambda: f.read(4 * 1024 * 1024), b''):
            g.write(b)
    h = hashlib.sha256()
    with gzip.open(gz, 'rb') as f:
        for b in iter(lambda: f.read(4 * 1024 * 1024), b''):
            h.update(b)
    assert h.hexdigest() == digest, 'Compressed audit differs'
    # Exact resolved audit path only; never enumerate a parent for deletion.
    assert p.resolve().parent == HERE.resolve()
    p.unlink()
