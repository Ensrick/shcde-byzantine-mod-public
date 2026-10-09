"""Commit an explicit, pinned R38 review without absorbing foreign staging.

python commit_review.py --selection out/final_selection.json
Selection: files/dependencies arrays of {path, sha256, bytes}, and
candidate_scene_sha. Paths are canonical repository-relative paths. Shared
tracking is reconstructed from HEAD using only the owned fields/lines below.
This command does not approve, install, or rewrite working-tree shared files.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import uuid
from pathlib import Path

H = Path(__file__).resolve().parent
ROOT = H.parents[3]
PUBLIC = ROOT / 'art/hoplite/review/dig_natural_arms_r38'
AUTHORITY = ROOT / 'art/hoplite/actions/DIG_CURRENT.json'
SHARED = ('PROJECT_WORK_ITEMS.json', 'ISSUES.md', 'WORK_LOG.md', 'DESIGN.md')
ROW_FIELDS = {'U-HOP': ('current_parts',), 'U-HOP-02': ('status', 'evidence')}


def run(*args, env=None, data=None):
    result = subprocess.run(['git', *args], cwd=ROOT, env=env, input=data,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode:
        raise RuntimeError((result.stderr + result.stdout).decode(errors='replace')[-2500:])
    return result.stdout


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def head_ref():
    # Detached HEAD returns HEAD; an attached checkout returns its exact ref.
    return run('rev-parse', '--symbolic-full-name', 'HEAD').decode().strip() or 'HEAD'


def pin(value):
    if not isinstance(value, dict) or not isinstance(value.get('path'), str):
        raise ValueError('Evidence pin requires a path')
    raw = value['path']
    path = (ROOT / raw).resolve()
    if (Path(raw).is_absolute() or not path.is_relative_to(ROOT)
            or path.relative_to(ROOT).as_posix() != raw or not path.is_file()):
        raise ValueError('Missing, noncanonical, or escaping evidence: ' + raw)
    digest = value.get('sha256')
    size = value.get('bytes')
    if (not isinstance(digest, str) or not re.fullmatch('[0-9a-f]{64}', digest)
            or type(size) is not int or size < 0
            or path.stat().st_size != size or sha(path) != digest):
        raise ValueError('Selected evidence bytes differ: ' + raw)
    return path


def owned(path):
    return path.is_relative_to(H) or path.is_relative_to(PUBLIC) or path == AUTHORITY


def rows(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from rows(child)
    elif isinstance(value, list):
        for child in value:
            yield from rows(child)


def load_selection(path):
    path = path.resolve()
    if not path.is_relative_to(H / 'out') or not path.is_file():
        raise ValueError('Selection must be an existing owned out/ file')
    selection = json.loads(path.read_bytes())
    if not re.fullmatch('[0-9a-f]{64}', str(selection.get('candidate_scene_sha', ''))):
        raise ValueError('Selection requires candidate_scene_sha')
    groups = {}
    for group in ('files', 'dependencies'):
        values = selection.get(group)
        if not isinstance(values, list) or (group == 'files' and not values):
            raise ValueError('Selection requires explicit ' + group + ' list')
        pins = {}
        for value in values:
            target = pin(value)
            if target in pins:
                raise ValueError('Duplicate selection pin: ' + value['path'])
            if group == 'files' and not owned(target):
                raise ValueError('Selected file is outside owned R38 scope: ' + value['path'])
            pins[target] = value
        groups[group] = pins
    for target, value in groups['dependencies'].items():
        if target.is_relative_to(H) and groups['files'].get(target) != value:
            raise ValueError('Owned dependency must also be explicitly selected: ' + value['path'])
    return selection, groups


def check_candidate(selection, files):
    if AUTHORITY not in files:
        raise ValueError('Exact current authority must be explicitly selected with the candidate')
    pin(files[AUTHORITY])
    authority = json.loads(AUTHORITY.read_bytes())
    candidate = authority.get('current_dig_candidate', {})
    if (candidate.get('complete_native_loop') is not True
            or candidate.get('author_approved') is not False
            or candidate.get('installed') is not False):
        raise ValueError('Requires a complete unapproved/uninstalled current review')
    scene_pin = candidate.get('scene', {})
    scene = pin(scene_pin)
    if (not scene.is_relative_to(H) or scene_pin['sha256'] != selection['candidate_scene_sha']
            or files.get(scene) != scene_pin):
        raise ValueError('Current scene differs from exact selected R38 scene pin')
    return candidate


def json_owned_rows(base_bytes, current_bytes):
    """Replace only selected scalar values; retain all other HEAD JSON bytes."""
    text = base_bytes.decode('utf-8')
    decoder = json.JSONDecoder()
    matches = {}

    def skip(pos):
        while pos < len(text) and text[pos].isspace():
            pos += 1
        return pos

    def walk(pos):
        pos = skip(pos)
        if text[pos] == '{':
            fields, spans = {}, {}
            pos = skip(pos + 1)
            while text[pos] != '}':
                key, pos = decoder.raw_decode(text, pos)
                pos = skip(pos)
                if text[pos] != ':':
                    raise ValueError('Invalid HEAD JSON object')
                start = skip(pos + 1)
                value, pos = walk(start)
                fields[key], spans[key] = value, (start, pos)
                pos = skip(pos)
                if text[pos] == ',':
                    pos = skip(pos + 1)
                elif text[pos] != '}':
                    raise ValueError('Invalid HEAD JSON delimiter')
            identifier = fields.get('id')
            if identifier in ROW_FIELDS:
                if identifier in matches:
                    raise ValueError('Duplicate owned HEAD work item: ' + identifier)
                matches[identifier] = spans
            return fields, pos + 1
        if text[pos] == '[':
            values, pos = [], skip(pos + 1)
            while text[pos] != ']':
                value, pos = walk(pos)
                values.append(value)
                pos = skip(pos)
                if text[pos] == ',':
                    pos = skip(pos + 1)
                elif text[pos] != ']':
                    raise ValueError('Invalid HEAD JSON array')
            return values, pos + 1
        return decoder.raw_decode(text, pos)

    baseline, end = walk(0)
    if skip(end) != len(text):
        raise ValueError('Trailing HEAD JSON data')
    current = json.loads(current_bytes)
    patches = []
    for identifier, fields in ROW_FIELDS.items():
        sources = [row for row in rows(current) if row.get('id') == identifier]
        if len(sources) != 1 or identifier not in matches:
            raise ValueError('Missing or duplicate owned work item: ' + identifier)
        for field in fields:
            if field not in sources[0] or field not in matches[identifier]:
                raise ValueError('Missing owned work-item field: ' + identifier + '/' + field)
            start, stop = matches[identifier][field]
            patches.append((start, stop, json.dumps(sources[0][field], ensure_ascii=True)))
        destination = next(row for row in rows(baseline) if row.get('id') == identifier)
        for field in fields:
            destination[field] = sources[0][field]
    for start, stop, value in sorted(patches, reverse=True):
        text = text[:start] + value + text[stop:]
    if json.loads(text) != baseline:
        raise ValueError('Shared work-item surrogate changed a foreign value')
    return text.encode('utf-8')


def shared_surrogates(head):
    base = {name: run('show', head + ':' + name) for name in SHARED}
    current = {name: (ROOT / name).read_bytes() for name in SHARED}
    result = {'PROJECT_WORK_ITEMS.json': json_owned_rows(base['PROJECT_WORK_ITEMS.json'], current['PROJECT_WORK_ITEMS.json'])}
    for name in SHARED[1:]:
        old = base[name].decode('utf-8', errors='surrogateescape')
        now = current[name].decode('utf-8', errors='surrogateescape')
        eol = '\r\n' if '\r\n' in old else '\n'
        if name == 'ISSUES.md':
            for marker in ('| U-HOP |', '| U-HOP-02 -'):
                a = [line for line in old.splitlines(keepends=True) if line.startswith(marker)]
                b = [line for line in now.splitlines() if line.startswith(marker)]
                if len(a) != 1 or len(b) != 1:
                    raise ValueError('Missing or duplicate owned issue row: ' + marker)
                ending = '\r\n' if a[0].endswith('\r\n') else '\n' if a[0].endswith('\n') else ''
                old = old.replace(a[0], b[0] + ending, 1)
        else:
            prefix = ('2026-10-08 Sol Hoplite R38' if name == 'WORK_LOG.md'
                      else '2026-10-08 Hoplite R38 confirmed:')
            added = [line for line in now.splitlines() if line.startswith(prefix) and line not in old.splitlines()]
            if added:
                separator = '' if old.endswith(eol * 2) else eol if old.endswith(eol) else eol * 2
                old += separator + eol.join(added) + eol
        result[name] = old.encode('utf-8', errors='surrogateescape')
    return result


def index_entries(env=None):
    entries = run('ls-files', '--stage', '-z', env=env).split(b'\0')
    result = {}
    for entry in entries:
        if entry:
            name = entry.split(b'\t', 1)[1]
            result.setdefault(name, []).append(entry)
    return {name: tuple(values) for name, values in result.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--selection', type=Path, required=True)
    parser.add_argument('--out-receipt', type=Path, default=H / 'out/scoped_commit_receipt.json')
    args = parser.parse_args()
    output = args.out_receipt.resolve()
    if not output.is_relative_to(H / 'out') or output.exists():
        raise ValueError('Fresh owned commit-receipt path required')
    selection_path = args.selection.resolve()
    selection, groups = load_selection(selection_path)
    candidate = check_candidate(selection, groups['files'])
    selection_sha, authority_sha = sha(selection_path), sha(AUTHORITY)
    head = run('rev-parse', 'HEAD').decode().strip()
    reference = head_ref()
    index = Path(run('rev-parse', '--git-path', 'index').decode().strip())
    if not index.is_absolute():
        index = ROOT / index
    index = index.resolve()
    index_sha = sha(index)
    before = index_entries()
    if run('diff', '--cached', '--name-only', '-z', '--', *SHARED).strip(b'\0\r\n'):
        raise ValueError('Foreign staged shared tracking is preserved; cannot absorb it')
    for path, value in groups['dependencies'].items():
        if not path.is_relative_to(H):
            content = run('show', head + ':' + value['path'])
            if len(content) != value['bytes'] or hashlib.sha256(content).hexdigest() != value['sha256']:
                raise ValueError('External dependency differs from raw HEAD bytes: ' + value['path'])
    shared = shared_surrogates(head)
    H.joinpath('out').mkdir(exist_ok=True)
    private = (H / 'out' / ('private_index_' + uuid.uuid4().hex)).resolve()
    sync = (H / 'out' / ('sync_index_' + uuid.uuid4().hex)).resolve()
    env = dict(os.environ, GIT_INDEX_FILE=str(private))
    run('read-tree', head, env=env)
    names = [value['path'] for value in groups['files'].values()]
    run('-c', 'core.autocrlf=false', '--literal-pathspecs', 'add', '-f', '--', *names, env=env)
    for path, value in groups['files'].items():
        content = run('show', ':' + value['path'], env=env)
        if len(content) != value['bytes'] or hashlib.sha256(content).hexdigest() != value['sha256']:
            raise ValueError('Git filter changed selected raw bytes: ' + value['path'])
    for name, data in shared.items():
        blob = run('-c', 'core.autocrlf=false', 'hash-object', '-w', '--stdin', data=data).decode().strip()
        run('update-index', '--add', '--cacheinfo', '100644,' + blob + ',' + name, env=env)
    changed = [name for name in run('diff', '--cached', '--name-only', '-z', head, env=env).split(b'\0') if name]
    allowed = {name.encode('utf-8') for name in names} | {name.encode('utf-8') for name in SHARED}
    if not changed or any(name not in allowed for name in changed):
        raise ValueError('No selected changes, or private commit contains a foreign path')
    run('-c', 'core.whitespace=blank-at-eol,space-before-tab,cr-at-eol,-blank-at-eof',
        'diff', '--cached', '--check', head, env=env)
    tree = run('write-tree', env=env).decode().strip()
    message = (b'art(hoplite): review high-hip arm-driven complete dig\n\n'
               b'R38 full native review with exact corrected BOTH-seed grasps and source physical protection. '
               b'Author review and equipped findings remain separate; unapproved and uninstalled.\n\n'
               b'Agent: Sol (ChatGPT Codex)\n')
    commit = run('commit-tree', tree, '-p', head, data=message).decode().strip()
    for group in groups.values():
        for value in group.values():
            pin(value)
    if sha(selection_path) != selection_sha or sha(AUTHORITY) != authority_sha:
        raise ValueError('Selection/authority moved; recoverable private commit ' + commit)
    lock = Path(str(index) + '.lock')
    lock_fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    try:
        if (sha(index) != index_sha or run('rev-parse', 'HEAD').decode().strip() != head
                or head_ref() != reference):
            raise ValueError('Shared HEAD/index moved; recoverable private commit ' + commit)
        shutil.copyfile(index, sync)
        sync_env = dict(os.environ, GIT_INDEX_FILE=str(sync))
        entries = index_entries(env)
        if any(len(entries[name]) != 1 for name in changed):
            raise ValueError('Private owned index entry is not uniquely resolved')
        run('update-index', '-z', '--index-info', data=b''.join(entries[name][0] + b'\0' for name in changed), env=sync_env)
        after = index_entries(sync_env)
        foreign = lambda data: {name: entry for name, entry in data.items() if name not in changed}
        if foreign(before) != foreign(after):
            raise ValueError('Foreign staging verification failed before HEAD update')
        run('update-ref', reference, commit, head)
        try:
            os.replace(sync, index)
        except OSError as exc:
            raise RuntimeError('HEAD advanced to ' + commit + '; prepared index remains at ' + str(sync)) from exc
        if foreign(before) != foreign(index_entries()):
            raise ValueError('Foreign staging verification failed while index lock is held')
    finally:
        os.close(lock_fd)
        lock.unlink()
    result = {'schema': 'hoplite_r38_explicit_scoped_commit/1', 'commit': commit, 'parent': head,
              'pinned_HEAD_reference': reference,
              'selection': {'path': selection_path.relative_to(ROOT).as_posix(), 'sha256': selection_sha},
              'candidate_scene_sha': selection['candidate_scene_sha'],
              'owned_paths': [name.decode('utf-8', errors='surrogateescape') for name in changed],
              'external_dependencies_HEAD_bytes_verified': True,
              'shared_surrogate_fields': ROW_FIELDS, 'unrelated_staging_preserved': True,
              'working_tree_shared_files_modified': False, 'author_approved': False, 'installed': False}
    output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    private.unlink()
    print(json.dumps({'commit': commit, 'owned_path_count': len(changed),
                      'unrelated_staging_preserved': True, 'receipt': str(output.relative_to(ROOT))}))


if __name__ == '__main__':
    main()
