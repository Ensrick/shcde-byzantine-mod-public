"""Commit my own files and my own rows in shared ledgers without touching anyone else's work.

    py -3 tools/git/rowcommit.py . <spec.json> <message-file>

Why (CONVENTIONS.md section 1): several sessions edit this checkout at once and some leave files
STAGED in the shared index. A plain `git commit` sweeps their staged work into yours; committing a
row with `--cacheinfo` in the shared index replaces their staged version; committing from a private
index and leaving the shared index alone makes the shared index silently revert your row the next
time anyone commits it. This tool avoids all three (written 2026-10-08, used for the SE 2.14 record).

spec.json: {"whole": ["path", ...],                     # files entirely mine: committed from the working tree
            "rows": [{"path": "...", "after": "<substring of the anchor line>" | null (append),
                      "text": "<row, nonblank first line, no trailing newline>",
                      "replace": [["old", "new"], ...]}]}  # optional exact replacements on unchanged lines
For each row file the same edit is applied to three versions: HEAD's blob (-> the commit), the shared
index's staged blob (so another session's staged work keeps my row and is otherwise unchanged) and the
working tree (keeping its own line endings). The commit is built in a temporary index from HEAD and
HEAD moves only if it still points at the commit the edit was computed from. Whole text files are
stored with LF endings; binary files retain exact bytes. Exits non-zero, before
moving HEAD, when an anchor or replacement is not found exactly once.
"""
import json, os, subprocess, sys, tempfile

CRLF, LF = bytes([13, 10]), bytes([10])  # spelled as byte values so no tool can mangle the escapes

repo, spec_path, msg_path = sys.argv[1], sys.argv[2], sys.argv[3]
spec = json.load(open(spec_path, encoding='utf-8'))
# A blank marker matches every blob and would silently skip the requested row.
# Validate before creating a temporary index, hashing files, or changing Git state.
for row in spec.get('rows', []):
    if row['text'] and not row['text'].splitlines()[0].strip():
        raise SystemExit(f"{row['path']}: row text must start with a nonblank marker line")


def git(*args, inp=None, env=None):
    r = subprocess.run(['git', '-C', repo] + list(args), input=inp, capture_output=True, env=env)
    if r.returncode != 0:
        raise SystemExit('git ' + ' '.join(args) + ' failed: ' + r.stderr.decode(errors='replace'))
    return r.stdout


def edit(data: bytes, row: dict) -> bytes:
    nl = b'\r\n' if b'\r\n' in data else b'\n'
    text = row['text'].encode('utf-8').replace(b'\n', nl)
    for old, new in row.get('replace', []):
        o, n = [s.encode('utf-8').replace(CRLF, LF).replace(LF, nl) for s in (old, new)]
        if data.count(o) != 1:
            raise SystemExit(f"{row['path']}: replacement anchor found {data.count(o)} times: {old[:60]}")
        data = data.replace(o, n)
    if text and text.split(nl)[0] in data:
        return data  # row already present
    if not text:
        return data
    if row.get('after') is None:
        if not data.endswith(nl):
            data += nl
        return data + text + nl
    anchor = row['after'].encode('utf-8')
    if data.count(anchor) != 1:
        raise SystemExit(f"{row['path']}: anchor found {data.count(anchor)} times: {row['after'][:60]}")
    i = data.index(anchor)
    end = data.index(b'\n', i) + 1
    return data[:end] + text + nl + data[end:]


head = git('rev-parse', 'HEAD').decode().strip()
with tempfile.TemporaryDirectory(prefix='rowcommit-') as tmp_dir:
    tmp_index = os.path.join(tmp_dir, 'index')
    env = dict(os.environ, GIT_INDEX_FILE=tmp_index)
    git('read-tree', head, env=env)
    staged_updates, worktree_updates = [], []

    for path in spec.get('whole', []):
        data = open(os.path.join(repo, path), 'rb').read()
        # Match Git's binary heuristic and honor an explicit -text attribute. PCM
        # samples can contain CRLF bytes; converting them corrupts the recording.
        attr = git('check-attr', 'text', '--', path).decode('utf-8').rsplit(': ', 1)[-1].strip()
        binary = attr == 'unset' or (attr != 'set' and b'\0' in data[:8000])
        if not binary:
            data = data.replace(CRLF, LF)
        blob = git('hash-object', '-w', '--stdin', '--path=' + path, inp=data).decode().strip()
        git('update-index', '--add', '--cacheinfo', f'100644,{blob},{path}', env=env)
        staged_updates.append((path, blob))

    def edit_all(data, rows):
        for r in rows:
            data = edit(data, r)
        return data


    by_path = {}
    for row in spec.get('rows', []):
        by_path.setdefault(row['path'], []).append(row)
    for path, rows in by_path.items():
        head_data = git('show', f'{head}:{path}')
        blob = git('hash-object', '-w', '--stdin', '--path=' + path, inp=edit_all(head_data, rows)).decode().strip()
        git('update-index', '--cacheinfo', f'100644,{blob},{path}', env=env)
        staged = git('show', f':{path}')
        if staged == head_data:
            staged_updates.append((path, blob))
        else:
            staged_updates.append((path, git('hash-object', '-w', '--stdin', '--path=' + path, inp=edit_all(staged, rows)).decode().strip()))
        full = os.path.join(repo, path)
        worktree_updates.append((full, edit_all(open(full, 'rb').read(), rows)))

    tree = git('write-tree', env=env).decode().strip()
    commit = git('commit-tree', tree, '-p', head, '-F', msg_path).decode().strip()
    git('update-ref', '-m', 'rowcommit', 'HEAD', commit, head)  # fails if HEAD moved meanwhile
    for path, blob in staged_updates:
        git('update-index', '--add', '--cacheinfo', f'100644,{blob},{path}')
    for full, data in worktree_updates:
        open(full, 'wb').write(data)
    print('committed', commit[:10], 'touching', len(staged_updates), 'paths')
