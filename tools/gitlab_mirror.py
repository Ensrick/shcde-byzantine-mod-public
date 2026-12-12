"""Prepare/publish a private LFS mirror without rewriting the shared source repo.

Only committed heads/tags are mirrored. Native object metadata plus LFS blob
mapping makes the original commit IDs recoverable in a separate clone.
Publishing uses ordinary fast-forward pushes, never force or --mirror deletion.
One prepared mirror feeds both private hosts (GitLab and GitHub), so their
commit IDs are identical; --refresh appends once and publishes to each host.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
PROJECT = 'ensrick7/shcde-byzantine-mod'
URL = 'https://gitlab.com/' + PROJECT + '.git'
GITHUB_REPOSITORY = 'Ensrick/shcde-byzantine-mod'
# Push chunks are bounded by uncompressed object bytes, an upper bound of the
# pack size: below GitLab's 5 GiB request limit and GitHub's enforced 2 GB push.
PUSH_RAW_LIMIT = 1536 * 1024**2
HOSTS = {
    'gitlab': {'remote': 'gitlab', 'url': URL, 'credential': 'https://gitlab.com',
               'helper': '!glab auth git-credential'},
    'github': {'remote': 'github', 'url': 'https://github.com/' + GITHUB_REPOSITORY + '.git',
               'credential': 'https://github.com', 'helper': '!gh auth git-credential',
               # GitHub Free: 10 GiB LFS storage/bandwidth per month (account-wide);
               # 10 GB recommended maximum on-disk repository size (not enforced).
               'lfs_free_bytes': 10 * 1024**3, 'recommended_disk_bytes': 10 * 1000**3},
}
AGENT = 'Sol (ChatGPT Codex)'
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


def configure_remote(mirror, host='gitlab'):
    """Configure one host remote only inside the isolated prepared mirror."""
    spec = HOSTS[host]
    key = 'credential.' + spec['credential'] + '.helper'
    git(mirror, 'config', '--local', '--replace-all', key, '')
    git(mirror, 'config', '--add', key, spec['helper'])
    git(mirror, 'config', 'remote.' + spec['remote'] + '.url', spec['url'])
    git(mirror, 'config', 'lfs.concurrenttransfers', '4')
    git(mirror, 'config', 'lfs.' + spec['url'] + '/info/lfs.locksverify', 'true')
    # Packing reuses stored deltas; keep a push from competing with desktop work.
    git(mirror, 'config', 'pack.threads', '2')
    git(mirror, 'config', 'pack.windowMemory', '256m')


def configure_credentials(mirror):
    configure_remote(mirror, 'gitlab')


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


# GitHub refuses new commits that expose the account's private address (GH007, first seen
# 2026-12-12). Newly converted commits carry the account's no-reply address instead; commits
# already published keep theirs, and the original objects stay in the provenance pack.
NOREPLY = b'65567354+Ensrick@users.noreply.github.com'
PUBLIC_DOMAINS = (b'@users.noreply.github.com', b'@noreply.github.com', b'@anthropic.com', b'@localhost')


def public_identity(line):
    """Replace a personal author/committer address in one commit header line."""
    if not line.startswith((b'author ', b'committer ')):
        return line
    start, end = line.rfind(b'<'), line.rfind(b'>')
    if start < 0 or end < start or line[start + 1:end].endswith(PUBLIC_DOMAINS):
        return line
    return line[:start + 1] + NOREPLY + line[end:]


class IncrementalMirror:
    """Append committed metadata to a verified prefix; never convert or copy LFS.

    The destination is a fresh bare store with explicit alternates. Existing
    converted objects, tags, payloads and source/index/working state are inputs.
    New trees replay native first-parent changes over the converted parent;
    changing attribute policy or requiring an unheld payload refuses this mode.
    Only a complete, checked result receives refs and a publishable plan.
    """
    def __init__(self, work, baseline, source=None):
        # source: this repository, or a frozen ref-only snapshot of it under _work
        # (snapshot_source), so concurrent commits cannot change refs mid-append.
        self.root, self.work, self.baseline = ROOT.resolve(), work.resolve(), baseline.resolve()
        self.source = Path(source).resolve() if source else self.root
        self.mirror, self.base = self.work / 'mirror.git', self.baseline / 'mirror.git'
        self.env = ENV | {'GIT_OPTIONAL_LOCKS': '0', 'GIT_ATTR_NOSYSTEM': '1'}
        for key in ('GIT_COMMON_DIR', 'GIT_OBJECT_DIRECTORY', 'GIT_ALTERNATE_OBJECT_DIRECTORIES',
                    'GIT_NAMESPACE', 'GIT_SHALLOW_FILE', 'GIT_REPLACE_REF_BASE'):
            self.env.pop(key, None)
        self.index_env = {'GIT_INDEX_FILE': str(self.work / 'append.index')}
        self.blobs, self.tags, self.nested_attributes = {}, {}, {}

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
            name = path.rsplit(b'/', 1)[-1]
            # LFS migration generated only the root attributes; .lfsconfig and the
            # root file stay refused. A nested attributes file is replayed byte-exact
            # when it carries no LFS directive and the converted parent still holds
            # the native entry; the per-commit attribute audit then rechecks every
            # held pointer and changed raw path under the resulting tree.
            self.need(name != b'.lfsconfig' and path != b'.gitattributes',
                      'Append refuses changed attribute/LFS policy')
            if name == b'.gitattributes':
                self.need(modes[1] in (b'000000', b'100644', b'100755'), 'Unsupported nested attributes mode')
                if modes[1] != b'000000':
                    raw = self.batch(self.source, [modes[3].decode()], 'blob')[modes[3].decode()]
                    self.need(b'lfs' not in raw.lower(), 'Append refuses a nested LFS attribute policy')
                self.nested_attributes.setdefault(commit, []).append(path)
            result.append((modes[1], modes[3].decode(), path))
        return result

    def preflight(self):
        self.need(self.work.is_relative_to(self.root / '_work') and not self.work.exists(),
                  'Fresh ignored append destination required')
        self.need(self.baseline.is_relative_to(self.root / '_work') and not self.work.is_relative_to(self.baseline),
                  'Append must preserve the separate baseline store')
        self.need(self.source == self.root or (self.source.is_relative_to(self.root / '_work')
                                               and not self.source.is_relative_to(self.work)),
                  'Append source must be this repository or its frozen ref snapshot')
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
        for path in self.nested_attributes.get(oid, ()):
            native = self.run(self.source, 'ls-tree', '-z', parents[0], '--', path.decode())
            converted = self.run(self.mirror, 'ls-tree', '-z', self.mapping[parents[0]], '--', path.decode())
            self.need(native == converted, 'Converted parent diverges at a nested attributes path')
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
        lines = [public_identity(line) for line in lines]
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
        common = Path(self.run(self.root, 'rev-parse', '--git-common-dir').decode().strip())
        common = common if common.is_absolute() else self.root / common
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
            data=b'Append committed source metadata without changing the converted prefix\n\nAgent: ' + AGENT.encode() + b'\n',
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


def append(work, baseline, source=None):
    return IncrementalMirror(work, baseline, source).execute()


def native_objects():
    common = Path(git(ROOT, 'rev-parse', '--git-common-dir').decode().strip())
    common = common if common.is_absolute() else ROOT / common
    return (common / 'objects').resolve()


def snapshot_source(path):
    """Freeze this repository's committed heads/tags in a bare ref-only repository.

    Several sessions commit and stage here continuously. The snapshot borrows the
    native object store and only reads refs, so the shared checkout, index and
    refs are untouched; an append over it cannot see a mid-run ref change.
    """
    root, path = ROOT.resolve(), path.resolve()
    if not path.is_relative_to(root / '_work') or path.exists():
        raise RuntimeError('Fresh ignored snapshot directory required.')
    captured = refs(root)
    git(root, 'init', '--bare', '--quiet', str(path))
    (path / 'objects/info/alternates').write_bytes((str(native_objects()).replace('\\', '/') + '\n').encode())
    transaction = ('start\n' + ''.join(f'create {ref} {oid}\n' for ref, oid in sorted(captured.items()))
                   + 'prepare\ncommit\n')
    git(path, 'update-ref', '--stdin', input=transaction.encode())
    git(path, 'symbolic-ref', 'HEAD', 'refs/heads/main')
    if refs(path) != captured:
        raise RuntimeError('Snapshot ref readback differs from the captured source refs.')
    log('source refs frozen', snapshot=str(path), refs=len(captured), native_head=captured['refs/heads/main'])
    return path


def consolidate(work):
    """Make a prepared mirror depend only on the native store (plus its LFS storage).

    Each append borrows its baseline's objects through alternates, and Git stops
    following alternates nested deeper than five levels. Pack every converted
    object the native store lacks into this mirror, then link only the native
    store, after a complete readback; restore the old link on any failure.
    """
    work, mirror, document = load(work)
    expected = document['converted_refs'] | {'refs/heads/mirror-provenance': document['provenance_commit']}
    if refs(mirror) != expected:
        raise RuntimeError('Prepared mirror refs differ from its plan.')
    ids = objects(mirror, list(expected.values()))
    listing = ('\n'.join(sorted(ids)) + '\n').encode()
    native = git(ROOT, 'cat-file', '--batch-check=%(objectname) %(objecttype)', input=listing).decode().splitlines()
    own = sorted(row.split()[0] for row in native if row.endswith(' missing'))
    alternates = mirror / 'objects/info/alternates'
    previous = alternates.read_bytes()
    pack = subprocess.run(['git', '-C', str(mirror), 'pack-objects', '--threads=1', '--window-memory=64m',
                           str(mirror / 'objects/pack/pack')], input=('\n'.join(own) + '\n').encode(),
                          stdout=subprocess.PIPE, env=ENV, check=True).stdout.decode().strip()
    linked = (str(native_objects()).replace('\\', '/') + '\n').encode()
    alternates.write_bytes(linked)
    try:
        check = git(mirror, 'cat-file', '--batch-check=%(objectname) %(objecttype)', input=listing)
        if b' missing' in check or objects(mirror, list(expected.values())) != ids:
            raise RuntimeError('Consolidated mirror cannot resolve its own history.')
    except Exception:
        alternates.write_bytes(previous)
        raise
    record = {'schema': 'byzantine_mirror_consolidation/1', 'consolidated_at_utc': stamp(),
              'reachable_objects': len(ids), 'own_objects_packed': len(own), 'pack': 'pack-' + pack,
              'pack_bytes': (mirror / 'objects/pack' / ('pack-' + pack + '.pack')).stat().st_size,
              'alternates_before': previous.decode().splitlines(), 'alternates_after': linked.decode().splitlines()}
    save(work / 'object-consolidation.json', record)
    log('consolidated', own_objects=len(own), pack=record['pack'], pack_bytes=record['pack_bytes'])
    return record


def load(work):
    work = work.resolve()
    document = json.loads((work / 'plan.json').read_text())
    if document['project'] != PROJECT:
        raise RuntimeError('Wrong project in mirror plan.')
    return work, work / 'mirror.git', document


def preflight_publish_refs(mirror, document, remote_name='gitlab'):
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

    rows = git(mirror, 'ls-remote', '--refs', remote_name, *sorted(expected)).decode().splitlines()
    remote = {}
    for row in rows:
        if not row.strip():
            continue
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


class CapacityError(RuntimeError):
    """A host's free storage cannot hold the publication; nothing was uploaded."""


