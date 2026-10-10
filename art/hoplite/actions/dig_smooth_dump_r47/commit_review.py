"""Commit owned R47 files/rows through a private index; retain foreign staging."""
import copy
import json
import os
import subprocess
import tempfile
from pathlib import Path

H = Path(__file__).resolve().parent
ROOT = H.parents[3]
os.chdir(ROOT)

def git(*args, data=None, env=None):
    p = subprocess.run(['git', *args], input=data, capture_output=True, env=env)
    if p.returncode:
        raise RuntimeError((p.stderr + p.stdout).decode('utf-8', 'replace')[:4000])
    return p.stdout

def entries():
    return {r.split(b'\t', 1)[1]: r for r in git('ls-files', '--stage', '-z').split(b'\0') if r}

authority_path = 'art/hoplite/actions/DIG_CURRENT.json'
shared = [authority_path, 'PROJECT_WORK_ITEMS.json', 'WORK_LOG.md', 'ISSUES.md', 'DESIGN.md']
authority = json.loads((ROOT / authority_path).read_bytes())
head_authority = json.loads(git('show', 'HEAD:' + authority_path))
keys = [k for k in authority if authority.get(k) != head_authority.get(k)]
assert set(keys) <= {
    'latest_request', 'dig_motion_status', 'manifest', 'current_dig_candidate',
    'preview', 'next_work', 'current_direction_review', 'limitations',
    'author_feedback', 'current_grip_study', 'current_motion',
    'current_arm_drive_study', 'current_static_end_pose',
    'active_full_motion_development', 'latest_author_dig_correction',
    'unapproved_reusable_body_source_motion_verdict',
    'previous_r38_author_rejected_x', 'current_static_study', 'r39_prior_current_metadata', 'current_static_initial_pose', 'historical_r39_static_review', 'historical_r40_static_rejected','verification','current_review_notes','current_shared_dig_candidate','historical_r41_author_reset','accepted_detail_to_preserve','active_contact_policy','approved_primed_pose','unapproved_reusable_body_source','current_static_initial_pose_r36','accepted_r46_motion'}
work_items = json.loads((ROOT / shared[1]).read_bytes())
hop = next(p for p in work_items['deliverables'] if p['id'] == 'U-HOP')
dig = next(i for i in hop['items'] if i['id'] == 'U-HOP-02')
own_log = [x for x in (ROOT / 'WORK_LOG.md').read_bytes().splitlines()
           if x.startswith(b'2026-10-09 Sol Hoplite R47 CLAIM:') or x.startswith(b'2026-10-09 Sol Hoplite R47 RESULT:')]
assert len(own_log) == 2
def owned_row(line):
    return line.startswith(b'| U-HOP |') or line.startswith(b'| U-HOP-02 -')
rows = {x.split(b'|')[1].strip(): x for x in (ROOT / 'ISSUES.md').read_bytes().splitlines() if owned_row(x)}
assert len(rows) == 2

