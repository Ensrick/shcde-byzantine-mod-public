"""Smoke test for tools/git/rowcommit.py in a throwaway repository (never this checkout).

    py -3 tools/git/test_rowcommit.py      -> prints PASS lines; exit 0 only if every check passes

Scenario: another session has STAGED a change to a ledger and to another file and has further
UNSTAGED edits in the ledger; we commit one whole file of our own (written with CRLF) and one row
in the ledger. Checks: the commit contains only our file and our row; our whole file is stored with
LF; the other session's staged changes are still staged, now including our row; its unstaged edits
are still in the working tree, now including our row; a missing anchor fails without moving HEAD.
"""
import json, os, subprocess, sys, tempfile
from pathlib import Path

TOOL = Path(__file__).resolve().parent / 'rowcommit.py'
CR, LF = bytes([13]), bytes([10])
failures = 0


def check(ok, what):
    global failures
    print(('PASS ' if ok else 'FAIL ') + what)
    failures += 0 if ok else 1


def git(repo, *a, inp=None):
    r = subprocess.run(['git', '-C', str(repo)] + list(a), input=inp, capture_output=True)
    if r.returncode != 0:
        raise SystemExit('git ' + ' '.join(a) + ': ' + r.stderr.decode(errors='replace'))
    return r.stdout


with tempfile.TemporaryDirectory(prefix='rowcommit-test-') as tmp:
    repo = Path(tmp) / 'repo'
    repo.mkdir()
    git(repo, 'init', '-q')
    git(repo, 'config', 'user.name', 'test'); git(repo, 'config', 'user.email', 'test@example.invalid')
    git(repo, 'config', 'core.autocrlf', 'false')
    (repo / 'LEDGER.md').write_bytes(b'# Ledger' + LF + b'| A |' + LF + b'| B |' + LF)
    (repo / 'OTHER.md').write_bytes(b'x' + LF)
    git(repo, 'add', '.'); git(repo, 'commit', '-q', '-m', 'base')
    base = git(repo, 'rev-parse', 'HEAD').decode().strip()

    # Another session: staged ledger row + staged OTHER change, then an unstaged ledger edit.
    (repo / 'LEDGER.md').write_bytes(b'# Ledger' + LF + b'| A |' + LF + b'| B |' + LF + b'| staged-row |' + LF)
    (repo / 'OTHER.md').write_bytes(b'y' + LF)
    git(repo, 'add', 'LEDGER.md', 'OTHER.md')
    (repo / 'LEDGER.md').write_bytes(b'# Ledger' + LF + b'| A |' + LF + b'| B |' + LF + b'| staged-row |' + LF + b'| unstaged-row |' + LF)

    # Our work: a whole new file written with CRLF, and one row after "| A |".
    (repo / 'MINE.md').write_bytes(b'mine' + CR + LF + b'two' + CR + LF)
    spec = Path(tmp) / 'spec.json'
    spec.write_text(json.dumps({'whole': ['MINE.md'], 'rows': [{'path': 'LEDGER.md', 'after': '| A |', 'text': '| MY-ROW |'}]}), encoding='utf-8')
    msg = Path(tmp) / 'msg.txt'; msg.write_text('test commit\n', encoding='utf-8')
    r = subprocess.run([sys.executable, str(TOOL), str(repo), str(spec), str(msg)], capture_output=True, text=True)
    check(r.returncode == 0, 'rowcommit exits 0: ' + (r.stdout + r.stderr).strip()[:200])

    head = git(repo, 'rev-parse', 'HEAD').decode().strip()
    check(git(repo, 'rev-parse', 'HEAD~1').decode().strip() == base, 'exactly one new commit on top of the base')
    files = sorted(git(repo, 'diff', '--name-only', base, head).decode().split())
    check(files == ['LEDGER.md', 'MINE.md'], 'commit touches only our two paths: ' + str(files))
    check(git(repo, 'show', f'{head}:LEDGER.md') == b'# Ledger' + LF + b'| A |' + LF + b'| MY-ROW |' + LF + b'| B |' + LF,
          'committed ledger = base + our row only (no staged or unstaged rows of the other session)')
    check(git(repo, 'show', f'{head}:MINE.md') == b'mine' + LF + b'two' + LF, 'whole file stored with LF line endings')
    check(git(repo, 'show', f'{head}:OTHER.md') == b'x' + LF, "other session's staged OTHER.md was not committed")
    check(git(repo, 'show', ':OTHER.md') == b'y' + LF, "other session's staged OTHER.md is still staged")
    check(git(repo, 'show', ':LEDGER.md') == b'# Ledger' + LF + b'| A |' + LF + b'| MY-ROW |' + LF + b'| B |' + LF + b'| staged-row |' + LF,
          "staged ledger keeps the other session's row and gains ours")
    check((repo / 'LEDGER.md').read_bytes() == b'# Ledger' + LF + b'| A |' + LF + b'| MY-ROW |' + LF + b'| B |' + LF + b'| staged-row |' + LF + b'| unstaged-row |' + LF,
          "working-tree ledger keeps the other session's unstaged row and gains ours")
    staged = sorted(git(repo, 'diff', '--cached', '--name-only').decode().split())
    check(staged == ['LEDGER.md', 'OTHER.md'], 'only the other session\'s changes remain staged relative to the new HEAD: ' + str(staged))

    # A missing anchor must fail before HEAD moves.
    spec.write_text(json.dumps({'rows': [{'path': 'LEDGER.md', 'after': '| NO-SUCH-ROW |', 'text': '| X |'}]}), encoding='utf-8')
    r = subprocess.run([sys.executable, str(TOOL), str(repo), str(spec), str(msg)], capture_output=True, text=True)
    check(r.returncode != 0 and git(repo, 'rev-parse', 'HEAD').decode().strip() == head, 'missing anchor fails and leaves HEAD unchanged')

print('ALL ROWCOMMIT CHECKS PASSED' if failures == 0 else f'{failures} ROWCOMMIT CHECK(S) FAILED')
sys.exit(0 if failures == 0 else 1)