def first_parent_chain(mirror, target):
    return git(mirror, 'rev-list', '--first-parent', '--reverse', target).decode().splitlines()


def preflight_first_parent(mirror, expected, remote):
    """Milestone pushes walk first-parent history; refuse other remote tips before upload."""
    for ref, target in expected.items():
        previous = remote.get(ref)
        if ref.startswith('refs/heads/') and previous and previous != target:
            if previous not in first_parent_chain(mirror, target):
                raise RuntimeError(f'Remote branch tip is not on the target first-parent chain: {ref}')


def remote_project(host):
    """Check the destination is the expected private project before any upload."""
    if host == 'gitlab':
        data = json.loads(subprocess.check_output(['glab', 'api', 'projects/ensrick7%2Fshcde-byzantine-mod',
                                                  '--hostname', 'gitlab.com', '--method', 'GET'], env=ENV))
        if data['visibility'] != 'private' or data['path_with_namespace'] != PROJECT or not data['lfs_enabled']:
            raise RuntimeError('Expected private LFS-enabled project was not found.')
        return data
    data = json.loads(subprocess.check_output(['gh', 'api', 'repos/' + GITHUB_REPOSITORY], env=ENV))
    if data.get('private') is not True or data.get('full_name') != GITHUB_REPOSITORY:
        raise RuntimeError('Expected private GitHub repository was not found.')
    return data


