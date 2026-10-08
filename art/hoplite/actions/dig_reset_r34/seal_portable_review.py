"""Publish the reviewed v4 packet with portable metadata; preserve its predecessor.

No native pose, guard, case, image or historical pixel note is modified.
"""
from pathlib import Path
import hashlib
import json
import shutil

H = Path(__file__).resolve().parent
R = H.parents[3]
V = R / 'art/hoplite/review/dig_reset_r34/initial_v4'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def rec(p):
    return {'path': p.relative_to(R).as_posix(), 'sha256': sha(p),
            'bytes': p.stat().st_size}


def norm(v):
    if isinstance(v, str):
        return v.replace('\\', '/').replace(R.as_posix() + '/', '')
    if isinstance(v, list):
        return [norm(x) for x in v]
    if isinstance(v, dict):
        return {norm(k): norm(x) for k, x in v.items()}
    return v


def write(p, value):
    p.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n',
                 encoding='utf-8', newline='\n')


def main():
    manifest = V / 'manifest.json'
    assert sha(manifest) == 'e9861d167a0b33ab5b4f9dc243c205a8e91ef12dceb3e9a0f71b534d7acda292'
    m = json.loads(manifest.read_bytes())
    archive = V / 'history/manifest_before_metadata_portability.json'
    old_checks = V / 'history/saved_initial_checks_before_metadata_portability.json'
    assert not archive.exists() and not old_checks.exists()
    archive.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(manifest, archive)
    shutil.copyfile(V / 'saved_initial_checks.json', old_checks)

    fresh = H / 'out/inspect_initial_v4_portable.json'
    assert sha(fresh) == 'a0aa2fc199b8b17d39ac1a792bf0a4440688f051ad4216d0a6753d403b137467'
    c = json.loads(fresh.read_bytes())
    prior = json.loads((H / 'out/inspect_initial_v4_independent.json').read_bytes())
    metadata = {'script', 'helpers', 'metadata_portability'}
    assert {k: v for k, v in c.items() if k not in metadata} == {
        k: v for k, v in prior.items() if k not in metadata}
    assert c['one_initial_native_checks_passed'] and c['new_stricter_guard_passed']
    for key in ('candidate', 'params', 'case', 'preview', 'grip_closeup', 'pixel_review'):
        assert sha(R / m[key]['path']) == m[key]['sha256']
    portable = norm(c)
    portable['capture'] = {'raw_source': rec(fresh), 'normalization':
        'Repository prefix/separators only; raw verdicts and numerical values retained.'}
    write(V / 'saved_initial_checks.json', portable)
    for name in ('README.md', 'FAILURE_REVIEW.md'):
        shutil.copyfile(H / name, V / name)

    note = V / 'metadata_portability_review.md'
    assert not note.exists()
    note.write_text(
        '# R34 v4 metadata portability supplement\n\n'
        'The initial pose, case, NativeGuard, five rendered images and original pixel review remain byte-identical. '
        'The predecessor packet and saved check are preserved in history.\n\n'
        'The legacy forearm diagnostic is published as a portable alias. Only four repository-root dictionary keys '
        'under pins changed to relative paths; every numerical value and verdict is unchanged. Its original raw '
        'hash remains explicitly recorded. The original checker is archived before this metadata-only update.\n\n'
        'An independent review compared the portable alias with the raw diagnostic, the checker diff, and the fresh '
        'saved-pose check. All nonmetadata fields of the old and new saved-pose checks are exactly equal. '
        'The active checker still remeasures untouched-source and candidate geometry; no physical rule was changed.\n\n'
        'The two raw render manifests and legacy raw diagnostic remain local provenance. Portable render manifests '
        'and the diagnostic alias are committed instead. Historical pixel notes retain their original raw hashes. '
        'Author approval and installation remain false; only the initial static pose is proposed.\n',
        encoding='utf-8', newline='\n')

    excluded = {str((H / 'out' / p).relative_to(R).as_posix()) for p in (
        'grip_v4_review_cpu/render_manifest.json',
        'waist_compensated_review_cpu/render_manifest.json',
        'left_forearm_nesting_independent.json')}
    extras = {H / 'metadata_portability.json', H / 'seal_portable_review.py',
              H / 'out/left_forearm_nesting_independent_portable.json',
              H / 'out/inspect_initial_before_metadata_portability.py', fresh,
              archive, old_checks, note}
    file_paths = {R / row['path'] for row in m['files'] if row['path'] not in excluded}
    file_paths.update(extras)
    dependency_paths = {R / row['path'] for row in m['dependencies'] if row['path'] not in excluded}
    dependency_paths.update(extras)
    dependency_paths.update((V / 'grip_render_manifest.json', V / 'initial/render_manifest.json'))
    m['schema'] = 'hoplite_reset_initial_packet_r34/3'
    m['checks'] = rec(V / 'saved_initial_checks.json')
    m['metadata_portability'] = rec(H / 'metadata_portability.json')
    m['metadata_portability_review'] = rec(note)
    m['predecessor_packet'] = rec(archive)
    m['local_only_raw_provenance'] = [row for row in m['dependencies'] if row['path'] in excluded]
    m['dependencies'] = [rec(p) for p in sorted(dependency_paths)]
    m['files'] = [rec(p) for p in sorted(file_paths)]
    write(manifest, m)
    print('Portable packet sealed:', sha(manifest), 'files:', len(m['files']))


if __name__ == '__main__':
    main()
