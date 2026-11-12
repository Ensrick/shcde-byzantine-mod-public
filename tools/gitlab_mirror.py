"""Prepare/publish a private LFS mirror without rewriting the shared source repo.

Only committed heads/tags are mirrored. Native object metadata plus LFS blob
mapping makes the original commit IDs recoverable in a separate clone.
Publishing uses ordinary fast-forward pushes, never force or --mirror deletion.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
PROJECT = 'ensrick7/shcde-byzantine-mod'
URL = 'https://gitlab.com/' + PROJECT + '.git'
ENV = os.environ.copy()
ENV.update({'GIT_TERMINAL_PROMPT': '0', 'GCM_INTERACTIVE': 'never', 'GIT_LFS_SKIP_SMUDGE': '1'})
for key in ('GIT_TRACE_CURL', 'GIT_CURL_VERBOSE', 'GIT_TRACE', 'GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE'):
    ENV.pop(key, None)


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def log(stage, **details):
    print(json.dumps({'at': stamp(), 'stage': stage, **details}), flush=True)


def git(repository, *args, **kwargs):
    return subprocess.check_output(['git', '-C', str(repository), *args], env=ENV, **kwargs)


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def refs(repository):
    rows = git(repository, 'for-each-ref', '--format=%(refname) %(objectname)',
               'refs/heads', 'refs/tags').decode().splitlines()
    return dict(row.split() for row in rows)


def objects(repository, revisions):
    rows = git(repository, 'rev-list', '--objects', *revisions).splitlines()
    return {row.split(b' ', 1)[0].decode() for row in rows}


def object_metadata(repository, ids):
    rows = git(repository, 'cat-file', '--batch-check=%(objectname) %(objecttype) %(objectsize)',
               input=('\n'.join(sorted(ids)) + '\n').encode()).decode().splitlines()
    return {oid: (kind, int(size)) for oid, kind, size in (row.split() for row in rows)}


def lfs_storage(repository):
    env = git(repository, 'lfs', 'env').decode()
    return Path(next(line.split('=', 1)[1] for line in env.splitlines() if line.startswith('LocalMediaDir=')))


def configure_credentials(mirror):
    git(mirror, 'config', '--local', '--replace-all', 'credential.https://gitlab.com.helper', '')
    git(mirror, 'config', '--add', 'credential.https://gitlab.com.helper', '!glab auth git-credential')
    git(mirror, 'config', 'remote.gitlab.url', URL)
    git(mirror, 'config', 'lfs.concurrenttransfers', '4')
    git(mirror, 'config', 'lfs.' + URL + '/info/lfs.locksverify', 'true')


def prepare(work, adopt=False):
    work = work.resolve()
    if not work.is_relative_to(ROOT / '_work'):
        raise RuntimeError('Mirror work directory must be inside this repository\'s ignored _work/.')
    mirror = work / 'mirror.git'
    map_file = work / 'commit-map.csv'
    state_file = work / 'source-refs.json'
    if not adopt:
        if mirror.exists():
            raise RuntimeError('Preparation directory already exists; use a fresh one.')
        work.mkdir(parents=True, exist_ok=True)
        source_refs = refs(ROOT)
        save(state_file, source_refs)
        git(ROOT, 'init', '--bare', str(mirror))
        common = Path(git(ROOT, 'rev-parse', '--git-common-dir').decode().strip())
        if not common.is_absolute():
            common = ROOT / common
        # Git treats CR as part of an alternate object-directory path on Windows.
        (mirror / 'objects/info/alternates').write_bytes(
            (str((common / 'objects').resolve()).replace('\\', '/') + '\n').encode('utf-8'))
        for ref, oid in source_refs.items():
            git(mirror, 'update-ref', ref, oid)
        git(mirror, 'symbolic-ref', 'HEAD', 'refs/heads/main')
        log('LFS migration starts', native_refs=len(source_refs))
        subprocess.run(['git', '-C', str(mirror), 'lfs', 'migrate', 'import', '--everything',
                        '--skip-fetch', '--above=104857599b', '--object-map=' + str(map_file)],
                       env=ENV, check=True)
    mapping = dict(line.split(',') for line in map_file.read_text().splitlines())
    converted_refs = refs(mirror)
    if adopt and not state_file.exists():
        raise RuntimeError('Adoption requires source-refs.json captured before migration; '
                           'native annotated tags cannot be inferred from peeled converted refs.')
    source_refs = json.loads(state_file.read_text())
    for ref, old in source_refs.items():
        if git(mirror, 'cat-file', '-t', old).strip() == b'commit':
            if converted_refs[ref] != mapping.get(old, old):
                raise RuntimeError('Ref mapping differs from captured source.')
    configure_credentials(mirror)
    source_storage = lfs_storage(ROOT)
    mirror_storage = lfs_storage(mirror)
    # Existing native LFS objects are not copied by a shared Git clone.
    for file in source_storage.glob('*/*/*'):
        if not file.is_file() or len(file.name) != 64:
            continue
        destination = mirror_storage / file.name[:2] / file.name[2:4] / file.name
        if not destination.exists():
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(file, destination)
    source_ids = objects(mirror, list(source_refs.values()))
    converted_ids = objects(mirror, list(converted_refs.values()))
    meta = object_metadata(mirror, source_ids | converted_ids)
    oversized = [oid for oid in converted_ids if meta[oid][0] == 'blob' and meta[oid][1] >= 100 * 1024 * 1024]
    if oversized:
        raise RuntimeError('Converted history still has blobs above the GitLab limit.')
    missing = source_ids - converted_ids
    lfs_blobs = {}
    all_lfs = []
    for file in mirror_storage.glob('*/*/*'):
        if not file.is_file() or len(file.name) != 64:
            continue
        size = file.stat().st_size
        sha = hashlib.sha256()
        native = hashlib.sha1(f'blob {size}\0'.encode())
        with file.open('rb') as stream:
            while chunk := stream.read(1024 * 1024):
                sha.update(chunk)
                native.update(chunk)
        if sha.hexdigest() != file.name:
            raise RuntimeError('Cached LFS object hash mismatch.')
        all_lfs.append({'oid': file.name, 'size': size})
        if native.hexdigest() in missing:
            lfs_blobs[native.hexdigest()] = {'original_git_oid': native.hexdigest(),
                                            'lfs_oid': file.name, 'size': size}
    pack_ids = missing - set(lfs_blobs)
    if any(meta[oid][0] == 'blob' and meta[oid][1] >= 100 * 1024 * 1024 for oid in pack_ids):
        raise RuntimeError('Original large blob lacks a recoverable LFS object.')
    provenance = work / 'provenance'
    provenance.mkdir(exist_ok=True)
    pack = provenance / 'original-objects.pack'
    with pack.open('wb') as output:
        subprocess.run(['git', '-C', str(mirror), 'pack-objects', '--stdout'],
                       input=('\n'.join(sorted(pack_ids)) + '\n').encode(), stdout=output, env=ENV, check=True)
    if pack.stat().st_size >= 100 * 1024 * 1024:
        raise RuntimeError('Recovery metadata pack exceeds GitLab regular-file limit.')
    original_list = provenance / 'original-object-ids.txt'
    original_list.write_text('\n'.join(sorted(source_ids)) + '\n')
    shutil.copyfile(map_file, provenance / 'commit-map.csv')
    shutil.copyfile(ROOT / 'tools/restore_gitlab_history.py', provenance / 'restore_gitlab_history.py')
    document = {'schema': 'byzantine_gitlab_mirror/1', 'prepared_at_utc': stamp(), 'project': PROJECT,
                'source_refs': source_refs, 'converted_refs': converted_refs,
                'source_commit_count': int(git(mirror, 'rev-list', '--count', source_refs['refs/heads/main'])),
                'original_object_count': len(source_ids),
                'original_objects_pack_sha256': hashlib.file_digest(pack.open('rb'), 'sha256').hexdigest(),
                'restored_lfs_blobs': list(lfs_blobs.values()), 'lfs_objects': all_lfs,
                'regular_blob_bytes': sum(meta[oid][1] for oid in converted_ids if meta[oid][0] == 'blob')}
    save(provenance / 'manifest.json', document)
    save(work / 'plan.json', document)
    # Only owned generated recovery files go in the separate provenance branch.
    index_env = ENV | {'GIT_INDEX_FILE': str(work / 'provenance.index')}
    subprocess.run(['git', '-C', str(mirror), 'read-tree', '--empty'], env=index_env, check=True)
    for file in provenance.iterdir():
        oid = git(mirror, 'hash-object', '-w', '--no-filters', str(file)).decode().strip()
        subprocess.run(['git', '-C', str(mirror), 'update-index', '--add', '--cacheinfo',
                        f'100644,{oid},.gitlab-mirror/{file.name}'], env=index_env, check=True)
    tree = subprocess.check_output(['git', '-C', str(mirror), 'write-tree'], env=index_env).decode().strip()
    prior = git(mirror, 'ls-remote', 'gitlab', 'refs/heads/mirror-provenance').decode().split()
    parents = []
    if prior:
        git(mirror, 'fetch', '--no-tags', 'gitlab', 'refs/heads/mirror-provenance')
        parents = ['-p', prior[0]]
    commit_env = ENV | {'GIT_AUTHOR_NAME': 'Byzantine source mirror', 'GIT_COMMITTER_NAME': 'Byzantine source mirror',
                       'GIT_AUTHOR_EMAIL': 'mirror@localhost', 'GIT_COMMITTER_EMAIL': 'mirror@localhost'}
    provenance_commit = subprocess.check_output(['git', '-C', str(mirror), 'commit-tree', tree, *parents],
        env=commit_env, input=b'Preserve original source objects and LFS recovery map\n\nAgent: Sol (ChatGPT Codex)\n').decode().strip()
    git(mirror, 'update-ref', 'refs/heads/mirror-provenance', provenance_commit)
    document['provenance_commit'] = provenance_commit
    save(work / 'plan.json', document)
    log('prepared', source_head=source_refs['refs/heads/main'], mirror_head=converted_refs['refs/heads/main'],
        original_objects=len(source_ids), lfs_objects=len(all_lfs), lfs_bytes=sum(x['size'] for x in all_lfs))


def load(work):
    work = work.resolve()
    document = json.loads((work / 'plan.json').read_text())
    if document['project'] != PROJECT:
        raise RuntimeError('Wrong project in mirror plan.')
    return work, work / 'mirror.git', document


def preflight_publish_refs(mirror, document):
    """Refuse every intended ref conflict before uploading any LFS bytes.

    Preparation captured complete target histories. A remote branch tip absent
    from this object database cannot be their ancestor; do not fetch or mutate
    shallow/promisor configuration to turn an unknown object into permission.
    This is one remote snapshot, not a lock: ordinary non-force pushes still
    protect against a later concurrent change. Unrelated remote refs are untouched.
    """
    expected = dict(document['converted_refs'])
    provenance = 'refs/heads/mirror-provenance'
    if provenance in expected and expected[provenance] != document['provenance_commit']:
        raise RuntimeError('Captured source ref conflicts with mirror provenance.')
    expected[provenance] = document['provenance_commit']
    if 'refs/heads/main' not in expected:
        raise RuntimeError('Mirror publication requires a captured main branch.')
    for ref, oid in expected.items():
        if not ref.startswith(('refs/heads/', 'refs/tags/')):
            raise RuntimeError(f'Unexpected mirror ref: {ref}')
        git(mirror, 'check-ref-format', ref)
        kind = git(mirror, 'cat-file', '-t', oid).strip()
        if ref.startswith('refs/heads/') and kind != b'commit':
            raise RuntimeError(f'Branch target is not a commit: {ref}')

    rows = git(mirror, 'ls-remote', '--refs', 'gitlab', *sorted(expected)).decode().splitlines()
    remote = {}
    for row in rows:
        oid, ref = row.split()
        if ref not in expected or ref in remote:
            raise RuntimeError('Unexpected or duplicate ref in publication preflight.')
        remote[ref] = oid
    for ref, target in expected.items():
        previous = remote.get(ref)
        if previous is None or previous == target:
            continue
        if ref.startswith('refs/tags/'):
            # --refs returns the annotated tag object itself, not its peeled commit.
            raise RuntimeError(f'Remote tag would be rewritten: {ref}')
        try:
            git(mirror, 'cat-file', '-e', previous + '^{commit}', stderr=subprocess.DEVNULL)
        except subprocess.CalledProcessError as error:
            raise RuntimeError(f'Remote branch tip is absent from complete prepared history: {ref}') from error
        try:
            git(mirror, 'merge-base', '--is-ancestor', previous, target)
        except subprocess.CalledProcessError as error:
            raise RuntimeError(f'Remote branch would not fast-forward: {ref}') from error
    return expected, remote


def publish(work):
    work, mirror, document = load(work)
    data = json.loads(subprocess.check_output(['glab', 'api', 'projects/ensrick7%2Fshcde-byzantine-mod',
                                              '--hostname', 'gitlab.com', '--method', 'GET'], env=ENV))
    if data['visibility'] != 'private' or data['path_with_namespace'] != PROJECT or not data['lfs_enabled']:
        raise RuntimeError('Expected private LFS-enabled project was not found.')
    configure_credentials(mirror)
    expected, remote = preflight_publish_refs(mirror, document)
    subprocess.run(['git', '-C', str(mirror), 'lfs', 'push', '--all', 'gitlab'], env=ENV, check=True)
    log('LFS uploaded')
    head = expected['refs/heads/main']
    previous = remote.get('refs/heads/main')
    chain = git(mirror, 'rev-list', '--first-parent', '--reverse', head).decode().splitlines()
    ids = objects(mirror, [head])
    sizes = object_metadata(mirror, ids)

    def incremental_size(candidate):
        revisions = [candidate] + (['^' + previous] if previous else [])
        return sum(sizes[oid][1] for oid in objects(mirror, revisions))

    index = chain.index(previous) + 1 if previous in chain else 0
    while previous != head:
        low, high = index, len(chain) - 1
        best = index
        while low <= high:
            middle = (low + high) // 2
            if incremental_size(chain[middle]) <= 1536 * 1024 * 1024:
                best, low = middle, middle + 1
            else:
                high = middle - 1
        destination = chain[best]
        raw_bytes = incremental_size(destination)
        if raw_bytes >= 4 * 1024**3:
            raise RuntimeError('One source commit exceeds safe push chunk size.')
        log('push starts', milestone=destination, incremental_raw_bytes=raw_bytes)
        subprocess.run(['git', '-C', str(mirror), 'push', '--progress', 'gitlab', destination + ':refs/heads/main'], env=ENV, check=True)
        previous, index = destination, best + 1
        log('push milestone verified', head=previous)
    other = [f'{oid}:{ref}' for ref, oid in expected.items() if ref != 'refs/heads/main']
    subprocess.run(['git', '-C', str(mirror), 'push', '--progress', 'gitlab', *other], env=ENV, check=True)
    verify(work)


def verify(work):
    work, mirror, document = load(work)
    remote = dict((ref, oid) for oid, ref in (line.split() for line in git(mirror, 'ls-remote', 'gitlab').decode().splitlines()))
    expected = document['converted_refs'] | {'refs/heads/mirror-provenance': document['provenance_commit']}
    for ref, oid in expected.items():
        if remote.get(ref) != oid:
            raise RuntimeError(f'Remote ref mismatch: {ref}')
    log('remote refs verified', count=len(expected), native_source_head=document['source_refs']['refs/heads/main'])


def verify_content(work):
    """Read actual GitLab files and download LFS into a fresh verification cache."""
    work, mirror, document = load(work)
    verify(work)
    configure_credentials(mirror)

    def api(endpoint):
        return subprocess.check_output(['glab', 'api', endpoint, '--hostname', 'gitlab.com',
                                        '--method', 'GET'], env=ENV)

    project = json.loads(api('projects/' + quote(PROJECT, safe='')))
    if project['visibility'] != 'private' or not project['lfs_enabled']:
        raise RuntimeError('Remote project no longer satisfies the private LFS contract.')
    prefix = f"projects/{project['id']}/repository/files/"
    checks = []
    head = document['converted_refs']['refs/heads/main']
    for ref, paths in ((head, ['README.md', 'PROJECT_WORK_ITEMS.json']),
                       (document['provenance_commit'], ['.gitlab-mirror/' + x.name
                                                       for x in (work / 'provenance').iterdir()])):
        for path in paths:
            expected = git(mirror, 'show', ref + ':' + path)
            actual = api(prefix + quote(path, safe='') + '/raw?ref=' + ref)
            if actual != expected:
                raise RuntimeError('Remote file bytes differ: ' + path)
            checks.append({'path': path, 'ref': ref, 'sha256': hashlib.sha256(actual).hexdigest()})
    storage = work / 'remote-lfs-verification'
    if storage.exists():
        raise RuntimeError('Remote LFS verification cache already exists; preserve it and choose a fresh directory.')
    # This cache cannot reuse the prepared mirror's local LFS objects.
    subprocess.run(['git', '-C', str(mirror), '-c', 'lfs.storage=' + str(storage),
                    'lfs', 'fetch', '--all', 'gitlab'], env=ENV, check=True)
    for item in document['lfs_objects']:
        oid = item['oid']
        file = storage / 'objects' / oid[:2] / oid[2:4] / oid
        if not file.exists() or file.stat().st_size != item['size']:
            raise RuntimeError('Remote LFS object absent or wrong size: ' + oid)
        with file.open('rb') as stream:
            if hashlib.file_digest(stream, 'sha256').hexdigest() != oid:
                raise RuntimeError('Remote LFS object hash mismatch: ' + oid)
    receipt = {'schema': 'byzantine_gitlab_verification/1', 'verified_at_utc': stamp(),
               'project': PROJECT, 'project_id': project['id'], 'visibility': project['visibility'],
               'default_branch': project['default_branch'],
               'native_source_head': document['source_refs']['refs/heads/main'],
               'converted_head': head, 'source_refs': document['source_refs'],
               'converted_refs': document['converted_refs'], 'provenance_commit': document['provenance_commit'],
               'source_main_commits': document['source_commit_count'],
               'original_object_count': document['original_object_count'],
               'remote_file_checks': checks, 'remote_lfs_objects': document['lfs_objects'],
               'remote_lfs_bytes': sum(x['size'] for x in document['lfs_objects']),
               'remote_lfs_fresh_cache_sha256_check': 'PASS'}
    save(work / 'remote-verification.json', receipt)
    log('remote content verified', files=len(checks), lfs_objects=len(document['lfs_objects']),
        lfs_bytes=receipt['remote_lfs_bytes'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--prepare', type=Path)
    modes.add_argument('--adopt-prepared', type=Path)
    modes.add_argument('--publish', type=Path)
    modes.add_argument('--verify', type=Path)
    modes.add_argument('--verify-content', type=Path)
    args = parser.parse_args()
    if args.prepare or args.adopt_prepared:
        prepare(args.prepare or args.adopt_prepared, adopt=bool(args.adopt_prepared))
    elif args.publish:
        publish(args.publish)
    elif args.verify_content:
        verify_content(args.verify_content)
    else:
        verify(args.verify)