def present(mirror, oid):
    try:
        git(mirror, 'cat-file', '-e', oid, stderr=subprocess.DEVNULL)
        return True
    except subprocess.CalledProcessError:
        return False


def capacity_preflight(host, mirror, document, expected, remote):
    """Refuse a host whose free storage cannot hold this publication.

    Git bytes use the uncompressed size of every object the host lacks, an upper
    bound of what the push can add. GitLab Free makes a project read-only when it
    passes its limit, so exceeding it is refused, not attempted. GitHub's Git
    size is a recommendation (logged); its account-wide LFS allowance is enforced.
    """
    tips = sorted({oid for oid in remote.values() if present(mirror, oid)})
    send = objects(mirror, list(expected.values()) + ['^' + oid for oid in tips])
    meta = object_metadata(mirror, send) if send else {}
    git_raw = sum(size for kind, size in meta.values())
    git_bound = int(git_raw * 1.01) + 1024**2
    lfs_total = sum(item['size'] for item in document['lfs_objects'])
    result = {'host': host, 'objects_to_send': len(send), 'git_raw_increment_bytes': git_raw,
              'git_upper_bound_bytes': git_bound, 'lfs_total_bytes': lfs_total}
    if host == 'gitlab':
        query = ('query { project(fullPath: "%s") { actualRepositorySizeLimit statistics { repositorySize '
                 'lfsObjectsSize } } namespace(fullPath: "%s") { additionalPurchasedStorageSize '
                 'totalRepositorySizeExcess } }' % (PROJECT, PROJECT.split('/')[0]))
        data = json.loads(subprocess.check_output(['glab', 'api', 'graphql', '--hostname', 'gitlab.com',
                                                  '-f', 'query=' + query], env=ENV))['data']
        stats, namespace = data['project']['statistics'], data['namespace']
        purchased = int(namespace['additionalPurchasedStorageSize'] or 0)
        spare = max(0, purchased - int(namespace['totalRepositorySizeExcess'] or 0))
        limit = int(data['project']['actualRepositorySizeLimit']) + spare
        used = int(stats['repositorySize']) + int(stats['lfsObjectsSize'])
        new_lfs = max(0, lfs_total - int(stats['lfsObjectsSize']))
        planned = used + git_bound + new_lfs
        result.update(limit_bytes=limit, purchased_spare_bytes=spare, used_bytes=used,
                      new_lfs_bytes=new_lfs, planned_upper_bound_bytes=planned,
                      headroom_after_bytes=limit - planned)
        if planned > limit:
            log('capacity refused', **result)
            raise CapacityError(result)
    else:
        allowance = HOSTS['github']['lfs_free_bytes']
        result.update(lfs_free_allowance_bytes=allowance,
                      recommended_disk_bytes=HOSTS['github']['recommended_disk_bytes'])
        if lfs_total > allowance:
            log('capacity refused', **result)
            raise CapacityError(result)
    log('capacity preflight', **result)
    return result


def push_all(host, mirror, expected, remote, limit=None):
    """Send every intended ref as ordinary fast-forward pushes below the host limit.

    main goes first in first-parent milestones; other heads follow in batches
    whose combined new objects fit, or in their own milestones; tags last.
    """
    name = HOSTS[host]['remote']
    limit = PUSH_RAW_LIMIT if limit is None else limit
    known = {oid for oid in remote.values() if present(mirror, oid)}
    sizes = object_metadata(mirror, objects(mirror, list(expected.values())))

    def increment(candidates):
        revisions = list(candidates) + ['^' + oid for oid in sorted(known)]
        return sum(sizes[oid][1] for oid in objects(mirror, revisions))

    def push(refspecs, raw_bytes):
        log('push starts', host=host, refs=len(refspecs), first=refspecs[0], incremental_raw_bytes=raw_bytes)
        subprocess.run(['git', '-C', str(mirror), 'push', '--progress', name,
                        *[oid + ':' + ref for oid, ref in refspecs]], env=ENV, check=True)
        known.update(oid for oid, ref in refspecs)
        log('push milestone verified', host=host, head=refspecs[-1][0], ref=refspecs[-1][1])

    def milestones(ref, target):
        previous = remote.get(ref)
        chain = first_parent_chain(mirror, target)
        index = chain.index(previous) + 1 if previous in chain else 0
        while previous != target:
            low, high, best = index, len(chain) - 1, None
            while low <= high:
                middle = (low + high) // 2
                if increment([chain[middle]]) <= limit:
                    best, low = middle, middle + 1
                else:
                    high = middle - 1
            if best is None:
                best = index
                if increment([chain[best]]) >= 4 * 1024**3:
                    raise RuntimeError('One source commit exceeds safe push chunk size.')
            push([(chain[best], ref)], increment([chain[best]]))
            previous, index = chain[best], best + 1

    heads = sorted(ref for ref in expected if ref.startswith('refs/heads/') and ref != 'refs/heads/main')
    if remote.get('refs/heads/main') != expected['refs/heads/main']:
        milestones('refs/heads/main', expected['refs/heads/main'])
    pending = []
    for ref in heads:
        target = expected[ref]
        if remote.get(ref) == target:
            continue
        if increment([oid for oid, _ in pending] + [target]) <= limit:
            pending.append((target, ref))
            continue
        if pending:
            push(pending, increment([oid for oid, _ in pending]))
            pending = []
        if increment([target]) <= limit:
            pending.append((target, ref))
        else:
            milestones(ref, target)
    if pending:
        push(pending, increment([oid for oid, _ in pending]))
    tags = [(oid, ref) for ref, oid in sorted(expected.items())
            if ref.startswith('refs/tags/') and remote.get(ref) != oid]
    if tags:
        raw_bytes = increment([oid for oid, _ in tags])
        if raw_bytes > limit:
            raise RuntimeError('Remaining tag objects exceed one push chunk.')
        push(tags, raw_bytes)


