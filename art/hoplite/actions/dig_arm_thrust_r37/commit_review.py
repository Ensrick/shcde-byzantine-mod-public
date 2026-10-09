"""Commit selected R37 review evidence with a private index and owned rows."""
import hashlib
import json
import os
import subprocess
import uuid
from pathlib import Path

H = Path(__file__).resolve().parent
ROOT = H.parents[3]
PUBLIC = ROOT / 'art/hoplite/review/dig_arm_thrust_r37'
PREFIX = H.relative_to(ROOT).as_posix() + '/'


def run(*args, env=None, data=None):
    result = subprocess.run(['git', *args], cwd=ROOT, env=env, input=data,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode:
        raise RuntimeError((result.stderr + result.stdout).decode(errors='replace')[-2000:])
    return result.stdout


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from rows(child)
    elif isinstance(value, list):
        for child in value:
            yield from rows(child)


def pin(value):
    path = (ROOT / value['path']).resolve()
    if not path.is_relative_to(ROOT) or not path.is_file() or sha(path) != value['sha256']:
        raise ValueError('Selected evidence missing or changed: ' + str(value['path']))
    return path


def main():
    head = run('rev-parse', 'HEAD').decode().strip()
    index = Path(run('rev-parse', '--git-path', 'index').decode().strip())
    if not index.is_absolute():
        index = ROOT / index
    index_sha = sha(index)
    before = run('ls-files', '--stage').decode().splitlines()
    private = H / 'out' / ('private_index_' + uuid.uuid4().hex)
    env = dict(os.environ, GIT_INDEX_FILE=str(private.resolve()))
    run('read-tree', head, env=env)
    authority_path = ROOT / 'art/hoplite/actions/DIG_CURRENT.json'
    authority = json.loads(authority_path.read_bytes())
    candidate = authority['current_dig_candidate']
    if not candidate['complete_native_loop'] or candidate['author_approved'] or candidate['installed']:
        raise ValueError('Requires a complete unapproved/uninstalled review candidate')
    selected = [authority_path]
    for name in ('scene', 'recipe', 'mechanical_review', 'equipped_geometry_review', 'pixel_review',
                 'preview', 'media_manifest'):
        selected.append(pin(candidate[name]))
    if not selected[1].is_relative_to(H) or candidate['scene']['sha256'] != '5839770ac2f3922b09c6f91df553d9630171c0b7555226d7b8a65e6f8c3f3463':
        raise ValueError('Final native differs from selected D')
    selected.extend(pin(value) for value in candidate['reconstruction_inputs'])
    publication = json.loads(pin(candidate['media_manifest']).read_bytes())
    if publication['manifest_kind'] != 'publication_selection':
        raise ValueError('Compact publication required')
    for path, value in publication['outputs'].items():
        target = pin({'path': path, 'sha256': value['sha256']})
        if not target.is_relative_to(PUBLIC):
            raise ValueError('Published output escapes owned review')
        selected.append(target)
    selected.extend([ROOT / publication['render_manifest'],
        ROOT / publication['full_media_manifest']['path']])
    for name in ('mechanical_review', 'equipped_geometry_review'):
        report = json.loads(pin(candidate[name]).read_bytes())
        selected.extend(pin(value) for value in report['inputs'])
    source = pin(authority['unapproved_reusable_body_source'])
    source_report = json.loads(source.read_bytes())
    selected.extend([source, pin(source_report['bank'])])
    selected.extend(pin(value) for value in source_report['inputs'])
    cache = publication['local_uncommitted']['native_PBR_cache_restore_prerequisite']['dependency_inventory']
    if not cache:
        raise ValueError('Pinned PBR restoration inventory required')
    selected.append(pin(cache))
    # Ancestor build/safety provenance is already committed and must stay exact.
    prior = json.loads((H.parent / 'dig_complete_r36_motion/out/final_packaging_audit.json').read_bytes())
    external = [ROOT / p for p in prior['minimum_reconstruction_inputs'] + prior['essential_source_and_seed_proofs']]
    own_code = [H / '.gitattributes', H / 'README.md', H / 'FAILURE_REVIEW.md', H / 'recipe_d.json',
                PUBLIC / '.gitattributes', *H.glob('*.py'), *(H / 'reference').glob('*.py')]
    all_paths = list(dict.fromkeys(path.resolve() for path in [*selected, *own_code, *external]))
    inventory = []
    for path in all_paths:
        if not path.is_relative_to(ROOT) or not path.is_file():
            raise ValueError('Missing reconstruction dependency: ' + str(path))
        name = path.relative_to(ROOT).as_posix()
        owned = path.is_relative_to(H) or path.is_relative_to(PUBLIC) or path == authority_path
        if not owned and hashlib.sha256(run('show', head + ':' + name)).hexdigest() != sha(path):
            raise ValueError('Existing foreign dependency changed: ' + name)
        inventory.append({'path': name, 'sha256': sha(path), 'bytes': path.stat().st_size,
                          'owned': owned, 'ancestor_HEAD_bytes_verified': not owned})
    audit = H / 'out/final_packaging_audit.json'
    audit.write_text(json.dumps({'schema': 'hoplite_r37_selected_packaging/1', 'head': head,
        'scope': 'Exact D, compact publication, current proofs and already committed ancestor dependencies. Exploratory scenes, all other media and foreign work remain local.',
        'files': inventory, 'author_approved': False, 'installed': False}, indent=2) + '\n', encoding='utf-8')
    owned_paths = [path for path in all_paths if path.is_relative_to(H) or path.is_relative_to(PUBLIC) or path == authority_path]
    owned_paths.append(audit)
    run('add', '-f', '--', *[path.relative_to(ROOT).as_posix() for path in owned_paths], env=env)
    shared = {}
    base = json.loads(run('show', head + ':PROJECT_WORK_ITEMS.json'))
    now = json.loads((ROOT / 'PROJECT_WORK_ITEMS.json').read_bytes())
    for identifier, fields in (('U-HOP', ('current_parts',)), ('U-HOP-02', ('evidence', 'status'))):
        src = next(row for row in rows(now) if row.get('id') == identifier)
        dst = next(row for row in rows(base) if row.get('id') == identifier)
        for field in fields:
            dst[field] = src[field]
    shared['PROJECT_WORK_ITEMS.json'] = (json.dumps(base, indent=2) + '\n').encode()
    for name in ('ISSUES.md', 'WORK_LOG.md', 'DESIGN.md'):
        old = run('show', head + ':' + name).decode('utf-8', errors='surrogateescape')
        current = (ROOT / name).read_bytes().decode('utf-8', errors='surrogateescape')
        if name == 'ISSUES.md':
            for marker in ('| U-HOP |', '| U-HOP-02 -'):
                old_line = next(line for line in old.splitlines() if line.startswith(marker))
                new_line = next(line for line in current.splitlines() if line.startswith(marker))
                old = old.replace(old_line, new_line, 1)
        else:
            prefix = '2026-10-08 Sol Hoplite R37' if name == 'WORK_LOG.md' else '2026-10-08 Hoplite R37 confirmed:'
            for line in current.splitlines():
                if line.startswith(prefix) and line not in old:
                    old = old.rstrip() + '\n\n' + line + '\n'
        shared[name] = old.encode('utf-8', errors='surrogateescape')
    if run('diff', '--cached', '--name-only', '--', *shared).strip():
        raise ValueError('Foreign staged shared tracking preserved; cannot absorb it')
    for name, data in shared.items():
        blob = run('hash-object', '-w', '--stdin', data=data).decode().strip()
        run('update-index', '--add', '--cacheinfo', '100644,' + blob + ',' + name, env=env)
    changed = run('diff', '--cached', '--name-only', head, env=env).decode().splitlines()
    own_single = {'art/hoplite/actions/DIG_CURRENT.json', *shared}
    public_prefix = PUBLIC.relative_to(ROOT).as_posix() + '/'
    if any(name not in own_single and not name.startswith((PREFIX, public_prefix)) for name in changed):
        raise ValueError('Private commit includes foreign paths')
    run('-c', 'core.whitespace=blank-at-eol,space-before-tab,cr-at-eol,-blank-at-eof',
        'diff', '--cached', '--check', head, env=env)
    tree = run('write-tree', env=env).decode().strip()
    message = b'art(hoplite): drive shovel entry with fixed-grip arms\n\nR37 D complete native review; original grasps and physical caps preserved. Equipment contacts and author review remain open.\n\nAgent: Sol (ChatGPT Codex)\n'
    commit = run('commit-tree', tree, '-p', head, data=message).decode().strip()
    if sha(index) != index_sha or run('rev-parse', 'HEAD').decode().strip() != head:
        raise ValueError('Shared HEAD/index moved; recoverable private commit ' + commit)
    run('update-ref', 'HEAD', commit, head)
    entries = {line.split('\t', 1)[1]: line for line in run('ls-files', '--stage', env=env).decode().splitlines()}
    run('update-index', '--index-info', data=''.join(entries[path] + '\n' for path in changed).encode())
    after = run('ls-files', '--stage').decode().splitlines()
    foreign = lambda lines: {line for line in lines if line.split('\t', 1)[1] not in changed}
    if foreign(before) != foreign(after):
        raise ValueError('Foreign staging verification failed')
    result = {'commit': commit, 'parent': head, 'owned_paths': changed,
              'unrelated_staging_preserved': True, 'author_approved': False, 'installed': False}
    (H / 'out/scoped_commit_receipt.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    private.unlink()
    print(json.dumps({'commit': commit, 'owned_path_count': len(changed), 'unrelated_staging_preserved': True}))


if __name__ == '__main__':
    main()
