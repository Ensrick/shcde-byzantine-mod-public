"""Commit only this review and owned approval/evidence rows in a shared checkout."""
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]

def git(*args, env=None, input=None):
    r = subprocess.run(['git', *args], cwd=REPO, env=env, input=input, capture_output=True)
    if r.returncode:
        print(r.stderr.decode(errors='replace'))
        r.check_returncode()
    return r.stdout

assert (HERE / 'media_review.json').exists(), 'Review the actual complete frames first.'
own = [
    'art/vanguard/animation_review/victory_shield_r119',
    'art/vanguard/APPROVALS.md',
    'art/vanguard/animation_review/CURRENT_REVIEW.json',
    'art/vanguard/animation_review/GAME_STATE_CHECKLIST.md'
]
marker = b'Vanguard victory shield R119'
worklog = REPO / 'WORK_LOG.md'
raw = worklog.read_bytes()
rows = [r for r in raw.splitlines() if marker in r]
assert len(rows) == 1
newrow = b'| 2026-10-08 | Sol (Codex, Vanguard chat) | ~~Vanguard victory shield R119~~ | art/vanguard/animation_review/victory_shield_r119/, owned approval/checklist rows and U-VAN-03 evidence | PROPOSED shield-only correction;169 direction RED/GREEN samples, exact body/action/sword/assets preserved, full three-view material/contact review. R118 rejected shield/right arm approved; new verdict and native/export/game work pending |'
worklog.write_bytes(raw.replace(rows[0], newrow, 1))
board = json.loads((REPO / 'PROJECT_WORK_ITEMS.json').read_text(encoding='utf-8'))
owned_ids = ('U-VAN-03',)
evidence = {i['id']: i['evidence'] for p in board['deliverables'] if p['id'] == 'U-VAN' for i in p['items'] if i['id'] in owned_ids}
issue = {key: next(r for r in (REPO / 'ISSUES.md').read_bytes().splitlines() if r.startswith(('| ' + key + ' - ').encode())) for key in owned_ids}
shared = ['WORK_LOG.md', 'PROJECT_WORK_ITEMS.json', 'ISSUES.md']

def project(path, raw):
    if path == 'WORK_LOG.md':
        rows = [r for r in raw.splitlines() if marker in r]
        assert len(rows) <= 1
        return raw.replace(rows[0], newrow, 1) if rows else raw.rstrip() + b'\n' + newrow + b'\n'
    if path == 'ISSUES.md':
        for key in owned_ids:
            rows = [r for r in raw.splitlines() if r.startswith(('| ' + key + ' - ').encode())]
            assert len(rows) == 1
            raw = raw.replace(rows[0], issue[key], 1)
        return raw
    data = json.loads(raw)
    for i in next(p['items'] for p in data['deliverables'] if p['id'] == 'U-VAN'):
        if i['id'] in evidence:
            i['evidence'] = evidence[i['id']]
    return (json.dumps(data, ensure_ascii=False, indent=2) + '\n').encode()

head = git('rev-parse', 'HEAD').decode().strip()
fd, index = tempfile.mkstemp(prefix='vanguard-r119-', suffix='.index')
os.close(fd)
indexpath = Path(git('rev-parse', '--git-path', 'index').decode().strip())
shutil.copyfile(indexpath if indexpath.is_absolute() else REPO / indexpath, index)
env = os.environ.copy()
env['GIT_INDEX_FILE'] = index
try:
    # Retain cached stat information for unchanged files; do not scan heavy assets anew.
    git('read-tree', 'HEAD', env=env)
    git('add', '--', *own, env=env)
    for p in shared:
        payload = project(p, git('show', 'HEAD:' + p))
        blob = git('hash-object', '-w', '--stdin', input=payload).decode().strip()
        git('update-index', '--cacheinfo', f'100644,{blob},{p}', env=env)
    changed = git('diff', '--cached', '--name-only', env=env).decode().splitlines()
    assert changed and all(p in shared or any(p == root or p.startswith(root + '/') for root in own) for p in changed)
    # This temporary staged tree is explicit and sealed. Avoid refreshing other
    # chats' in-progress worktree files during commit. Flags never reach the
    # regular index; all validation below reads the actual staged blobs.
    git('update-index', '--assume-unchanged', '-z', '--stdin', env=env,
        input=git('ls-files', '-z', env=env))
    git('diff', '--cached', '--check', env=env)
    r = subprocess.run(['pwsh', '-NoProfile', '-File', 'tools/check_personal_paths.ps1', '-Staged'], cwd=REPO, env=env, capture_output=True, text=True)
    print(r.stdout, r.stderr, flush=True)
    r.check_returncode()
    assert git('rev-parse', 'HEAD').decode().strip() == head, 'HEAD changed; rerun from latest HEAD.'
    print(git('commit', '-m', 'art(vanguard): correct upside-down celebration kite shield\n\nR119 builds on R118 at0bfe9e5a. Author: No good, his shield is upside down, the right arm is fine. Rotate only kite within its face plane around the preserved forearm origin.169 source RED/candidate GREEN phases and exact complete body/sword/curve/asset preservation; full equipped checks and three-view material review. Source/media frozen, partial right-arm approval recorded. Corrected preview verdict pending; no export or installation.\n\nAgent: Sol (ChatGPT Codex)', env=env).decode(), flush=True)
    entries = []
    for p in shared:
        payload = project(p, git('show', ':' + p))
        blob = git('hash-object', '-w', '--stdin', input=payload).decode().strip()
        entries.append(f'100644 {blob}\t{p}\n')
    for root in own:
        for line in git('ls-tree', '-r', 'HEAD', '--', root).decode().splitlines():
            meta, path = line.split('\t')
            mode, kind, blob = meta.split()
            entries.append(f'{mode} {blob}\t{path}\n')
    git('update-index', '--index-info', input=''.join(entries).encode())
finally:
    Path(index).unlink(missing_ok=True)