def publish(work, host='gitlab'):
    work, mirror, document = load(work)
    remote_project(host)
    configure_remote(mirror, host)
    expected, remote = preflight_publish_refs(mirror, document, HOSTS[host]['remote'])
    preflight_first_parent(mirror, expected, remote)
    capacity_preflight(host, mirror, document, expected, remote)
    # The plan names every LFS object; pushing those IDs skips the per-ref history
    # scan of --all (20+ minutes over 110 refs). The host's batch API skips what it holds.
    oids = sorted({item['oid'] for item in document['lfs_objects']})
    subprocess.run(['git', '-C', str(mirror), 'lfs', 'push', '--object-id', HOSTS[host]['remote'], '--stdin'],
                   input=''.join(oid + '\n' for oid in oids).encode(), env=ENV, check=True)
    log('LFS uploaded', host=host, objects=len(oids))
    push_all(host, mirror, expected, remote)
    verify(work, host)


def verify(work, host='gitlab'):
    work, mirror, document = load(work)
    name = HOSTS[host]['remote']
    try:
        git(mirror, 'config', '--get', 'remote.' + name + '.url', stderr=subprocess.DEVNULL)
    except subprocess.CalledProcessError:
        configure_remote(mirror, host)
    remote = dict((ref, oid) for oid, ref in (line.split() for line in git(mirror, 'ls-remote', name).decode().splitlines()
                                              if line.strip()))
    expected = document['converted_refs'] | {'refs/heads/mirror-provenance': document['provenance_commit']}
    for ref, oid in expected.items():
        if remote.get(ref) != oid:
            raise RuntimeError(f'Remote ref mismatch: {ref}')
    log('remote refs verified', host=host, count=len(expected),
        native_source_head=document['source_refs']['refs/heads/main'])
    return remote


def verify_content(work, host='gitlab'):
    """Read actual host files and download LFS into a fresh verification cache."""
    work, mirror, document = load(work)
    verify(work, host)
    configure_remote(mirror, host)
    if host == 'gitlab':
        def api(endpoint):
            return subprocess.check_output(['glab', 'api', endpoint, '--hostname', 'gitlab.com',
                                            '--method', 'GET'], env=ENV)

        project = json.loads(api('projects/' + quote(PROJECT, safe='')))
        if project['visibility'] != 'private' or not project['lfs_enabled']:
            raise RuntimeError('Remote project no longer satisfies the private LFS contract.')
        prefix = f"projects/{project['id']}/repository/files/"

        def remote_file(path, ref):
            return api(prefix + quote(path, safe='') + '/raw?ref=' + ref)
        identity = {'project': PROJECT, 'project_id': project['id'], 'visibility': project['visibility'],
                    'default_branch': project['default_branch']}
        storage, receipt_file = work / 'remote-lfs-verification', work / 'remote-verification.json'
    else:
        project = remote_project('github')

        def remote_file(path, ref):
            return subprocess.check_output(['gh', 'api', '-H', 'Accept: application/vnd.github.raw',
                                            f'repos/{GITHUB_REPOSITORY}/contents/{quote(path)}?ref={ref}'], env=ENV)
        identity = {'project': GITHUB_REPOSITORY, 'project_id': project['id'],
                    'visibility': 'private' if project['private'] else project.get('visibility'),
                    'default_branch': project['default_branch']}
        storage, receipt_file = work / 'remote-lfs-verification-github', work / 'remote-verification-github.json'
    checks = []
    head = document['converted_refs']['refs/heads/main']
    for ref, paths in ((head, ['README.md', 'PROJECT_WORK_ITEMS.json']),
                       (document['provenance_commit'], ['.gitlab-mirror/' + x.name
                                                       for x in (work / 'provenance').iterdir()])):
        for path in paths:
            expected = git(mirror, 'show', ref + ':' + path)
            actual = remote_file(path, ref)
            if actual != expected:
                raise RuntimeError('Remote file bytes differ: ' + path)
            checks.append({'path': path, 'ref': ref, 'sha256': hashlib.sha256(actual).hexdigest()})
    if storage.exists():
        raise RuntimeError('Remote LFS verification cache already exists; preserve it and choose a fresh directory.')
    # This cache cannot reuse the prepared mirror's local LFS objects.
    subprocess.run(['git', '-C', str(mirror), '-c', 'lfs.storage=' + str(storage),
                    'lfs', 'fetch', '--all', HOSTS[host]['remote']], env=ENV, check=True)
    for item in document['lfs_objects']:
        oid = item['oid']
        file = storage / 'objects' / oid[:2] / oid[2:4] / oid
        if not file.exists() or file.stat().st_size != item['size']:
            raise RuntimeError('Remote LFS object absent or wrong size: ' + oid)
        with file.open('rb') as stream:
            if hashlib.file_digest(stream, 'sha256').hexdigest() != oid:
                raise RuntimeError('Remote LFS object hash mismatch: ' + oid)
    receipt = {'schema': 'byzantine_gitlab_verification/1', 'verified_at_utc': stamp(), 'host': host,
               **identity,
               'native_source_head': document['source_refs']['refs/heads/main'],
               'converted_head': head, 'source_refs': document['source_refs'],
               'converted_refs': document['converted_refs'], 'provenance_commit': document['provenance_commit'],
               'source_main_commits': document['source_commit_count'],
               'original_object_count': document['original_object_count'],
               'remote_file_checks': checks, 'remote_lfs_objects': document['lfs_objects'],
               'remote_lfs_bytes': sum(x['size'] for x in document['lfs_objects']),
               'remote_lfs_fresh_cache_sha256_check': 'PASS'}
    save(receipt_file, receipt)
    log('remote content verified', host=host, files=len(checks), lfs_objects=len(document['lfs_objects']),
        lfs_bytes=receipt['remote_lfs_bytes'])


# Uncommitted work (author, 2026-12-10: "make sure all our local changes make it to
# gitlab and github"). A dated backup/worktree-YYYYMMDD branch carries the shared
# checkout's tracked changes and small untracked files on top of converted main.
# Hashing uses a copy of the index and an isolated object store, so the checkout's
# index, HEAD, working files and object store are never written.
BACKUP_REF = 'refs/heads/backup/worktree-'
BACKUP_NAME = re.compile(r'^refs/heads/backup/worktree-(\d{8})$')
BACKUP_KEEP = 7
BACKUP_FILE_LIMIT = 25 * 1024**2   # untracked files this size or larger stay local and are listed
BACKUP_TOTAL_LIMIT = 3 * 1024**3   # a capture with more new bytes is refused, never truncated
LARGE_BLOB = 100 * 1024**2
# Renders, Blender scenes, numeric caches and compiled binaries stay local (listed).
BACKUP_SKIP_SUFFIXES = ('.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp', '.tga', '.tif', '.tiff', '.exr',
                        '.hdr', '.mp4', '.webm', '.mov', '.avi', '.mkv', '.blend', '.blend1', '.npz', '.npy',
                        '.dll', '.exe', '.pdb', '.lib', '.pyd', '.so', '.dylib', '.iobj', '.ipdb', '.pyc')
