#!/usr/bin/env python3
"""Build and push the public copy of this repository.

Steps (each can be run alone, see --steps):
  clone   git clone --mirror <source> <work>/mirror.git, then drop every ref that is not
          refs/heads/* or refs/tags/* (stashes, preserve/*, remotes, notes).
  filter  git filter-repo on the mirror: remove every path in public_exclude.txt from all
          history, strip blobs over --max-blob, rewrite the private e-mail to the GitHub
          noreply address (commit, tag and file text), drop commits that become empty.
  verify  no excluded path in any commit, no blob over --max-blob, no secret pattern in any
          blob or commit/tag message, no private e-mail; personal-path hits are counted only.
  push    push to --remote in batches under --batch-bytes (GitHub refuses pushes over ~2 GB):
          main along its first-parent chain, then the other branches, then the tags.
          Plain pushes only: a non-fast-forward is an error, never forced.
          Git LFS pointers left in history (our own motion JSON) get their objects copied
          from the source's .git/lfs/objects and uploaded first (GitLab refuses refs whose
          LFS objects are missing).

Determinism: the same source history with the same public_exclude.txt, mail map and
replacement rules gives the same commit IDs, so re-running on newer history only adds
commits and the pushes fast-forward. Changing public_exclude.txt or the rules rewrites
every later commit; that needs a deliberate force push and a new announcement.

Heavy work: start it through the machine limits launcher, for example
  py -3 C:/Users/danjo/source/repos/.machine-limits/limits.py run --ram 2 --wait 30 -- \
     py -3 tools/publish/publish_public.py --work D:/ByzantinePublic-<date> \
     --filter-repo D:/ByzantinePublic-<date>/tools --remote https://github.com/Ensrick/shcde-byzantine-mod-public.git
The work folder must be new (or hold only a previous run's mirror.git for --steps verify,push).
git-filter-repo is not installed globally: install it into an owned folder
(py -3 -m pip install --target <work>/tools git-filter-repo) and pass that folder.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent
PRIVATE_EMAIL = '65567354+Ensrick@users.noreply.github.com'
PUBLIC_EMAIL = '65567354+Ensrick@users.noreply.github.com'
OLD_NOREPLY = '55092548+Ensrick@users.noreply.github.com'
MAX_BLOB = 95 * 1000 * 1000
BATCH_BYTES = 1_200_000_000

# Patterns start at a word boundary: 'helmet-mask-df1a...' is a Sketchfab URL, not an 'sk-' key.
SECRET_PATTERNS = {
    'github_token': rb'(?<![A-Za-z0-9])gh[pousr]_[A-Za-z0-9]{36,}',
    'github_fine_grained': rb'github_pat_[A-Za-z0-9_]{60,}',
    'gitlab_token': rb'(?<![A-Za-z0-9])glpat-[A-Za-z0-9_\-]{20,}',
    'google_api_key': rb'(?<![A-Za-z0-9])AIza[0-9A-Za-z_\-]{35}',
    'openai_or_anthropic_key': rb'(?<![A-Za-z0-9_\-])sk-(?:ant-|proj-)?[A-Za-z0-9_\-]{32,}',
    'aws_access_key': rb'AKIA[0-9A-Z]{16}',
    'private_key_block': rb'-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----',
    'nexus_apikey_assignment': rb'(?i)(?:nexus[_\- ]?api[_\- ]?key|apikey)["\']?\s*[:=]\s*["\'][A-Za-z0-9+/=\-]{40,}["\']',
    'slack_token': rb'xox[abprs]-[A-Za-z0-9\-]{10,}',
}
PERSONAL_PATH = re.compile(rb'(?i)C:(?:\\\\|\\|/)Users(?:\\\\|\\|/)danjo')


def child_env() -> dict:
    env = dict(os.environ)
    # The work folder may be on exFAT, which records no owner; trust it for this child only.
    # Repacks (filter-repo's own gc and ours) stay inside a ~2 GB budget: bounded delta
    # window memory and cache, two threads (the machine limits allow a quarter of the cores).
    # Do not lower core.bigFileThreshold: fast-import then streams big blobs and, on Windows,
    # cannot truncate its mapped pack when one is a duplicate (crash seen 2026-12-16).
    n = int(env.get('GIT_CONFIG_COUNT', '0'))
    for key, value in (('safe.directory', '*'), ('pack.windowMemory', '256m'),
                       ('pack.deltaCacheSize', '128m'), ('pack.threads', '2')):
        env[f'GIT_CONFIG_KEY_{n}'] = key
        env[f'GIT_CONFIG_VALUE_{n}'] = value
        n += 1
    env['GIT_CONFIG_COUNT'] = str(n)
    return env


def run(cmd, cwd=None, env=None, check=True, capture=False, inp=None):
    print('+', ' '.join(str(c) for c in cmd), flush=True)
    r = subprocess.run([str(c) for c in cmd], cwd=cwd, env=env or child_env(), check=False,
                       capture_output=capture, input=inp)
    if check and r.returncode != 0:
        if capture:
            sys.stderr.write(r.stderr.decode('utf-8', 'replace'))
        raise SystemExit(f'command failed ({r.returncode}): {cmd[:4]}')
    return r


def git(mirror: Path, *args, capture=True, check=True, inp=None):
    return run(['git', '-C', mirror, *args], capture=capture, check=check, inp=inp)


# ----------------------------------------------------------------------------- exclude list
def load_excludes(path: Path):
    literal, globs, regexes = [], [], []
    for raw in path.read_text(encoding='utf-8').splitlines():
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        if line.startswith('glob:'):
            globs.append(line[5:])
        elif line.startswith('regex:'):
            regexes.append(re.compile(line[6:]))
        else:
            literal.append(line.rstrip('/'))
    return literal, globs, regexes


def excluded(p: str, ex) -> bool:
    literal, globs, regexes = ex
    for lit in literal:
        if p == lit or p.startswith(lit + '/'):
            return True
    for g in globs:
        if fnmatch.fnmatchcase(p, g):
            return True
    return any(r.search(p) for r in regexes)


# ----------------------------------------------------------------------------- steps
def step_clone(a):
    mirror = a.work / 'mirror.git'
    if mirror.exists():
        raise SystemExit(f'{mirror} exists; use a new --work folder')
    a.work.mkdir(parents=True, exist_ok=True)
    run(['git', 'clone', '--mirror', a.source, mirror])
    refs = git(mirror, 'for-each-ref', '--format=%(refname)').stdout.decode().split()
    drop = [r for r in refs if not (r.startswith('refs/heads/') or r.startswith('refs/tags/'))]
    if drop:
        git(mirror, 'update-ref', '--stdin', inp=''.join(f'delete {r}\n' for r in drop).encode())
    git(mirror, 'remote', 'remove', 'origin', check=False)
    print(f'clone: kept {len(refs) - len(drop)} refs, dropped {len(drop)}')


def write_rules(a):
    rules = a.work / 'rules'
    rules.mkdir(exist_ok=True)
    (rules / 'mailmap').write_text(
        f'Ensrick <{PUBLIC_EMAIL}> <{PRIVATE_EMAIL}>\n'
        f'Ensrick <{PUBLIC_EMAIL}> <{OLD_NOREPLY}>\n', encoding='utf-8', newline='\n')
    (rules / 'replacements').write_text(f'{PRIVATE_EMAIL}==>{PUBLIC_EMAIL}\n',
                                        encoding='utf-8', newline='\n')
    return rules


def step_filter(a):
    mirror = a.work / 'mirror.git'
    rules = write_rules(a)
    env = child_env()
    env['PYTHONPATH'] = str(a.filter_repo) + os.pathsep + env.get('PYTHONPATH', '')
    cmd = [sys.executable, '-c', 'import git_filter_repo as f; f.main()',
           '--force', '--invert-paths', '--paths-from-file', a.exclude,
           '--strip-blobs-bigger-than', str(a.max_blob),
           '--mailmap', rules / 'mailmap', '--replace-text', rules / 'replacements',
           '--replace-message', rules / 'replacements']
    t = time.time()
    run(cmd, cwd=mirror, env=env)
    print(f'filter: {time.time() - t:.0f} s')
    git(mirror, 'reflog', 'expire', '--expire=now', '--all', check=False)
    git(mirror, 'gc', '--prune=now', '--quiet', capture=False)


def step_verify(a):
    mirror = a.work / 'mirror.git'
    ex = load_excludes(a.exclude)
    report = {'excluded_paths_found': [], 'big_blobs': [], 'secrets': [], 'private_email_hits': 0,
              'personal_path_hits': 0, 'personal_path_files': 0}
    # every path of every commit (not only first-seen names)
    out = git(mirror, '-c', 'core.quotePath=false', 'log', '--branches', '--tags', '--format=',
              '--name-only', '--no-renames', '-m', '--diff-filter=AMR').stdout.decode('utf-8', 'replace')
    paths = sorted(set(p for p in out.splitlines() if p))
    report['excluded_paths_found'] = [p for p in paths if excluded(p, ex)][:200]
    report['distinct_paths'] = len(paths)
    # every reachable object
    objs = git(mirror, 'rev-list', '--objects', '--branches', '--tags').stdout.decode('utf-8', 'replace')
    names = {}
    for line in objs.splitlines():
        sha, _, name = line.partition(' ')
        names[sha] = name
    pats = {k: re.compile(v) for k, v in SECRET_PATTERNS.items()}
    proc = subprocess.Popen(['git', '-C', str(mirror), 'cat-file', '--batch'], env=child_env(),
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    files_with_paths = set()
    for sha, name in names.items():
        proc.stdin.write(sha.encode() + b'\n')
        proc.stdin.flush()
        hdr = proc.stdout.readline().split()
        kind, size = hdr[1].decode(), int(hdr[2])
        data = proc.stdout.read(size)
        proc.stdout.read(1)
        if kind == 'blob' and size > a.max_blob:
            report['big_blobs'].append([name, size])
        if kind not in ('blob', 'commit', 'tag'):
            continue
        for k, rx in pats.items():
            m = rx.search(data)
            if m:
                report['secrets'].append([kind, name or sha, k, m.group(0)[:6].decode('ascii', 'replace') + '...'])
        report['private_email_hits'] += data.count(PRIVATE_EMAIL.encode())
        n = len(PERSONAL_PATH.findall(data))
        if n:
            report['personal_path_hits'] += n
            files_with_paths.add(name or sha)
    proc.stdin.close()
    proc.wait()
    report['personal_path_files'] = len(files_with_paths)
    report['commits'] = int(git(mirror, 'rev-list', '--count', '--branches', '--tags').stdout)
    report['branches'] = len(git(mirror, 'for-each-ref', 'refs/heads').stdout.splitlines())
    report['tags'] = len(git(mirror, 'for-each-ref', 'refs/tags').stdout.splitlines())
    report['other_refs'] = [r for r in git(mirror, 'for-each-ref', '--format=%(refname)').stdout.decode().split()
                            if not r.startswith(('refs/heads/', 'refs/tags/'))]
    report['lfs_pointers'] = len(lfs_oids(mirror))
    report['size_pack'] = git(mirror, 'count-objects', '-vH').stdout.decode()
    (a.work / 'verify_report.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
    ok = not (report['excluded_paths_found'] or report['big_blobs'] or report['secrets']
              or report['private_email_hits'] or report['other_refs'])
    print(json.dumps({k: (v if not isinstance(v, list) else len(v)) for k, v in report.items()}, indent=1))
    if not ok:
        raise SystemExit('verify: FAILED, see verify_report.json')
    print('verify: OK')


def disk_usage(mirror: Path, tip: str, have: list[str]) -> int:
    args = ['rev-list', '--objects', '--disk-usage', tip] + [f'^{h}' for h in have]
    return int(git(mirror, *args).stdout.decode().strip() or 0)


def remote_refs(a):
    r = run(['git', 'ls-remote', a.remote], capture=True, check=True)
    refs = {}
    for line in r.stdout.decode().splitlines():
        sha, ref = line.split('\t')
        refs[ref] = sha
    return refs


def push(a, mirror: Path, sha: str, ref: str):
    if a.dry_run:
        print(f'DRY push {sha[:12]} -> {ref}')
        return
    run(['git', '-C', mirror, 'push', a.remote, f'{sha}:{ref}'])


def push_ref_in_chunks(a, mirror: Path, ref: str, have: list[str]):
    tip = git(mirror, 'rev-parse', ref).stdout.decode().strip()
    if disk_usage(mirror, tip, have) <= a.batch_bytes:
        push(a, mirror, tip, ref)
        return [tip]
    chain = git(mirror, 'rev-list', '--first-parent', '--reverse', tip,
                *[f'^{h}' for h in have]).stdout.decode().split()
    pushed, lo = [], 0
    while lo < len(chain):
        # farthest commit along the chain whose new objects fit in one batch
        best, hi, l = lo, len(chain) - 1, lo
        while l <= hi:
            mid = (l + hi) // 2
            if disk_usage(mirror, chain[mid], have + pushed[-1:]) <= a.batch_bytes:
                best, l = mid, mid + 1
            else:
                hi = mid - 1
        push(a, mirror, chain[best], ref)
        pushed.append(chain[best])
        lo = best + 1
    return pushed


LFS_HEAD = b'version https://git-lfs.github.com/spec/v1'


def lfs_oids(mirror: Path) -> dict:
    """oid -> size of every Git LFS pointer reachable from branches and tags."""
    lines = git(mirror, 'rev-list', '--objects', '--branches', '--tags').stdout.decode('utf-8', 'replace').splitlines()
    shas = '\n'.join(l.split(' ', 1)[0] for l in lines).encode() + b'\n'
    chk = git(mirror, 'cat-file', '--batch-check=%(objecttype) %(objectsize) %(objectname)', inp=shas).stdout.decode()
    small = [l.split()[2] for l in chk.splitlines() if l.startswith('blob ') and int(l.split()[1]) < 1024]
    out = {}
    if not small:
        return out
    data = git(mirror, 'cat-file', '--batch', inp=('\n'.join(small) + '\n').encode()).stdout
    for m in re.finditer(rb'version https://git-lfs\.github\.com/spec/v1\noid sha256:([0-9a-f]{64})\nsize (\d+)', data):
        out[m.group(1).decode()] = int(m.group(2))
    return out


def lfs_upload(a, mirror: Path):
    oids = lfs_oids(mirror)
    if not oids:
        return
    src = Path(run(['git', '-C', a.source, 'rev-parse', '--path-format=absolute', '--git-common-dir'],
                   capture=True).stdout.decode().strip()) / 'lfs' / 'objects'
    dst = mirror / 'lfs' / 'objects'
    missing = []
    for oid in oids:
        rel = Path(oid[:2]) / oid[2:4] / oid
        if (dst / rel).is_file():
            continue
        if not (src / rel).is_file():
            missing.append(oid)
            continue
        (dst / rel).parent.mkdir(parents=True, exist_ok=True)
        (dst / rel).write_bytes((src / rel).read_bytes())
    if missing:
        raise SystemExit(f'push: {len(missing)} LFS objects are not in {src}: {missing[:5]}')
    print(f'lfs: {len(oids)} objects, {sum(oids.values())} bytes')
    if a.dry_run:
        print('DRY lfs push')
        return
    ids = sorted(oids)
    for i in range(0, len(ids), 50):
        run(['git', '-C', mirror, 'lfs', 'push', '--object-id', a.remote, *ids[i:i + 50]])


def step_push(a):
    if not a.remote:
        raise SystemExit('push: --remote is required')
    mirror = a.work / 'mirror.git'
    lfs_upload(a, mirror)
    rr = remote_refs(a)
    have = [s for s in set(rr.values())
            if git(mirror, 'cat-file', '-e', f'{s}^{{commit}}', check=False).returncode == 0]
    heads = git(mirror, 'for-each-ref', '--format=%(refname)', 'refs/heads').stdout.decode().split()
    order = (['refs/heads/main'] if 'refs/heads/main' in heads else []) + \
        [h for h in heads if h != 'refs/heads/main']
    for ref in order:
        tip = git(mirror, 'rev-parse', ref).stdout.decode().strip()
        if rr.get(ref) == tip:
            continue
        if ref in rr and git(mirror, 'merge-base', '--is-ancestor', rr[ref], tip, check=False).returncode:
            raise SystemExit(f'{ref}: remote is not an ancestor of the new tip; refusing to force')
        have += push_ref_in_chunks(a, mirror, ref, have)
    if a.dry_run:
        print('DRY push --tags')
    else:
        run(['git', '-C', mirror, 'push', a.remote, '--tags'])
    print('push: done')


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--source', default=str(REPO_ROOT), help='private repository to copy (default: this checkout)')
    p.add_argument('--work', required=True, type=Path, help='new work folder (mirror.git, rules, reports)')
    p.add_argument('--exclude', type=Path, default=HERE / 'public_exclude.txt')
    p.add_argument('--filter-repo', type=Path, help='folder holding git_filter_repo.py (pip --target)')
    p.add_argument('--remote', help='public push URL')
    p.add_argument('--max-blob', type=int, default=MAX_BLOB)
    p.add_argument('--batch-bytes', type=int, default=BATCH_BYTES)
    p.add_argument('--steps', default='clone,filter,verify,push')
    p.add_argument('--dry-run', action='store_true', help='push step prints instead of pushing')
    a = p.parse_args()
    a.work = a.work.resolve()
    a.exclude = a.exclude.resolve()
    steps = a.steps.split(',')
    if 'filter' in steps and not a.filter_repo:
        raise SystemExit('--filter-repo is required for the filter step')
    for s in steps:
        {'clone': step_clone, 'filter': step_filter, 'verify': step_verify, 'push': step_push}[s](a)


if __name__ == '__main__':
    main()
