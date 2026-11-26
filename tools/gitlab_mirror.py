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


APPEND_BLOB_LIMIT = 100 * 1024 * 1024


class IncrementalMirror:
    """Append committed metadata to a verified prefix; never convert or copy LFS.

    The destination is a fresh bare store with explicit alternates. Existing
    converted objects, tags, payloads and source/index/working state are inputs.
    New trees replay native first-parent changes over the converted parent;
    changing attribute policy or requiring an unheld payload refuses this mode.
    Only a complete, checked result receives refs and a publishable plan.
    """
    def __init__(self, work, baseline):
        self.source, self.work, self.baseline = ROOT.resolve(), work.resolve(), baseline.resolve()
        self.mirror, self.base = self.work / 'mirror.git', self.baseline / 'mirror.git'
        self.env = ENV | {'GIT_OPTIONAL_LOCKS': '0', 'GIT_ATTR_NOSYSTEM': '1'}
        for key in ('GIT_COMMON_DIR', 'GIT_OBJECT_DIRECTORY', 'GIT_ALTERNATE_OBJECT_DIRECTORIES',
                    'GIT_NAMESPACE', 'GIT_SHALLOW_FILE', 'GIT_REPLACE_REF_BASE'):
            self.env.pop(key, None)
        self.index_env = {'GIT_INDEX_FILE': str(self.work / 'append.index')}
        self.blobs, self.tags = {}, {}

    @staticmethod
    def need(ok, message):
        if not ok:
            raise RuntimeError(message)

    def run(self, repo, *args, data=None, extra_env=None, accept=(0,), timeout=30):
        result = subprocess.run(
            ['git', '--no-optional-locks', '--no-replace-objects', '--no-lazy-fetch', '-C', str(repo), *args],
            input=data, stdin=None if data is not None else subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=self.env | (extra_env or {}),
            timeout=timeout, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        self.need(len(result.stdout) + len(result.stderr) <= 16 * 1024**2, 'Append metadata output exceeds16MiB')
        self.need(result.returncode in accept, 'Append Git refused: ' + args[0])
        return result.stdout

    def get_refs(self, repo):
        rows = self.run(repo, 'for-each-ref', '--format=%(refname) %(objectname)',
                        'refs/heads', 'refs/tags').decode().splitlines()
        return dict(row.split() for row in rows)

    def commits(self, values):
        rows = self.run(self.source, 'rev-list', '--topo-order', '--reverse', *values).decode().splitlines()
        self.need(len(rows) <= 100000 and len(rows) == len(set(rows)), 'Append commit closure cap/duplicates')
        return rows

    def object_ids(self, repo, values, *, timeout=30):
        rows = self.run(repo, 'rev-list', '--objects', *values, timeout=timeout).splitlines()
        result = {row.split(b' ', 1)[0].decode() for row in rows}
        self.need(len(result) <= 100000, 'Append object inventory exceeds100000')
        return result

    def metadata(self, repo, ids):
        if not ids:
            return {}
        raw = self.run(repo, 'cat-file', '--batch-check=%(objectname) %(objecttype) %(objectsize)',
                       data=('\n'.join(sorted(ids)) + '\n').encode())
        rows = [line.split() for line in raw.decode().splitlines()]
        self.need(len(rows) == len(ids) and all(len(row) == 3 for row in rows), 'Missing append object')
        return {oid: (kind, int(size)) for oid, kind, size in rows}

    def batch(self, repo, ids, kind):
        result = {}
        ids = list(dict.fromkeys(ids))
        for offset in range(0, len(ids), 256):
            raw = self.run(repo, 'cat-file', '--batch', data=('\n'.join(ids[offset:offset+256]) + '\n').encode())
            at = 0
            while at < len(raw):
                end = raw.index(b'\n', at)
                oid, actual, size = raw[at:end].split()
                size = int(size)
                self.need(actual.decode() == kind and size <= 2 * 1024**2, 'Wrong/oversize append metadata')
                value = raw[end+1:end+1+size]
                self.need(len(value) == size and raw[end+1+size:end+2+size] == b'\n', 'Truncated append object')
                self.need(hashlib.sha1(kind.encode() + b' ' + str(size).encode() + b'\0' + value).hexdigest() == oid.decode(),
                          'Append metadata object hash differs')
                result[oid.decode()] = value
                at = end + 2 + size
        self.need(set(result) == set(ids), 'Incomplete append metadata')
        return result

    @staticmethod
    def parts(raw):
        header, sep, message = raw.partition(b'\n\n')
        lines = header.split(b'\n')
        if not sep or not lines[0].startswith(b'tree '):
            raise RuntimeError('Malformed append commit')
        return lines[0][5:].decode(), [row[7:].decode() for row in lines if row.startswith(b'parent ')]

    @staticmethod
    def file_digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None

    def changes(self, parent, commit):
        raw = self.run(self.source, 'diff-tree', '--no-commit-id', '--raw', '-r', '-z', '--no-renames', parent, commit)
        fields = raw.split(b'\0')
        self.need(fields[-1] == b'' and (len(fields)-1) % 2 == 0, 'Malformed append tree diff')
        result = []
        for at in range(0, len(fields)-1, 2):
            modes = fields[at].split()
            path = fields[at+1]
            self.need(len(modes) == 5 and modes[0].startswith(b':') and modes[4] in (b'A', b'D', b'M', b'T'),
                      'Unsupported append diff')
            self.need(path.rsplit(b'/', 1)[-1] not in (b'.gitattributes', b'.lfsconfig'),
                      'Append refuses changed attribute/LFS policy')
            result.append((modes[1], modes[3].decode(), path))
        return result

    def preflight(self):
        self.need(self.work.is_relative_to(self.source / '_work') and not self.work.exists(),
                  'Fresh ignored append destination required')
        self.need(self.baseline.is_relative_to(self.source / '_work') and not self.work.is_relative_to(self.baseline),
                  'Append must preserve the separate baseline store')
        self.old = json.loads((self.baseline / 'plan.json').read_bytes())
        self.need(self.old['project'] == PROJECT and set(self.old['source_refs']) == set(self.old['converted_refs']),
                  'Wrong/incomplete append baseline')
        for repo in (self.source, self.base):
            self.need(self.run(repo, 'rev-parse', '--is-shallow-repository').strip() == b'false', 'Shallow append input')
            self.need(not self.run(repo, 'for-each-ref', 'refs/replace').strip(), 'Replacement refs refuse append')
            self.need(not self.run(repo, 'config', '--get-regexp', r'^(extensions\.partialclone|remote\..*\.promisor)$',
                                   accept=(0, 1)).strip(), 'Promisor/partial append input')
            graft = Path(self.run(repo, 'rev-parse', '--git-path', 'info/grafts').decode().strip())
            graft = graft if graft.is_absolute() else repo / graft
            self.need(not graft.exists(), 'Grafts refuse append')
        self.source_before, self.base_before = self.get_refs(self.source), self.get_refs(self.base)
        expected = self.old['converted_refs'] | {'refs/heads/mirror-provenance': self.old['provenance_commit']}
        self.need(self.base_before == expected, 'Baseline refs no longer match its plan')
        self.need('refs/heads/main' in self.source_before and set(self.old['source_refs']) <= set(self.source_before),
                  'Append lost captured refs/main')
        self.need('refs/heads/mirror-provenance' not in self.source_before, 'Reserved provenance ref in native source')
        for ref, oid in self.old['source_refs'].items():
            if ref.startswith('refs/tags/'):
                self.need(self.source_before[ref] == oid, 'Existing native tag changed')
            else:
                self.run(self.source, 'merge-base', '--is-ancestor', oid, self.source_before[ref])
        first_parent = self.run(self.source, 'rev-list', '--first-parent',
                                self.source_before['refs/heads/main']).decode().splitlines()
        self.need(self.old['source_refs']['refs/heads/main'] in first_parent, 'Append main lost first-parent prefix')
        names = ('manifest.json', 'commit-map.csv', 'original-object-ids.txt',
                 'original-objects.pack', 'restore_gitlab_history.py')
        tree = self.run(self.base, 'ls-tree', '-r', '-z', self.old['provenance_commit'], '.gitlab-mirror')
        entries = {}
        for row in tree.split(b'\0'):
            if row:
                header, path = row.split(b'\t', 1)
                mode, kind, oid = header.split()
                self.need(mode == b'100644' and kind == b'blob', 'Unexpected baseline provenance entry')
                entries[path.decode()] = oid.decode()
        self.need(set(entries) == {'.gitlab-mirror/' + name for name in names}, 'Baseline recovery files differ')
        self.base_files = {}
        for name in names:
            path = self.baseline / 'provenance' / name
            self.need(path.is_file() and not path.is_symlink() and path.stat().st_size < 100 * 1024**2,
                      'Bounded regular baseline recovery file required')
            raw = path.read_bytes()
            self.need(hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
                      == entries['.gitlab-mirror/' + name], 'Baseline provenance bytes changed')
            self.base_files[path] = self.file_digest(path)
        native_manifest = dict(self.old)
        native_manifest.pop('provenance_commit')
        self.need(json.loads((self.baseline / 'provenance/manifest.json').read_bytes()) == native_manifest,
                  'Baseline manifest and plan differ')
        self.need(self.file_digest(self.baseline / 'provenance/original-objects.pack')
                  == self.old['original_objects_pack_sha256'], 'Baseline recovery pack hash differs')
        self.need((self.baseline / 'commit-map.csv').read_bytes()
                  == (self.baseline / 'provenance/commit-map.csv').read_bytes(), 'Baseline maps differ')
        for path in (self.baseline / 'plan.json', self.baseline / 'commit-map.csv',
                     self.base / 'config', self.base / 'objects/info/alternates'):
            self.base_files[path] = self.file_digest(path)
        old_order = self.commits(self.old['source_refs'].values())
        self.old_map_bytes = (self.baseline / 'commit-map.csv').read_bytes()
        csv = [line.split(',') for line in self.old_map_bytes.decode().splitlines()]
        self.need(all(len(row) == 2 and all(len(oid) == 40 and set(oid) <= set('0123456789abcdef') for oid in row)
                      for row in csv) and len(csv) == len(dict(csv)), 'Malformed baseline commit map')
        mapping = dict(csv)
        self.need(set(mapping) <= set(old_order), 'Baseline map exceeds captured history')
        self.mapping = {oid: mapping.get(oid, oid) for oid in old_order}
        original = self.batch(self.source, old_order, 'commit')
        converted = self.batch(self.base, self.mapping.values(), 'commit')
        for oid in old_order:
            self.need(self.parts(converted[self.mapping[oid]])[1] ==
                      [self.mapping[parent] for parent in self.parts(original[oid])[1]], 'Baseline parent map differs')
        for ref, oid in self.old['source_refs'].items():
            if ref.startswith('refs/heads/'):
                self.need(self.mapping[oid] == self.old['converted_refs'][ref], 'Baseline head mapping differs')
            elif oid in self.mapping:
                self.need(self.mapping[oid] == self.old['converted_refs'][ref], 'Baseline lightweight tag mapping differs')
            else:
                previous = self.tags.setdefault(oid, self.old['converted_refs'][ref])
                self.need(previous == self.old['converted_refs'][ref], 'Baseline annotated tag mapping conflicts')
        order = self.commits(self.source_before.values())
        self.new_order = [oid for oid in order if oid not in self.mapping]
        self.need(len(self.new_order) <= 1000 and self.source_before != self.old['source_refs']
                  and set(old_order) <= set(order), 'Finite nonempty append required')
        self.new_raw = self.batch(self.source, self.new_order, 'commit')
        self.diffs = {}
        for oid in self.new_order:
            parents = self.parts(self.new_raw[oid])[1]
            self.need(parents and all(parent in set(order) for parent in parents), 'Unrelated root/missing append parent')
            self.diffs[oid] = self.changes(parents[0], oid)
        old_inventory = set((self.baseline / 'provenance/original-object-ids.txt').read_text().splitlines())
        self.need(len(old_inventory) == self.old['original_object_count']
                  and old_inventory == self.object_ids(self.source, self.old['source_refs'].values()),
                  'Baseline original inventory differs')
        index = Path(self.run(self.source, 'rev-parse', '--git-path', 'index').decode().strip())
        self.source_index = index if index.is_absolute() else self.source / index
        self.index_before = self.file_digest(self.source_index)
        self.old_inventory = old_inventory
        self.pointers, self.large = {}, {}
        for item in self.old['lfs_objects']:
            raw = ('version https://git-lfs.github.com/spec/v1\noid sha256:' + item['oid'] +
                   '\nsize ' + str(item['size']) + '\n').encode()
            self.pointers[hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()] = item
        for item in self.old['restored_lfs_blobs']:
            match = [oid for oid, value in self.pointers.items()
                     if value['oid'] == item['lfs_oid'] and value['size'] == item['size']]
            self.need(len(match) == 1, 'Baseline large-blob mapping lacks held payload')
            self.large[item['original_git_oid']] = match[0]
        self.need(set(self.large) <= old_inventory, 'Baseline large-blob mapping exceeds original inventory')
        restored = self.metadata(self.source, self.large)
        self.need(all(restored[item['original_git_oid']] == ('blob', item['size'])
                      for item in self.old['restored_lfs_blobs']), 'Baseline original large-blob metadata differs')
        self.need(all(kind == 'blob' for kind, size in self.metadata(self.base, set(self.large.values())).values()),
                  'Baseline pointer object missing')
        configured = self.run(self.base, 'config', '--path', '--get', 'lfs.storage', accept=(0, 1)).decode().strip()
        self.storage = Path(configured) if configured else self.base / 'lfs'
        if not self.storage.is_absolute():
            self.storage = self.base / self.storage
        self.storage = self.storage.resolve()
        self.payloads = {}
        for item in self.old['lfs_objects']:
            path = self.storage / 'objects' / item['oid'][:2] / item['oid'][2:4] / item['oid']
            self.need(path.is_file() and path.stat().st_size == item['size'], 'Held LFS payload missing/wrong size')
            self.payloads[path] = item['size']

    def admit_blob(self, oid):
        if oid in self.large:
            return self.large[oid]
        if oid in self.pointers:
            return oid
        if oid not in self.blobs:
            kind, size = self.metadata(self.source, [oid])[oid]
            self.need(kind == 'blob' and size < APPEND_BLOB_LIMIT, 'New large blob requires separate LFS preparation')
            if size <= 1024:
                raw = self.batch(self.source, [oid], 'blob')[oid]
                self.need(not raw.startswith(b'version https://git-lfs.github.com/spec/v1'),
                          'New/unheld LFS pointer requires separate payload preparation')
            self.blobs[oid] = oid
        return self.blobs[oid]

    def audit_attributes(self, commit, changed):
        raw = self.run(self.mirror, 'ls-tree', '-r', '-z', commit)
        pointer_paths = set()
        for row in raw.split(b'\0'):
            if row:
                header, path = row.split(b'\t', 1)
                mode, kind, oid = header.split()
                if kind == b'blob' and oid.decode() in self.pointers:
                    pointer_paths.add(path)
        raw_paths = {path for mode, oid, path in changed if mode in (b'100644', b'100755')
                     and self.large.get(oid, oid) not in self.pointers}
        paths = sorted(pointer_paths | raw_paths)
        if not paths:
            return
        values = self.run(self.mirror, '-c', 'core.attributesFile=' + str(self.work / 'empty-attributes'),
                          'check-attr', '--source=' + commit, '-z', '--stdin', 'filter', 'diff', 'merge', 'text',
                          data=b'\0'.join(paths) + b'\0').split(b'\0')
        self.need(values[-1] == b'' and len(values)-1 == len(paths)*12, 'Attribute readback incomplete')
        results = {}
        for at in range(0, len(values)-1, 3):
            results.setdefault(values[at], {})[values[at+1]] = values[at+2]
        for path in pointer_paths:
            self.need(results[path] == {b'filter': b'lfs', b'diff': b'lfs', b'merge': b'lfs', b'text': b'unset'},
                      'Append strands a held LFS pointer')
        self.need(all(results[path][b'filter'] != b'lfs' for path in raw_paths),
                  'Append changes an LFS-filtered path to unheld raw bytes')

    def project(self, oid):
        raw = self.new_raw[oid]
        tree, parents = self.parts(raw)
        self.need(all(parent in self.mapping for parent in parents), 'Append parent is not mapped')
        self.run(self.mirror, 'read-tree', self.mapping[parents[0]], extra_env=self.index_env)
        removals, additions = [], []
        for mode, blob, path in self.diffs[oid]:
            if mode == b'000000':
                removals.append(b'0 ' + b'0'*40 + b'\t' + path + b'\0')
            else:
                self.need(mode in (b'100644', b'100755', b'120000', b'160000'), 'Unsupported append file mode')
                self.need(mode != b'120000' or blob not in self.large and blob not in self.pointers,
                          'LFS translation of a symbolic link is unsupported')
                translated = blob if mode == b'160000' else self.admit_blob(blob)
                additions.append(mode + b' ' + translated.encode() + b'\t' + path + b'\0')
        # A directory/file replacement must remove old children before adding
        # their parent path (and vice versa); raw diff ordering is not that API.
        updates = removals + additions
        if updates:
            self.run(self.mirror, 'update-index', '-z', '--index-info', data=b''.join(updates), extra_env=self.index_env)
        target_tree = self.run(self.mirror, 'write-tree', extra_env=self.index_env).decode().strip()
        header, sep, message = raw.partition(b'\n\n')
        remaining = iter(self.mapping[parent] for parent in parents)
        lines = [b'tree ' + target_tree.encode() if line.startswith(b'tree ') else
                 b'parent ' + next(remaining).encode() if line.startswith(b'parent ') else line
                 for line in header.split(b'\n')]
        rewritten = b'\n'.join(lines) + sep + message
        self.need(rewritten == raw or not any(line.startswith((b'gpgsig ', b'gpgsig-sha256 ', b'mergetag '))
                                             for line in header.split(b'\n')),
                  'Append cannot rewrite authenticated commit/mergetag metadata')
        target = self.run(self.mirror, 'hash-object', '-w', '-t', 'commit', '--stdin', data=rewritten).decode().strip()
        self.mapping[oid] = target
        self.audit_attributes(target, self.diffs[oid])

    def tag(self, oid, depth=0):
        if oid in self.mapping:
            return self.mapping[oid]
        if oid in self.tags:
            return self.tags[oid]
        self.need(depth < 16, 'Annotated tag depth exceeds16')
        raw = self.batch(self.source, [oid], 'tag')[oid]
        header, sep, body = raw.partition(b'\n\n')
        lines = header.split(b'\n')
        self.need(sep and lines[0].startswith(b'object ') and len(lines) > 1
                  and lines[1] in (b'type commit', b'type tag'), 'Only commit-target annotated tags can be appended')
        target = self.tag(lines[0][7:].decode(), depth+1)
        changed = b'object ' + target.encode() + b'\n' + b'\n'.join(lines[1:]) + sep + body
        self.need(changed == raw or not any(marker in body for marker in
                  (b'-----BEGIN PGP SIGNATURE-----', b'-----BEGIN SSH SIGNATURE-----',
                   b'-----BEGIN SIGNED MESSAGE-----', b'-----BEGIN CMS-----')),
                  'Append cannot rewrite a signed tag')
        self.tags[oid] = self.run(self.mirror, 'hash-object', '-w', '-t', 'tag', '--stdin', data=changed).decode().strip()
        return self.tags[oid]

    def bookend(self):
        self.need(self.get_refs(self.source) == self.source_before and self.get_refs(self.base) == self.base_before,
                  'Source/baseline refs changed during append')
        self.need(self.file_digest(self.source_index) == self.index_before, 'Source index changed during append')
        self.need(all(self.file_digest(path) == before for path, before in self.base_files.items()),
                  'Baseline recovery/configuration changed during append')
        self.need(all(path.is_file() and path.stat().st_size == size for path, size in self.payloads.items()),
                  'Held LFS payload metadata changed during append')

    def execute(self):
        self.preflight()
        self.work.mkdir()
        (self.work / 'empty-template').mkdir()
        (self.work / 'empty-hooks').mkdir()
        (self.work / 'empty-attributes').write_bytes(b'')
        self.run(self.source, 'init', '--bare', '--template=' + str(self.work / 'empty-template'), str(self.mirror))
        common = Path(self.run(self.source, 'rev-parse', '--git-common-dir').decode().strip())
        common = common if common.is_absolute() else self.source / common
        stores = [(self.base / 'objects').resolve(), (common / 'objects').resolve()]
        self.need(all(path.is_dir() for path in stores), 'Append dependency store missing')
        (self.mirror / 'objects/info/alternates').write_bytes(
            ('\n'.join(str(path).replace('\\', '/') for path in stores) + '\n').encode())
        self.run(self.mirror, 'config', '--local', 'core.hooksPath', str(self.work / 'empty-hooks'))
        self.run(self.mirror, 'config', '--local', 'remote.gitlab.url', URL)
        self.run(self.mirror, 'config', '--local', 'lfs.storage', str(self.storage))
        for oid in self.new_order:
            self.project(oid)
        converted = {}
        for ref, oid in self.source_before.items():
            converted[ref] = (self.old['converted_refs'][ref] if ref in self.old['source_refs'] and ref.startswith('refs/tags/')
                              else self.tag(oid) if ref.startswith('refs/tags/') else self.mapping[oid])
        for ref, previous in self.old['converted_refs'].items():
            if ref.startswith('refs/heads/'):
                self.run(self.mirror, 'merge-base', '--is-ancestor', previous, converted[ref])
            else:
                self.need(converted[ref] == previous, 'Existing converted tag changed')
        original_ids = self.object_ids(self.source, self.source_before.values())
        self.need(self.old_inventory <= original_ids, 'Append lost original history')
        converted_ids = self.object_ids(self.mirror, converted.values(), timeout=60)
        metadata = self.metadata(self.mirror, converted_ids)
        self.need(not any(kind == 'blob' and size >= 100 * 1024**2 and oid not in self.pointers
                          for oid, (kind, size) in metadata.items()), 'Converted append contains an oversized raw blob')
        recovery_ids = original_ids - converted_ids - set(self.large)
        provenance = self.work / 'provenance'
        provenance.mkdir()
        pack = provenance / 'original-objects.pack'
        with pack.open('xb') as stream:
            subprocess.run(['git', '--no-replace-objects', '--no-lazy-fetch', '-C', str(self.mirror),
                            'pack-objects', '--stdout', '--delta-base-offset', '--threads=1', '--window-memory=32m'],
                           input=b''.join(oid.encode() + b'\n' for oid in sorted(recovery_ids)), stdout=stream,
                           stderr=subprocess.PIPE, env=self.env, check=True, timeout=60,
                           creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        self.need(pack.stat().st_size < 100 * 1024**2, 'Append recovery pack exceeds GitLab file limit')
        (provenance / 'original-object-ids.txt').write_bytes(('\n'.join(sorted(original_ids)) + '\n').encode())
        mapping = self.old_map_bytes
        if mapping and not mapping.endswith(b'\n'):
            mapping += b'\n'
        mapping += ''.join(oid + ',' + self.mapping[oid] + '\n'
                           for oid in self.new_order if oid != self.mapping[oid]).encode()
        (self.work / 'commit-map.csv').write_bytes(mapping)
        (provenance / 'commit-map.csv').write_bytes(mapping)
        (provenance / 'restore_gitlab_history.py').write_bytes((self.baseline / 'provenance/restore_gitlab_history.py').read_bytes())
        save(self.work / 'source-refs.json', self.source_before)
        document = dict(self.old)
        document.pop('provenance_commit')
        document.update(prepared_at_utc=stamp(), source_refs=self.source_before, converted_refs=converted,
                        source_commit_count=int(self.run(self.source, 'rev-list', '--count', self.source_before['refs/heads/main'])),
                        original_object_count=len(original_ids), original_objects_pack_sha256=self.file_digest(pack),
                        regular_blob_bytes=sum(size for kind, size in metadata.values() if kind == 'blob'))
        document['incremental_append'] = dict(baseline_provenance=self.old['provenance_commit'],
            baseline_source_refs=self.old['source_refs'], retained_commits=len(self.mapping)-len(self.new_order),
            appended_commits=len(self.new_order), lfs_conversion=False, lfs_payload_copies=0,
            lfs_payload_rehashed=False, source_index_unchanged=True, attribute_policy_unchanged=True)
        save(provenance / 'manifest.json', document)
        index_env = {'GIT_INDEX_FILE': str(self.work / 'provenance.index')}
        self.run(self.mirror, 'read-tree', '--empty', extra_env=index_env)
        for file in sorted(provenance.iterdir()):
            oid = self.run(self.mirror, 'hash-object', '-w', '--no-filters', str(file)).decode().strip()
            self.run(self.mirror, 'update-index', '--add', '--cacheinfo',
                     '100644,' + oid + ',.gitlab-mirror/' + file.name, extra_env=index_env)
        tree = self.run(self.mirror, 'write-tree', extra_env=index_env).decode().strip()
        identity = {'GIT_AUTHOR_NAME': 'Byzantine source mirror', 'GIT_COMMITTER_NAME': 'Byzantine source mirror',
                    'GIT_AUTHOR_EMAIL': 'mirror@localhost', 'GIT_COMMITTER_EMAIL': 'mirror@localhost'}
        document['provenance_commit'] = self.run(self.mirror, 'commit-tree', tree, '-p', self.old['provenance_commit'],
            data=b'Append committed source metadata without changing the converted prefix\n\nAgent: Sol (ChatGPT Codex)\n',
            extra_env=identity).decode().strip()
        all_refs = converted | {'refs/heads/mirror-provenance': document['provenance_commit']}
        self.bookend()
        transaction = 'start\n' + ''.join('create ' + ref + ' ' + oid + '\n' for ref, oid in sorted(all_refs.items())) + 'prepare\ncommit\n'
        self.run(self.mirror, 'update-ref', '--stdin', data=transaction.encode())
        self.run(self.mirror, 'symbolic-ref', 'HEAD', 'refs/heads/main')
        self.need(self.get_refs(self.mirror) == all_refs, 'Append ref transaction readback differs')
        self.bookend()
        save(self.work / 'plan.json', document)
        log('appended committed metadata', native_head=self.source_before['refs/heads/main'],
            converted_head=converted['refs/heads/main'], new_commits=len(self.new_order), lfs_payload_copies=0)
        return document


def append(work, baseline):
    return IncrementalMirror(work, baseline).execute()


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
    modes.add_argument('--append', type=Path)
    modes.add_argument('--adopt-prepared', type=Path)
    modes.add_argument('--publish', type=Path)
    modes.add_argument('--verify', type=Path)
    modes.add_argument('--verify-content', type=Path)
    parser.add_argument('--baseline', type=Path)
    args = parser.parse_args()
    if args.append:
        if args.baseline is None:
            parser.error('--append requires --baseline pointing to the verified prepared prefix')
        append(args.append, args.baseline)
    elif args.baseline is not None:
        parser.error('--baseline is only valid with --append')
    elif args.prepare or args.adopt_prepared:
        prepare(args.prepare or args.adopt_prepared, adopt=bool(args.adopt_prepared))
    elif args.publish:
        publish(args.publish)
    elif args.verify_content:
        verify_content(args.verify_content)
    else:
        verify(args.verify)