LFS_HEADER = b'version https://git-lfs.github.com/spec/v1'
NO_WINDOW = getattr(subprocess, 'CREATE_NO_WINDOW', 0)


def backup_store():
    return ROOT.resolve() / '_work' / 'gitlab-mirror' / 'worktree-backups.git'


def run_git(repository, *args, env=None, data=None, accept=(0,), timeout=3600):
    result = subprocess.run(['git', '--no-optional-locks', '-C', str(repository), *args], input=data,
                            stdin=None if data is not None else subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, env=env or ENV, timeout=timeout, creationflags=NO_WINDOW)
    if result.returncode not in accept:
        raise RuntimeError('git ' + args[0] + ' failed: ' + result.stderr.decode(errors='replace')[-2000:])
    return result.stdout


def is_ancestor(repository, older, newer):
    result = subprocess.run(['git', '-C', str(repository), 'merge-base', '--is-ancestor', older, newer],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=ENV, creationflags=NO_WINDOW)
    if result.returncode not in (0, 1):
        raise RuntimeError('Ancestry check failed.')
    return result.returncode == 0


def ensure_backup_store(store):
    store = store.resolve()
    if not store.is_relative_to(ROOT.resolve() / '_work'):
        raise RuntimeError('Worktree backup store must sit under _work.')
    if not (store / 'objects').is_dir():
        store.parent.mkdir(parents=True, exist_ok=True)
        run_git(ROOT, 'init', '--bare', '--quiet', '--template=', str(store))
    (store / 'objects/info').mkdir(parents=True, exist_ok=True)
    (store / 'empty-hooks').mkdir(exist_ok=True)
    (store / 'empty-attributes').write_bytes(b'')
    run_git(store, 'config', '--local', 'core.hooksPath', str(store / 'empty-hooks'))
    alternates = store / 'objects/info/alternates'
    if alternates.is_file():  # drop a link to a prepared mirror that was cleaned up
        rows = [row for row in alternates.read_bytes().decode().splitlines() if row and Path(row).is_dir()]
        alternates.write_bytes(''.join(row + '\n' for row in rows).encode())
    return store


def attribute_policy(path, full):
    name = path.rsplit('/', 1)[-1]
    if path == '.gitattributes' or name == '.lfsconfig':
        return True
    return name == '.gitattributes' and b'lfs' in full.read_bytes().lower()


def capture_worktree(store):
    """Hash the checkout's uncommitted state into the isolated store; nothing in the checkout is written.

    Starts from a copy of the real index (HEAD plus every staged change), adds
    tracked working-file changes and deletions and the untracked, non-ignored
    files the policy admits, and returns that native tree with what was left out.
    """
    root, store = ROOT.resolve(), ensure_backup_store(store)
    index = store / 'capture.index'
    env = ENV | {'GIT_INDEX_FILE': str(index), 'GIT_OBJECT_DIRECTORY': str(store / 'objects'),
                 'GIT_ALTERNATE_OBJECT_DIRECTORIES': str(native_objects()), 'GIT_OPTIONAL_LOCKS': '0'}
    real = Path(run_git(root, 'rev-parse', '--git-path', 'index').decode().strip())
    real = real if real.is_absolute() else root / real
    for attempt in range(10):
        head = run_git(root, 'rev-parse', '--verify', 'HEAD^{commit}').decode().strip()
        before = real.stat()
        shutil.copyfile(real, index)
        after = real.stat()
        if (head == run_git(root, 'rev-parse', '--verify', 'HEAD^{commit}').decode().strip()
                and (before.st_mtime_ns, before.st_size) == (after.st_mtime_ns, after.st_size)):
            try:  # refreshes stat data in the copy only; a torn copy fails its checksum here
                run_git(root, 'update-index', '-q', '--refresh', env=env, accept=(0, 1))
                break
            except RuntimeError:
                pass
        time.sleep(3)
    else:
        raise RuntimeError('HEAD or the index kept changing; no worktree capture taken.')
    raw = run_git(root, 'diff-files', '-z', '--name-status', env=env).split(b'\0')
    tracked = [(raw[at], raw[at + 1]) for at in range(0, len(raw) - 1, 2)]
    untracked = [row for row in run_git(root, 'ls-files', '-o', '--exclude-standard', '-z', env=env).split(b'\0') if row]
    include, excluded, total = [], [], 0

    def skip(path, reason, full=None):
        size, modified = 0, None
        if full is not None:
            try:
                info = full.stat()
                size = info.st_size
                modified = datetime.fromtimestamp(info.st_mtime, timezone.utc).isoformat(timespec='seconds')
            except OSError:
                pass
        excluded.append({'path': path, 'bytes': size, 'modified_utc': modified, 'reason': reason})

    for status, name in tracked:
        try:
            path = name.decode()
        except UnicodeDecodeError:
            skip(name.decode('utf-8', 'replace'), 'undecodable-name')
            continue
        full = root / path
        if status == b'D' or not os.path.lexists(full):
            include.append(name)
        elif full.is_dir():
            skip(path, 'nested-repository')
        elif attribute_policy(path, full):
            skip(path, 'attribute-policy', full)
        elif full.stat().st_size >= LARGE_BLOB:
            skip(path, 'over-100MiB', full)
        else:
            include.append(name)
            total += full.stat().st_size
    for name in untracked:
        try:
            path = name.decode()
        except UnicodeDecodeError:
            skip(name.decode('utf-8', 'replace'), 'undecodable-name')
            continue
        full = root / path
        if path.endswith('/'):
            skip(path, 'nested-repository')
            continue
        if not full.is_file():
            continue  # removed since the listing
        size = full.stat().st_size
        if attribute_policy(path, full):
            skip(path, 'attribute-policy', full)
        elif path.lower().endswith(BACKUP_SKIP_SUFFIXES):
            skip(path, 'render-scene-or-binary', full)
        elif size >= BACKUP_FILE_LIMIT:
            skip(path, 'over-file-limit', full)
        else:
            include.append(name)
            total += size
    if total > BACKUP_TOTAL_LIMIT:
        raise RuntimeError(f'Worktree capture would add {total} bytes, above {BACKUP_TOTAL_LIMIT}; not taken.')
    # --remove drops tracked deletions; a path removed since the listing is skipped.
    run_git(root, 'update-index', '--add', '--remove', '-z', '--stdin', env=env,
            data=b''.join(name + b'\0' for name in include), timeout=4 * 3600)
    tree = run_git(root, 'write-tree', env=env).decode().strip()
    index.unlink()
    return {'head': head, 'tree': tree, 'tracked_changes': len(tracked), 'untracked_files': len(untracked),
            'included_files': len(include), 'included_bytes': total, 'excluded': excluded}


