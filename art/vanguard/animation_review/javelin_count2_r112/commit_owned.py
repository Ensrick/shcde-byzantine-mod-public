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
    'art/vanguard/animation_review/javelin_count2_r112',
    'art/vanguard/animation_review/javelin_arm_plane_r111/approve.py',
    'art/vanguard/animation_review/javelin_arm_plane_r111/approval.json',
    'art/vanguard/animation_review/javelin_carry_r106/approve_walk.py',
    'art/vanguard/animation_review/javelin_carry_r106/approval_walk.json',
    'art/vanguard/animation_review/javelin_carry_r106/approve_sprint.py',
    'art/vanguard/animation_review/javelin_carry_r106/approval_sprint.json',
    'art/vanguard/APPROVALS.md',
    'art/vanguard/animation_review/CURRENT_REVIEW.json',
    'art/vanguard/animation_review/GAME_STATE_CHECKLIST.md'
]
marker = b'Vanguard two-javelin throw R112 and R111/R106 author approvals'
worklog = REPO / 'WORK_LOG.md'
raw = worklog.read_bytes()
rows = [r for r in raw.splitlines() if marker in r]
assert len(rows) == 1
newrow = b'| 2026-10-07 | Sol (Codex, Vanguard chat) | Vanguard two-javelin throw R112 and R111/R106 author approvals | art/vanguard/animation_review/javelin_count2_r112/, own approval/checklist rows and U-VAN-02 evidence | R111 throw and corrected R106 walk/sprint 3D-APPROVED by author. R112 two-javelin derivative PROPOSED: complete preservation checks and multi-angle material review; no native migration/export/install |'
worklog.write_bytes(raw.replace(rows[0], newrow, 1))
board = json.loads((REPO / 'PROJECT_WORK_ITEMS.json').read_text())
evidence = next(i for p in board['deliverables'] if p['id'] == 'U-VAN' for i in p['items'] if i['id'] == 'U-VAN-02')['evidence']
issue = next(r for r in (REPO / 'ISSUES.md').read_bytes().splitlines() if r.startswith(b'| U-VAN-02 - '))
shared = ['WORK_LOG.md', 'PROJECT_WORK_ITEMS.json', 'ISSUES.md']

def project(path, raw):
    if path == 'WORK_LOG.md':
        rows = [r for r in raw.splitlines() if marker in r]
        assert len(rows) <= 1
        return raw.replace(rows[0], newrow, 1) if rows else raw.rstrip() + b'\n' + newrow + b'\n'
    if path == 'ISSUES.md':
        rows = [r for r in raw.splitlines() if r.startswith(b'| U-VAN-02 - ')]
        assert len(rows) == 1
        return raw.replace(rows[0], issue, 1)
    data = json.loads(raw)
    item = next(i for p in data['deliverables'] if p['id'] == 'U-VAN' for i in p['items'] if i['id'] == 'U-VAN-02')
    item['evidence'] = evidence
    return (json.dumps(data, ensure_ascii=False, indent=2) + '\n').encode()

head = git('rev-parse', 'HEAD').decode().strip()
fd, index = tempfile.mkstemp(prefix='vanguard-r112-', suffix='.index')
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
    print(git('commit', '-m', 'art(vanguard): record approvals and review two-javelin throw\n\nRecord exact author approval of R111 throwing-arm correction and corrected R106 walk/sprint. Prepare an independently checked visibility-only two-javelin derivative, with full multi-angle material review; author approval and native export/install remain pending. Preserve rejected trial and verification resource notes.\n\nAgent: Sol (ChatGPT Codex)', env=env).decode(), flush=True)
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