def merge_owned(path, base):
    if path == authority_path:
        value = json.loads(base)
        for k in keys:
            value[k] = copy.deepcopy(authority[k])
        return (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
    if path == 'PROJECT_WORK_ITEMS.json':
        value = json.loads(base)
        target = next(p for p in value['deliverables'] if p['id'] == 'U-HOP')
        target['current_parts'] = hop['current_parts']
        item = next(i for i in target['items'] if i['id'] == 'U-HOP-02')
        item['status'] = dig['status']
        item['evidence'] = dig['evidence']
        item['acceptance'] = dig['acceptance']
        return (json.dumps(value, ensure_ascii=False) + '\n').encode('utf-8')
    if path == 'WORK_LOG.md':
        result = base
        for line in own_log:
            if line not in result.splitlines():
                result += b'\n' + line + b'\n'
        return result
    if path == 'DESIGN.md':
        decision = next(x for x in (ROOT / 'DESIGN.md').read_bytes().splitlines() if x.startswith(b'2026-10-09 Hoplite R47 animation direction:'))
        return base if decision in base.splitlines() else base + b'\n' + decision + b'\n'
    lines = base.splitlines(keepends=True)
    for i, line in enumerate(lines):
        if owned_row(line):
            ending = b'\r\n' if line.endswith(b'\r\n') else b'\n'
            lines[i] = rows[line.split(b'|')[1].strip()] + ending
    return b''.join(lines)

paths = []
for p in H.rglob('*'):
    if not p.is_file() or '__pycache__' in p.parts or p.suffix == '.pyc':
        continue
    if p.suffix == '.blend' and p.name not in ('level_start.blend','hoplite_tgrip_motion.blend','failed_dirt_drop.blend'):
        continue
    paths.append(p.relative_to(ROOT).as_posix())
paths = sorted(paths)
assert len(paths) < 800 and all(p.startswith(H.relative_to(ROOT).as_posix() + '/') for p in paths)
owned = set(x.encode() for x in paths + shared)
before = entries()
foreign_before = {k: v for k, v in before.items() if k not in owned}
fd, index = tempfile.mkstemp(prefix='hoplite-r47-index-', dir=git('rev-parse', '--git-dir').decode().strip())
os.close(fd)
Path(index).unlink()
env = dict(os.environ, GIT_INDEX_FILE=str(Path(index).resolve()))
try:
    # Several owners advance HEAD concurrently. Build atop the latest tree and
    # compare-and-swap the ref; a race retries without overwriting another head.
    for attempt in range(4):
        base = git('rev-parse', 'HEAD').decode().strip()
        git('read-tree', base, env=env)
        git('add', '-f', '--pathspec-from-file=-', '--pathspec-file-nul', data=b'\0'.join(p.encode() for p in paths)+b'\0', env=env)
        for path in shared:
            data = merge_owned(path, git('show', base + ':' + path))
            oid = git('hash-object', '-w', '--stdin', data=data).strip()
            git('update-index', '--index-info', data=b'100644 ' + oid + b'\t' + path.encode() + b'\n', env=env)
        staged = git('diff', '--cached', base, '--name-only', '-z', env=env).split(b'\0')
        assert all(not p or p in owned for p in staged)
        # Frozen probe source hashes and logs remain exact evidence.
        editable = [p for p in paths if Path(p).suffix in ('.py','.json','.md','.txt')
                    and not Path(p).name.startswith(('probe_','build_static','prepare_','build_reference_landmarks','build_grasp_refit'))]
        git('diff', '--cached', base, '--check', '--', *shared, *editable, env=env)
        tree = git('write-tree', env=env).decode().strip()
        committed = git('commit-tree', tree, '-p', base, '-m',
                        'Smooth and speed approved Hoplite digging with carried dirt and side dump').decode().strip()
        result = subprocess.run(['git', 'update-ref', '-m', 'commit: Hoplite R47 native motion review',
                                 'HEAD', committed, base], capture_output=True)
        if result.returncode == 0:
            # Retain the repository's only post-commit hook behavior (Git LFS).
            git('lfs', 'post-commit')
            break
    else:
        raise RuntimeError('HEAD kept advancing; no ref was overwritten')
    # Update owned fields atop staged bytes; preserve foreign shared-file fields.
    current = entries()
    update = b''
    for path in shared:
        entry = current[path.encode()].split(b'\t', 1)[0].split()
        assert entry[2] == b'0'
        original = git('cat-file', 'blob', entry[1].decode())
        oid = git('hash-object', '-w', '--stdin', data=merge_owned(path, original)).strip()
        update += b'100644 ' + oid + b'\t' + path.encode() + b'\n'
    owned_tree = {r.split(b'\t',1)[1]:r.split(b'\t',1)[0].split() for r in git('ls-tree','-r','-z',committed,'--',H.relative_to(ROOT).as_posix()).split(b'\0') if r}
    for path in paths:
        line = owned_tree[path.encode()]
        update += line[0] + b' ' + line[2] + b'\t' + path.encode() + b'\n'
    git('update-index', '--index-info', data=update)
    after = entries()
    assert all(after.get(k) == v for k, v in foreign_before.items()), 'Foreign staged entry changed'
    print('Commit ' + committed + '; ' + str(len(paths)) + ' review paths; foreign staged entries preserved')
finally:
    if Path(index).exists():
        Path(index).unlink()