def lfs_pointer_ids(document):
    result = {}
    for item in document['lfs_objects']:
        raw = (LFS_HEADER.decode() + '\noid sha256:' + item['oid'] + '\nsize ' + str(item['size']) + '\n').encode()
        result[hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()] = item
    return result


def check_attributes(store, commit, paths):
    if not paths:
        return {}
    values = run_git(store, '-c', 'core.attributesFile=' + str(store / 'empty-attributes'), 'check-attr',
                     '--source=' + commit, '-z', '--stdin', 'filter', 'diff', 'merge', 'text',
                     env=ENV | {'GIT_ATTR_NOSYSTEM': '1'}, data=b'\0'.join(paths) + b'\0').split(b'\0')
    if values[-1] != b'' or len(values) - 1 != len(paths) * 12:
        raise RuntimeError('Attribute readback incomplete.')
    result = {}
    for at in range(0, len(values) - 1, 3):
        result.setdefault(values[at], {})[values[at + 1]] = values[at + 2]
    return result


def convert_worktree(store, work, capture, date):
    """Project a captured native tree onto converted history as backup/worktree-<date>.

    Replays the native HEAD-to-capture diff over HEAD's converted commit, as
    append does for commits: LFS-held paths keep their pointers, attribute and
    LFS policy changes and blobs of 100 MiB or more stay out (listed), and the
    attribute audit must pass before the ref is created.
    """
    work, mirror, document = load(work)
    store = store.resolve()
    mapping = dict(line.strip().split(',') for line in (work / 'commit-map.csv').read_text(encoding='utf-8').splitlines()
                   if line.strip())
    head = capture['head']
    parent = mapping.get(head, head)
    heads = [oid for ref, oid in document['converted_refs'].items() if ref.startswith('refs/heads/')]
    if not any(is_ancestor(mirror, parent, oid) for oid in heads):
        raise RuntimeError('Captured HEAD is not in the prepared converted history.')
    (store / 'objects/info/alternates').write_bytes(''.join(
        str(path).replace('\\', '/') + '\n' for path in ((mirror / 'objects').resolve(), native_objects())).encode())
    env = ENV | {'GIT_INDEX_FILE': str(store / 'convert.index')}
    run_git(store, 'read-tree', parent, env=env)
    fields = run_git(store, 'diff-tree', '-r', '-z', '--raw', '--no-renames', head, capture['tree']).split(b'\0')
    rows = []
    for at in range(0, len(fields) - 1, 2):
        modes = fields[at].split()
        rows.append((modes[1], modes[3].decode(), fields[at + 1]))
    pointers = lfs_pointer_ids(document)
    blobs = sorted({oid for mode, oid, path in rows if mode not in (b'000000', b'160000')})
    sizes = {}
    if blobs:
        listing = run_git(store, 'cat-file', '--batch-check=%(objectname) %(objectsize)',
                          data=('\n'.join(blobs) + '\n').encode()).decode().split()
        sizes = {listing[at]: int(listing[at + 1]) for at in range(0, len(listing), 2)}
    filtered = check_attributes(store, parent, [path for mode, oid, path in rows if mode not in (b'000000', b'160000')])
    small = sorted({oid for mode, oid, path in rows if oid in sizes and
                    (sizes[oid] <= 1024 or path.rsplit(b'/', 1)[-1] == b'.gitattributes')})
    contents = {}
    if small:
        raw = run_git(store, 'cat-file', '--batch', data=('\n'.join(small) + '\n').encode())
        at = 0
        while at < len(raw):
            end = raw.index(b'\n', at)
            oid, kind, size = raw[at:end].split()
            contents[oid.decode()] = raw[end + 1:end + 1 + int(size)]
            at = end + 2 + int(size)
    excluded = list(capture['excluded'])
    removals, additions, raw_paths = [], [], []
    for mode, oid, path in rows:
        name = path.rsplit(b'/', 1)[-1]
        reason = None
        if path == b'.gitattributes' or name == b'.lfsconfig':
            reason = 'attribute-policy'
        elif mode == b'000000':
            removals.append(b'0 ' + b'0' * 40 + b'\t' + path + b'\0')
            continue
        elif mode == b'160000':
            pass
        elif name == b'.gitattributes' and b'lfs' in contents[oid].lower():
            reason = 'attribute-policy'
        elif sizes[oid] >= LARGE_BLOB:
            reason = 'over-100MiB'
        elif oid in pointers or contents.get(oid, b'').startswith(LFS_HEADER):
            reason = 'lfs-pointer'
        elif filtered[path][b'filter'] == b'lfs':
            reason = 'lfs-path'
        if reason:
            excluded.append({'path': path.decode('utf-8', 'replace'), 'bytes': sizes.get(oid, 0),
                             'modified_utc': None, 'reason': reason})
            continue
        additions.append(mode + b' ' + oid.encode() + b'\t' + path + b'\0')
        if mode in (b'100644', b'100755'):
            raw_paths.append(path)
    reasons = {}
    for item in excluded:
        entry = reasons.setdefault(item['reason'], {'files': 0, 'bytes': 0})
        entry['files'] += 1
        entry['bytes'] += item['bytes']
    summary = {'schema': 'byzantine_worktree_backup/1', 'date': f'{date[:4]}-{date[4:6]}-{date[6:]}',
               'captured_at_utc': stamp(), 'native_head': head, 'converted_parent': parent,
               'tracked_changes': capture['tracked_changes'], 'untracked_files_seen': capture['untracked_files'],
               'included_files': capture['included_files'], 'included_bytes': capture['included_bytes'],
               'tree_changes_applied': len(removals) + len(additions), 'excluded_files': len(excluded),
               'excluded_bytes': sum(item['bytes'] for item in excluded), 'excluded_by_reason': reasons,
               'policy': {'untracked_file_limit_bytes': BACKUP_FILE_LIMIT, 'capture_limit_bytes': BACKUP_TOTAL_LIMIT,
                          'large_blob_bytes': LARGE_BLOB, 'skipped_suffixes': list(BACKUP_SKIP_SUFFIXES),
                          'kept_dated_branches': BACKUP_KEEP},
               'agent': AGENT}
    files = {'.worktree-backup/manifest.json': (json.dumps(summary, indent=2) + '\n').encode(),
             '.worktree-backup/excluded.jsonl': ''.join(json.dumps(item) + '\n' for item in excluded).encode()}
    for name, raw in files.items():
        oid = run_git(store, 'hash-object', '-w', '--stdin', data=raw).decode().strip()
        additions.append(b'100644 ' + oid.encode() + b'\t' + name.encode() + b'\0')
    run_git(store, 'update-index', '-z', '--index-info', env=env, data=b''.join(removals + additions))
    tree = run_git(store, 'write-tree', env=env).decode().strip()
    (store / 'convert.index').unlink()
    identity = {'GIT_AUTHOR_NAME': 'Byzantine source mirror', 'GIT_COMMITTER_NAME': 'Byzantine source mirror',
                'GIT_AUTHOR_EMAIL': 'mirror@localhost', 'GIT_COMMITTER_EMAIL': 'mirror@localhost'}
    message = (f'Worktree backup {summary["date"]} over {head[:12]}\n\n'
               'Uncommitted tracked changes and small untracked files of the shared checkout,\n'
               'not reviewed work. Contents and exclusions: .worktree-backup/manifest.json.\n\n'
               f'Agent: {AGENT}\n')
    commit = run_git(store, 'commit-tree', tree, '-p', parent, env=ENV | identity, data=message.encode()).decode().strip()
    pointer_paths = []
    for row in run_git(store, 'ls-tree', '-r', '-z', commit).split(b'\0'):
        if row:
            header, path = row.split(b'\t', 1)
            if header.split()[2].decode() in pointers:
                pointer_paths.append(path)
    audit = check_attributes(store, commit, sorted(set(pointer_paths) | set(raw_paths)))
    if any(audit[path] != {b'filter': b'lfs', b'diff': b'lfs', b'merge': b'lfs', b'text': b'unset'}
           for path in pointer_paths):
        raise RuntimeError('Worktree backup strands a held LFS pointer.')
    if any(audit[path][b'filter'] == b'lfs' for path in raw_paths):
        raise RuntimeError('Worktree backup puts raw bytes under an LFS filter.')
    run_git(store, 'update-ref', BACKUP_REF + date, commit, '0' * 40)
    summary['commit'] = commit
    log('worktree backup prepared', ref=BACKUP_REF + date, commit=commit, parent=parent,
        included_files=summary['included_files'], included_bytes=summary['included_bytes'],
        excluded_files=summary['excluded_files'], excluded_bytes=summary['excluded_bytes'])
    return summary


def push_logged(repository, *args):
    """Push with output captured: a CREATE_NO_WINDOW child writes to its own hidden
    console, so an inherited log never sees its error. One retry for a transient failure."""
    for attempt in (1, 2):
        result = subprocess.run(['git', '-C', str(repository), 'push', *args], stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=ENV, timeout=4 * 3600,
                                creationflags=NO_WINDOW)
        lines = [line for line in result.stderr.decode(errors='replace').replace('\r', '\n').splitlines()
                 if line.strip() and not line.lstrip('remote: ').startswith(
                     ('Counting', 'Compressing', 'Writing', 'Resolving', 'Enumerating'))]
        log('push output', args=list(args), attempt=attempt, exit_code=result.returncode, lines=lines[-12:])
        if result.returncode == 0:
            return
        time.sleep(30)
    raise RuntimeError('git push failed twice: ' + ' | '.join(lines[-6:]))


def remote_heads(repository, remote_name):
    rows = run_git(repository, 'ls-remote', '--heads', remote_name, timeout=600).decode().splitlines()
    return dict((ref, oid) for oid, ref in (row.split() for row in rows if row.strip()))


def publish_worktree_backup(store, work, date, hosts):
    """Push backup/worktree-<date> to each host, then keep only the newest BACKUP_KEEP dated ones.

    Ordinary create-only pushes; deletion is limited to refs named exactly
    refs/heads/backup/worktree-YYYYMMDD. A host whose main lacks the backup's
    parent (not yet published there) is skipped, never sent that history.
    """
    work, mirror, document = load(work)
    ref = BACKUP_REF + date
    commit = refs(store)[ref]
    parent = run_git(store, 'rev-parse', commit + '^').decode().strip()
    results = {}
    for host in hosts:
        name = HOSTS[host]['remote']
        remote_project(host)
        configure_remote(store, host)
        remote = remote_heads(store, name)
        main = remote.get('refs/heads/main')
        if not main or not present(store, main) or not is_ancestor(store, parent, main):
            results[host] = {'status': 'skipped', 'reason': 'host main does not hold the backup parent'}
            log('worktree backup skipped', host=host, reason=results[host]['reason'])
            continue
        if remote.get(ref) not in (None, commit):
            results[host] = {'status': 'refused', 'reason': 'host holds a different backup of this date'}
            log('worktree backup refused', host=host, reason=results[host]['reason'])
            continue
        if remote.get(ref) is None:
            try:
                capacity = capacity_preflight(host, store, document, {ref: commit}, remote)
            except CapacityError as error:
                results[host] = {'status': 'refused', 'reason': 'capacity', 'capacity': error.args[0]}
                continue
            if capacity['git_raw_increment_bytes'] >= 4 * 1024**3:
                raise RuntimeError('Worktree backup exceeds one safe push.')
            push_logged(store, name, commit + ':' + ref)
        dated = sorted({match.group(1) for match in map(BACKUP_NAME.match, remote) if match} | {date}, reverse=True)
        stale = [BACKUP_REF + day for day in dated[BACKUP_KEEP:]]
        if stale:
            push_logged(store, name, '--delete', *stale)
        after = remote_heads(store, name)
        if after.get(ref) != commit or any(item in after for item in stale):
            raise RuntimeError('Worktree backup readback differs on ' + host)
        kept = sorted(item for item in after if BACKUP_NAME.match(item))
        results[host] = {'status': 'published', 'ref': ref, 'commit': commit, 'deleted': stale, 'kept': kept}
        log('worktree backup verified', host=host, ref=ref, commit=commit, deleted=stale, kept=len(kept))
    local = sorted((item for item in refs(store) if BACKUP_NAME.match(item)), reverse=True)
    for item in local[BACKUP_KEEP:]:
        run_git(store, 'update-ref', '-d', item)
    run_git(store, 'prune', '--expire=now')  # own unreachable objects only; alternates are never pruned
    return results


def refresh(work, baseline, hosts, content=False, backup=True):
    """One command for both hosts: append once, then publish and verify each host.

    With backup (default) the checkout's uncommitted state is captured first
    and published as backup/worktree-<today> to every host that took main.
    A host refused for capacity is recorded and the others still publish; the
    command then exits non-zero so an incomplete backup is never silent.
    """
    lock = ROOT.resolve() / '_work' / 'gitlab-mirror' / 'refresh.lock'
    try:  # one refresh at a time (manual or nightly); a lock older than 12 hours is from a dead run
        handle = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        if time.time() - lock.stat().st_mtime < 12 * 3600:
            raise RuntimeError('Another refresh is running (' + str(lock) + ').')
        lock.unlink()
        handle = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    os.write(handle, str(os.getpid()).encode())
    os.close(handle)
    try:
        return refresh_locked(work, baseline, hosts, content, backup)
    finally:
        lock.unlink(missing_ok=True)


def refresh_locked(work, baseline, hosts, content, backup):
    baseline, work = baseline.resolve(), work.resolve()
    old = json.loads((baseline / 'plan.json').read_bytes())
    store, date = backup_store(), datetime.now().strftime('%Y%m%d')
    capture, backup_error, backup_result = None, None, {}
    if backup:
        try:  # before the ref freeze, so the captured HEAD is inside the history appended below
            ensure_backup_store(store)
            if BACKUP_REF + date in refs(store):
                log('worktree backup of this date already taken', ref=BACKUP_REF + date)
            else:
                capture = capture_worktree(store)
                log('worktree captured', head=capture['head'], included_files=capture['included_files'],
                    included_bytes=capture['included_bytes'], excluded_files=len(capture['excluded']))
        except Exception as error:
            backup_error = str(error)
            log('worktree backup failed', error=backup_error)
    snapshot = snapshot_source(work.with_name(work.name + '-source.git'))
    if refs(snapshot) == old['source_refs']:
        log('source refs unchanged; republishing the baseline', baseline=str(baseline))
        target = baseline
    else:
        append(work, baseline, snapshot)
        consolidate(work)
        target = work
    refused = {}
    for host in hosts:
        try:
            publish(target, host)
        except CapacityError as error:
            refused[host] = error.args[0]
            continue
        if content:
            verify_content(target, host)
    published = [host for host in hosts if host not in refused]
    if backup and backup_error is None:
        try:
            if capture is not None:
                convert_worktree(store, target, capture, date)
            backup_result = publish_worktree_backup(store, target, date, published)
        except Exception as error:
            backup_error = str(error)
            log('worktree backup failed', error=backup_error)
        for host in refused:
            backup_result[host] = {'status': 'skipped', 'reason': 'main not published to this host'}
    if published:
        save(ROOT.resolve() / '_work' / 'gitlab-mirror' / 'LATEST_PREPARED.json',
             {'prepared': target.name, 'at_utc': stamp(), 'published': published, 'refused': sorted(refused),
              'worktree_backup': backup_result, 'worktree_backup_error': backup_error})
    log('refresh finished', prepared=str(target), published=published, refused=sorted(refused),
        worktree_backup={host: value['status'] for host, value in backup_result.items()},
        worktree_backup_error=backup_error)
    if refused or backup_error or any(value['status'] != 'published' for value in backup_result.values()):
        raise SystemExit('Incomplete: ' + json.dumps({'capacity_refused': refused, 'backup_error': backup_error,
                                                     'backup': backup_result}, default=str))
    return target


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--prepare', type=Path)
    modes.add_argument('--append', type=Path)
    modes.add_argument('--adopt-prepared', type=Path)
    modes.add_argument('--publish', type=Path)
    modes.add_argument('--verify', type=Path)
    modes.add_argument('--verify-content', type=Path)
    modes.add_argument('--refresh', type=Path, help='fresh directory: append once, then publish/verify each host')
    modes.add_argument('--consolidate', type=Path, help='prepared mirror: own its converted objects, link only native')
    parser.add_argument('--snapshot', action='store_true',
                        help='--append reads a frozen ref snapshot (<dir>-source.git) instead of the live checkout')
    parser.add_argument('--baseline', type=Path)
    parser.add_argument('--host', choices=sorted(HOSTS), default='gitlab',
                        help='host for --publish/--verify/--verify-content (default gitlab)')
    parser.add_argument('--hosts', default='gitlab,github', help='comma-separated hosts for --refresh')
    parser.add_argument('--with-content', action='store_true',
                        help='--refresh also runs --verify-content (downloads every LFS object per host)')
    parser.add_argument('--no-worktree-backup', action='store_true',
                        help='--refresh skips the dated backup/worktree-* branch of uncommitted work')
    parser.add_argument('--agent', help='session named in the provenance commit trailer')
    args = parser.parse_args()
    if args.agent:
        AGENT = args.agent
    if os.name == 'nt':
        import ctypes  # Below-normal priority is inherited by git/LFS children.
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    if args.append or args.refresh:
        if args.baseline is None:
            parser.error('--append/--refresh require --baseline pointing to the verified prepared prefix')
        if args.append:
            source = snapshot_source(args.append.resolve().with_name(args.append.name + '-source.git')) if args.snapshot else None
            append(args.append, args.baseline, source)
        else:
            hosts = [host.strip() for host in args.hosts.split(',') if host.strip()]
            if not hosts or any(host not in HOSTS for host in hosts):
                parser.error('--hosts must name ' + ' and/or '.join(sorted(HOSTS)))
            refresh(args.refresh, args.baseline, hosts, content=args.with_content,
                    backup=not args.no_worktree_backup)
    elif args.baseline is not None:
        parser.error('--baseline is only valid with --append or --refresh')
    elif args.prepare or args.adopt_prepared:
        prepare(args.prepare or args.adopt_prepared, adopt=bool(args.adopt_prepared))
    elif args.consolidate:
        consolidate(args.consolidate)
    elif args.publish:
        publish(args.publish, args.host)
    elif args.verify_content:
        verify_content(args.verify_content, args.host)
    else:
        verify(args.verify, args.host)
