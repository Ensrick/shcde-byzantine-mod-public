"""Offline publisher regression: real helper and Git object graph; remote/LFS are fakes.

No real glab, remote fetch/push, LFS upload, canonical repository edits or large
objects. The adjacent gitlab_mirror.py is the exact private maintained-source
candidate. After integration, this test can remain beside that maintained helper.
"""
import importlib.util
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

HELPER = Path(os.environ.get('GITLAB_MIRROR_TEST_SUBJECT', Path(__file__).with_name('gitlab_mirror.py')))
RESTORE = Path(os.environ.get('GITLAB_MIRROR_RESTORE_SOURCE', HELPER.with_name('restore_gitlab_history.py')))
spec = importlib.util.spec_from_file_location('mirror_preflight_subject', HELPER)
mirror = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mirror)


class MirrorPreflightTests(unittest.TestCase):
    def setUp(self):
        self.owned = tempfile.TemporaryDirectory(prefix='byzantine-mirror-preflight-')
        self.addCleanup(self.owned.cleanup)
        self.work = Path(self.owned.name)
        self.repo = self.work / 'mirror.git'
        self.env = mirror.ENV | {
            'GIT_AUTHOR_NAME': 'Mirror regression', 'GIT_COMMITTER_NAME': 'Mirror regression',
            'GIT_AUTHOR_EMAIL': 'fixture@localhost', 'GIT_COMMITTER_EMAIL': 'fixture@localhost',
            'GIT_AUTHOR_DATE': '2000-01-01T00:00:00+00:00',
            'GIT_COMMITTER_DATE': '2000-01-01T00:00:00+00:00'}
        subprocess.check_output(['git', 'init', '--bare', str(self.repo)],
                                env=self.env, stderr=subprocess.DEVNULL)
        self.tree = self.git('mktree', input=b'').decode().strip()
        self.base = self.commit('base')
        self.head = self.commit('main', self.base)
        self.feature = self.commit('feature', self.base)
        self.diverged = self.commit('other history', self.base)
        self.old_provenance = self.commit('old provenance')
        self.provenance = self.commit('new provenance', self.old_provenance)
        self.unrelated = self.commit('unrelated')
        self.tag = self.tag_object('release annotation')
        self.expected = {
            'refs/heads/main': self.head,
            'refs/heads/feature': self.feature,
            'refs/tags/release': self.tag,
        }
        self.document = dict(project=mirror.PROJECT, converted_refs=dict(self.expected),
            source_refs={'refs/heads/main': self.head}, provenance_commit=self.provenance, lfs_objects=[])
        self.remote = {
            'refs/heads/main': self.base,
            'refs/heads/feature': self.base,
            'refs/tags/release': self.tag,
            'refs/heads/mirror-provenance': self.old_provenance,
            'refs/heads/unrelated': self.unrelated,
        }
        self.events = []
        self.after_lfs = None
        self.remote_name = 'gitlab'
        self.gitlab_limit, self.gitlab_used = 10 * 1024**3, 0
        self.real_check_output = subprocess.check_output
        shim = SimpleNamespace(check_output=self.check_output, run=self.fake_run,
            CalledProcessError=subprocess.CalledProcessError, DEVNULL=subprocess.DEVNULL)
        self.patchers = [
            mock.patch.object(mirror, 'subprocess', shim),
            mock.patch.object(mirror, 'load', return_value=(self.work, self.repo, self.document)),
            mock.patch.object(mirror, 'log', side_effect=lambda stage, **details:
                              self.events.append(('log', stage, details))),
        ]
        for patcher in self.patchers:
            patcher.start()
            self.addCleanup(patcher.stop)

    def git(self, *args, input=None):
        # Called directly only for bounded temporary fixture objects/configuration.
        return subprocess.check_output(['git', '-C', str(self.repo), *args],
            env=self.env, input=input, stderr=subprocess.DEVNULL)

    def commit(self, message, *parents):
        args = ['commit-tree', self.tree]
        for parent in parents:
            args.extend(('-p', parent))
        return self.git(*args, input=(message + '\n').encode()).decode().strip()

    def tag_object(self, annotation):
        text = (f'object {self.head}\ntype commit\ntag release\n'
                f'tagger Mirror regression <fixture@localhost> 946684800 +0000\n\n{annotation}\n')
        return self.git('mktag', input=text.encode()).decode().strip()

    def check_output(self, args, **kwargs):
        command = tuple(str(arg) for arg in args)
        self.events.append(('read', command))
        if command[0] == 'glab' and command[1:3] == ('api', 'graphql'):
            self.events.append(('capacity', command))
            return json.dumps({'data': {
                'project': {'actualRepositorySizeLimit': self.gitlab_limit,
                            'statistics': {'repositorySize': self.gitlab_used, 'lfsObjectsSize': 0}},
                'namespace': {'additionalPurchasedStorageSize': 0, 'totalRepositorySizeExcess': 0}}}).encode()
        if command[0] == 'glab':
            self.assertEqual(command[1:3], ('api', 'projects/ensrick7%2Fshcde-byzantine-mod'))
            return json.dumps(dict(visibility='private', path_with_namespace=mirror.PROJECT,
                                   lfs_enabled=True)).encode()
        if command[0] == 'gh':
            self.assertEqual(command[1:3], ('api', 'repos/' + mirror.GITHUB_REPOSITORY))
            return json.dumps(dict(private=True, full_name=mirror.GITHUB_REPOSITORY)).encode()
        self.assertEqual(command[:3], ('git', '-C', str(self.repo)))
        operation = command[3]
        self.assertNotIn(operation, ('fetch', 'push', 'clone', 'remote'))
        if operation == 'ls-remote':
            self.assertIn(self.remote_name, command)
            patterns = command[command.index(self.remote_name) + 1:]
            selected = {ref: oid for ref, oid in self.remote.items() if not patterns or ref in patterns}
            rows = [f'{oid}\t{ref}' for ref, oid in sorted(selected.items())]
            if '--refs' not in command and 'refs/tags/release' in selected:
                rows.append(f'{self.head}\trefs/tags/release^{{}}')
            return ('\n'.join(rows) + '\n').encode()
        return self.real_check_output(args, **kwargs)

    def fake_run(self, args, **kwargs):
        command = tuple(str(arg) for arg in args)
        self.assertEqual(command[:3], ('git', '-C', str(self.repo)))
        self.assertEqual(kwargs.get('check'), True)
        if command[3:8] == ('lfs', 'push', '--object-id', self.remote_name, '--stdin'):
            self.assertEqual(len(command), 8)
            self.assertEqual(kwargs['input'].decode().split(), sorted({item['oid'] for item in self.document['lfs_objects']}))
            self.events.append(('lfs', command))
            if self.after_lfs is not None:
                self.after_lfs()
            return SimpleNamespace(returncode=0)
        self.assertEqual(command[3:6], ('push', '--progress', self.remote_name))
        self.events.append(('push', command))
        for refspec in command[6:]:
            self.assertFalse(refspec.startswith(('+', '-')))
            oid, ref = refspec.split(':', 1)
            self.assertTrue(ref.startswith(('refs/heads/', 'refs/tags/')))
            previous = self.remote.get(ref)
            if previous is not None and previous != oid:
                if ref.startswith('refs/tags/'):
                    raise subprocess.CalledProcessError(1, command)
                try:
                    self.git('merge-base', '--is-ancestor', previous, oid)
                except subprocess.CalledProcessError:
                    raise subprocess.CalledProcessError(1, command) from None
            self.remote[ref] = oid
        return SimpleNamespace(returncode=0)

    def assert_refused_before_upload(self, message, host='gitlab'):
        with self.assertRaisesRegex(RuntimeError, message):
            mirror.publish(self.work, host)
        self.assertFalse(any(event[0] in ('lfs', 'push') for event in self.events))
        self.assertFalse(any(event[0] == 'read' and 'fetch' in event[1] for event in self.events))

    def test_main_non_fast_forward_refuses_before_lfs(self):
        self.remote['refs/heads/main'] = self.diverged
        self.assert_refused_before_upload('not fast-forward: refs/heads/main')

    def test_secondary_head_divergence_refuses_before_lfs(self):
        self.remote['refs/heads/feature'] = self.diverged
        self.assert_refused_before_upload('not fast-forward: refs/heads/feature')

    def test_provenance_divergence_refuses_before_lfs(self):
        self.remote['refs/heads/mirror-provenance'] = self.diverged
        self.assert_refused_before_upload('not fast-forward: refs/heads/mirror-provenance')

    def test_same_peeled_commit_with_different_annotated_tag_refuses(self):
        other_tag = self.tag_object('different annotation on the exact same commit')
        self.assertNotEqual(self.tag, other_tag)
        self.assertEqual(self.git('rev-parse', self.tag + '^{}'),
                         self.git('rev-parse', other_tag + '^{}'))
        self.remote['refs/tags/release'] = other_tag
        self.assert_refused_before_upload('tag would be rewritten: refs/tags/release')

    def test_missing_remote_branch_object_refuses_without_fetch(self):
        self.remote['refs/heads/feature'] = 'f' * 40
        self.assert_refused_before_upload('absent from complete prepared history: refs/heads/feature')

    def test_all_heads_and_provenance_preflight_with_exact_equal_tag_then_idempotent(self):
        self.document['converted_refs']['refs/heads/new-head'] = self.feature
        self.document['converted_refs']['refs/tags/new-tag'] = self.head
        mirror.publish(self.work)
        all_expected = self.document['converted_refs'] | {
            'refs/heads/mirror-provenance': self.provenance}
        for ref, oid in all_expected.items():
            self.assertEqual(self.remote[ref], oid)
        lfs_index = next(i for i, event in enumerate(self.events) if event[0] == 'lfs')
        before_lfs = self.events[:lfs_index]
        snapshots = [event[1] for event in before_lfs
                     if event[0] == 'read' and event[1][3] == 'ls-remote']
        self.assertEqual(snapshots, [('git', '-C', str(self.repo), 'ls-remote',
            '--refs', 'gitlab', *sorted(all_expected))])
        ancestry = [event[1] for event in before_lfs
                    if event[0] == 'read' and event[1][3:5] == ('merge-base', '--is-ancestor')]
        self.assertEqual({row[-1] for row in ancestry},
                         {self.head, self.feature, self.provenance})
        self.assertEqual(self.remote['refs/tags/release'], self.tag)
        self.events.clear()
        mirror.publish(self.work)
        self.assertEqual(sum(event[0] == 'lfs' for event in self.events), 1)
        self.assertFalse(any(event[0] == 'read' and event[1][3:5] ==
                             ('merge-base', '--is-ancestor') for event in self.events))

    def test_concurrent_unrelated_remote_ref_is_preserved(self):
        newer_unrelated = self.commit('new unrelated remote history', self.unrelated)
        self.after_lfs = lambda: self.remote.update({'refs/heads/unrelated': newer_unrelated})
        mirror.publish(self.work)
        self.assertEqual(self.remote['refs/heads/unrelated'], newer_unrelated)
        pushed = [refspec for event in self.events if event[0] == 'push' for refspec in event[1][6:]]
        self.assertFalse(any(refspec.endswith(':refs/heads/unrelated') for refspec in pushed))
        self.assertFalse(any(event[0] == 'push' and any(arg in ('--force', '--mirror', '--delete')
                             or arg.startswith('+') for arg in event[1]) for event in self.events))

    def test_gitlab_capacity_refuses_before_lfs_with_numbers(self):
        self.gitlab_limit, self.gitlab_used = 4096, 4000
        with self.assertRaises(mirror.CapacityError) as caught:
            mirror.publish(self.work)
        numbers = caught.exception.args[0]
        self.assertEqual(numbers['limit_bytes'], 4096)
        self.assertGreater(numbers['planned_upper_bound_bytes'], numbers['limit_bytes'])
        self.assertFalse(any(event[0] in ('lfs', 'push') for event in self.events))

    def test_github_host_uses_its_own_remote_and_same_refs(self):
        self.remote_name = 'github'
        self.remote = {}
        mirror.publish(self.work, 'github')
        expected = self.document['converted_refs'] | {'refs/heads/mirror-provenance': self.provenance}
        self.assertEqual(self.remote, expected)
        self.assertFalse(any(event[0] == 'capacity' for event in self.events), 'GitHub has no GitLab quota query')
        self.assertTrue(any(event[0] == 'lfs' for event in self.events))
        config = self.git('config', '--get', 'remote.github.url').decode().strip()
        self.assertEqual(config, mirror.HOSTS['github']['url'])
        self.assertEqual(self.git('config', '--get', 'credential.https://github.com.helper').decode().strip(),
                         '!gh auth git-credential')

    def test_chunked_first_parent_milestones_and_batched_heads_stay_fast_forward(self):
        self.remote_name = 'github'
        self.remote = {}
        blobs = [self.git('hash-object', '-w', '--stdin', input=bytes([65 + i]) * 500).decode().strip()
                 for i in range(4)]
        parent, chain = self.base, []
        for index, blob in enumerate(blobs):
            tree = self.git('mktree', input=f'100644 blob {blob}\tpayload{index}.bin\n'.encode()).decode().strip()
            parent = self.git('commit-tree', tree, '-p', parent, input=f'chunk {index}\n'.encode()).decode().strip()
            chain.append(parent)
        self.document['converted_refs']['refs/heads/main'] = chain[-1]
        with mock.patch.object(mirror, 'PUSH_RAW_LIMIT', 1100):
            mirror.publish(self.work, 'github')
        main_pushes = [refspec.split(':')[0] for event in self.events if event[0] == 'push'
                       for refspec in event[1][6:] if refspec.endswith(':refs/heads/main')]
        self.assertEqual(main_pushes, chain, 'Each oversized step is its own fast-forward milestone')
        self.assertEqual(self.remote['refs/heads/main'], chain[-1])
        self.assertEqual(self.remote['refs/heads/feature'], self.feature)

    def test_remote_tip_off_first_parent_chain_refuses_before_lfs(self):
        merge = self.commit('merge feature into main', self.head, self.feature)
        self.document['converted_refs']['refs/heads/main'] = merge
        self.remote['refs/heads/main'] = self.feature
        self.assert_refused_before_upload('not on the target first-parent chain: refs/heads/main')


class MirrorAppendTests(unittest.TestCase):
    """Real tiny Git graphs and recovery; no LFS executable or remote operation.

    The old payload is synthetic and small. Its already-converted pointer and
    recovery mapping stand in for the qualified prefix, not a new conversion.
    The production size threshold is lowered only for the new-blob refusal.
    """
    def setUp(self):
        self.owned = tempfile.TemporaryDirectory(prefix='byzantine-mirror-append-')
        self.addCleanup(self.owned.cleanup)
        self.folder = Path(self.owned.name)
        self.source = self.folder / 'source'
        self.source.mkdir()
        self.git(self.source, 'init', '--quiet')
        self.git(self.source, 'symbolic-ref', 'HEAD', 'refs/heads/main')
        self.native_attrs = b'*.txt text\n'
        self.converted_attrs = self.native_attrs + b'*.bin filter=lfs diff=lfs merge=lfs -text\n'
        self.payload = b'Original synthetic held payload.\n' * 16
        self.payload_sha = hashlib.sha256(self.payload).hexdigest()
        self.pointer = (f'version https://git-lfs.github.com/spec/v1\n'
                        f'oid sha256:{self.payload_sha}\nsize {len(self.payload)}\n').encode()
        self.assertTrue(RESTORE.is_file(), 'Supply the actual maintained restoration source through GITLAB_MIRROR_RESTORE_SOURCE')
        self.initial_files = {'.gitignore': b'/_work/\n', '.gitattributes': self.native_attrs,
                              'base.txt': b'Original synthetic base.\n',
                              'replace-dir/leaf.txt': b'Original directory child.\n',
                              'tools/restore_gitlab_history.py': RESTORE.read_bytes()}
        self.identity = self.commit(self.source, self.initial_files, message=b'Identity prefix\n')
        self.native_files = self.initial_files | {'large.bin': self.payload}
        self.native = self.commit(self.source, self.native_files, self.identity, message=b'Old native payload\n')
        self.tag = self.tag_object(self.source, self.native, 'release', b'Exact original annotation.\n')
        self.git(self.source, 'update-ref', 'refs/heads/main', self.native)
        self.git(self.source, 'update-ref', 'refs/heads/feature', self.identity)
        self.git(self.source, 'update-ref', 'refs/tags/release', self.tag)
        self.checkout()
        self.baseline = self.source / '_work' / 'baseline'
        self.baseline.mkdir(parents=True)
        self.repo = self.baseline / 'mirror.git'
        self.git(self.source, 'init', '--bare', '--quiet', str(self.repo))
        # Alternates paths require LF bytes; Windows text translation adds a CR to the path.
        (self.repo / 'objects/info/alternates').write_bytes(
            (str((self.source / '.git/objects').resolve()).replace('\\', '/') + '\n').encode('utf-8'))
        converted_files = self.native_files | {'.gitattributes': self.converted_attrs, 'large.bin': self.pointer}
        self.converted = self.commit(self.repo, converted_files, self.identity, message=b'Old native payload\n')
        self.converted_tag = self.tag_object(self.repo, self.converted, 'release', b'Exact original annotation.\n')
        self.source_refs = mirror.refs(self.source)
        self.converted_refs = {'refs/heads/main': self.converted, 'refs/heads/feature': self.identity,
                               'refs/tags/release': self.converted_tag}
        for ref, oid in self.converted_refs.items():
            self.git(self.repo, 'update-ref', ref, oid)
        self.git(self.repo, 'symbolic-ref', 'HEAD', 'refs/heads/main')
        self.lfs_root = self.baseline / 'held-lfs'
        self.media = self.lfs_root / 'objects'
        self.payload_file = self.media / self.payload_sha[:2] / self.payload_sha[2:4] / self.payload_sha
        self.payload_file.parent.mkdir(parents=True)
        self.payload_file.write_bytes(self.payload)
        self.git(self.repo, 'config', 'lfs.storage', str(self.lfs_root.resolve()))
        original_ids = mirror.objects(self.repo, list(self.source_refs.values()))
        converted_ids = mirror.objects(self.repo, list(self.converted_refs.values()))
        original_blob = self.blob(self.source, self.payload)
        recovery_ids = original_ids - converted_ids - {original_blob}
        provenance = self.baseline / 'provenance'
        provenance.mkdir()
        pack = provenance / 'original-objects.pack'
        pack.write_bytes(self.git(self.repo, 'pack-objects', '--stdout',
                                  input=('\n'.join(sorted(recovery_ids)) + '\n').encode()))
        (provenance / 'original-object-ids.txt').write_text('\n'.join(sorted(original_ids)) + '\n', encoding='utf-8')
        # Deliberately omit the unchanged identity prefix from the migration CSV.
        mapping = f'{self.native},{self.converted}\n'
        (self.baseline / 'commit-map.csv').write_text(mapping, encoding='utf-8')
        (self.baseline / 'source-refs.json').write_text(json.dumps(self.source_refs), encoding='utf-8')
        (provenance / 'commit-map.csv').write_text(mapping, encoding='utf-8')
        (provenance / 'restore_gitlab_history.py').write_bytes(RESTORE.read_bytes())
        meta = mirror.object_metadata(self.repo, converted_ids)
        document = {'schema': 'byzantine_gitlab_mirror/1', 'prepared_at_utc': '2000-01-01T00:00:00+00:00',
                    'project': mirror.PROJECT, 'source_refs': self.source_refs, 'converted_refs': self.converted_refs,
                    'source_commit_count': 2, 'original_object_count': len(original_ids),
                    'original_objects_pack_sha256': hashlib.sha256(pack.read_bytes()).hexdigest(),
                    'restored_lfs_blobs': [{'original_git_oid': original_blob, 'lfs_oid': self.payload_sha, 'size': len(self.payload)}],
                    'lfs_objects': [{'oid': self.payload_sha, 'size': len(self.payload)}],
                    'regular_blob_bytes': sum(size for kind, size in meta.values() if kind == 'blob')}
        (provenance / 'manifest.json').write_text(json.dumps(document, indent=2) + '\n', encoding='utf-8')
        provenance_files = {'.gitlab-mirror/' + path.name: path.read_bytes() for path in provenance.iterdir()}
        self.provenance = self.commit(self.repo, provenance_files, message=b'Existing recovery metadata\n')
        self.git(self.repo, 'update-ref', 'refs/heads/mirror-provenance', self.provenance)
        document['provenance_commit'] = self.provenance
        (self.baseline / 'plan.json').write_text(json.dumps(document, indent=2) + '\n', encoding='utf-8')
        self.base_snapshot = self.baseline_snapshot()
        root_patch = mock.patch.object(mirror, 'ROOT', self.source)
        root_patch.start()
        self.addCleanup(root_patch.stop)

    @staticmethod
    def git(repository, *args, input=None):
        return subprocess.check_output(['git', '-C', str(repository), *args], env=mirror.ENV,
                                       input=input, stderr=subprocess.DEVNULL,
                                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))

    def blob(self, repository, raw):
        return self.git(repository, 'hash-object', '-w', '--stdin', input=raw).decode().strip()

    def tree(self, repository, files):
        groups = {}
        for name, raw in files.items():
            part, slash, rest = name.partition('/')
            if slash:
                groups.setdefault(part, {})[rest] = raw
            else:
                groups[part] = raw
        rows = []
        for name, value in groups.items():
            if isinstance(value, dict):
                mode, kind, oid = '040000', 'tree', self.tree(repository, value)
            else:
                mode, kind, oid = '100644', 'blob', self.blob(repository, value)
            rows.append(f'{mode} {kind} {oid}\t{name}'.encode() + b'\0')
        return self.git(repository, 'mktree', '-z', input=b''.join(rows)).decode().strip()

    def commit(self, repository, files, *parents, message=b'New fixture commit\n', extra=b''):
        tree = self.tree(repository, files)
        raw = (f'tree {tree}\n'.encode() + b''.join(f'parent {parent}\n'.encode() for parent in parents)
               + b'author Mirror regression <fixture@localhost> 946684800 +0000\n'
               + b'committer Mirror regression <fixture@localhost> 946684800 +0000\n' + extra + b'\n' + message)
        return self.git(repository, 'hash-object', '-t', 'commit', '-w', '--stdin', input=raw).decode().strip()

    def tag_object(self, repository, target, name, annotation):
        raw = (f'object {target}\ntype commit\ntag {name}\n'.encode()
               + b'tagger Mirror regression <fixture@localhost> 946684800 +0000\n\n' + annotation)
        return self.git(repository, 'mktag', input=raw).decode().strip()

    def checkout(self):
        self.git(self.source, 'read-tree', '--reset', '-u', 'refs/heads/main')

    def advance(self, files, *parents, extra=b''):
        oid = self.commit(self.source, files, *(parents or (self.native,)), extra=extra)
        self.git(self.source, 'update-ref', 'refs/heads/main', oid)
        self.checkout()
        return oid

    def source_snapshot(self):
        return {'refs': self.git(self.source, 'for-each-ref', '--format=%(refname) %(objectname)'),
                'index': (self.source / '.git/index').read_bytes(),
                'config': (self.source / '.git/config').read_bytes()}

    def baseline_snapshot(self):
        # This is a fixed tiny synthetic fixture, not a scan of the real stores.
        return {path.relative_to(self.baseline).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
                for path in self.baseline.rglob('*') if path.is_file()}

    def append(self, name='append', *, transaction_error=False):
        work = self.source / '_work' / name
        before = self.source_snapshot()
        real_check, real_run = subprocess.check_output, subprocess.run
        self.failed_transactions = 0
        forbidden = {'lfs', 'migrate', 'push', 'fetch', 'clone', 'ls-remote', 'remote'}
        def checked_call(function, arguments, **kwargs):
            words = [str(word) for word in arguments]
            self.assertEqual(words[0], 'git', 'Only local Git object operations belong to append')
            self.assertFalse(forbidden.intersection(words), words)
            if transaction_error and 'update-ref' in words and '--stdin' in words:
                self.failed_transactions += 1
                raise subprocess.CalledProcessError(1, words)
            return function(arguments, **kwargs)
        shim = SimpleNamespace(check_output=lambda args, **kw: checked_call(real_check, args, **kw),
                               run=lambda args, **kw: checked_call(real_run, args, **kw),
                               CalledProcessError=subprocess.CalledProcessError, DEVNULL=subprocess.DEVNULL,
                               PIPE=subprocess.PIPE, TimeoutExpired=subprocess.TimeoutExpired,
                               CREATE_NO_WINDOW=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        try:
            with mock.patch.object(mirror, 'subprocess', shim):
                document = mirror.append(work, self.baseline)
            return work, document
        finally:
            self.assertEqual(self.source_snapshot(), before, 'Append mutated source refs/index/config')
            self.assertEqual(self.baseline_snapshot(), self.base_snapshot, 'Append mutated its frozen baseline or held LFS payload')

    def assert_refused(self, name='refused'):
        with self.assertRaises((RuntimeError, subprocess.CalledProcessError, ValueError)):
            self.append(name)
        repository = self.source / '_work' / name / 'mirror.git'
        if repository.is_dir():
            self.assertEqual(mirror.refs(repository), {}, 'A refused preparation published private refs')

    @staticmethod
    def mapping(work):
        return dict(line.split(',') for line in (work / 'commit-map.csv').read_text().splitlines())

    def tree_entries(self, repository, commit):
        result = {}
        for row in self.git(repository, 'ls-tree', '-r', '-z', commit).split(b'\0'):
            if row:
                metadata, name = row.split(b'\t', 1)
                result[name] = tuple(metadata.split())
        return result

    def test_append_preserves_identity_prefix_ordered_merge_and_annotated_tags(self):
        side_files = self.initial_files | {'feature.txt': b'Original synthetic side branch.\n'}
        side = self.commit(self.source, side_files, self.identity, message=b'Side branch\n')
        self.git(self.source, 'update-ref', 'refs/heads/feature', side)
        first_files = dict(self.native_files)
        del first_files['replace-dir/leaf.txt']
        first_files.update({'base.txt': b'Changed ordinary text.\n',
                            'new ordinary/name with spaces.txt': b'Original new nested file.\n',
                            'replace-dir': b'Ordinary file replacing the prior directory.\n'})
        first = self.commit(self.source, first_files, self.native, message=b'First appended commit\n')
        merge_files = first_files | {'feature.txt': side_files['feature.txt']}
        merge = self.advance(merge_files, first, side, extra=b'encoding ISO-8859-1\nextra-header original \xe9\n continuation\n')
        new_tag = self.tag_object(self.source, merge, 'next-release', b'Original new annotation.\n')
        self.git(self.source, 'update-ref', 'refs/tags/next-release', new_tag)
        work, document = self.append()
        mapping = self.mapping(work)
        converted = document['converted_refs']['refs/heads/main']
        self.assertEqual(mapping.get(self.native, self.native), self.converted)
        self.assertEqual(document['converted_refs']['refs/tags/release'], self.converted_tag)
        self.assertEqual(document['converted_refs']['refs/heads/feature'], mapping.get(side, side))
        self.assertEqual(document['source_refs'], mirror.refs(self.source))
        self.assertIn('incremental_append', document)
        actual = self.git(work / 'mirror.git', 'cat-file', 'commit', converted)
        source = self.git(self.source, 'cat-file', 'commit', merge)
        tree = actual.split(b'\n', 1)[0].split()[1]
        expected = source.replace(source.split(b'\n', 1)[0], b'tree ' + tree, 1)
        for parent in (first, side):
            expected = expected.replace(f'parent {parent}\n'.encode(),
                                        f'parent {mapping.get(parent, parent)}\n'.encode(), 1)
        self.assertEqual(actual, expected, 'Only tree and ordered parent OIDs may change')
        self.assertEqual(self.git(work / 'mirror.git', 'show', converted + ':.gitattributes'), self.converted_attrs)
        self.assertEqual(self.git(work / 'mirror.git', 'show', converted + ':large.bin'), self.pointer)
        self.assertEqual(self.git(work / 'mirror.git', 'show', converted + ':base.txt'), first_files['base.txt'])
        expected_entries = self.tree_entries(self.source, merge)
        old_entries = self.tree_entries(self.repo, self.converted)
        expected_entries[b'.gitattributes'] = old_entries[b'.gitattributes']
        expected_entries[b'large.bin'] = old_entries[b'large.bin']
        self.assertEqual(self.tree_entries(work / 'mirror.git', converted), expected_entries,
                         'Every ordinary path/mode/blob must survive the projected merge tree')
        actual_tag = self.git(work / 'mirror.git', 'cat-file', 'tag', document['converted_refs']['refs/tags/next-release'])
        expected_tag = self.git(self.source, 'cat-file', 'tag', new_tag).replace(
            f'object {merge}\n'.encode(), f'object {converted}\n'.encode(), 1)
        self.assertEqual(actual_tag, expected_tag)
        self.assertEqual(mirror.refs(work / 'mirror.git'), document['converted_refs'] | {
            'refs/heads/mirror-provenance': document['provenance_commit']})

    def test_append_standalone_recovery_preserves_old_and_new_original_ids(self):
        new = self.advance(self.native_files | {'base.txt': b'New recoverable source.\n'})
        work, document = self.append()
        repository = work / 'mirror.git'
        standalone = self.folder / 'standalone.git'
        self.git(self.source, 'init', '--bare', '--quiet', str(standalone))
        expected_refs = document['converted_refs'] | {'refs/heads/mirror-provenance': document['provenance_commit']}
        pack = self.git(repository, 'pack-objects', '--stdout', '--revs',
                        input=('\n'.join(expected_refs.values()) + '\n').encode())
        self.git(standalone, 'index-pack', '--stdin', input=pack)
        for ref, oid in expected_refs.items():
            self.git(standalone, 'update-ref', ref, oid)
        self.assertFalse((standalone / 'objects/info/alternates').exists())
        missing = subprocess.run(['git', '-C', str(standalone), 'cat-file', '-e', new],
                                 env=mirror.ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                 creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        self.assertNotEqual(missing.returncode, 0, 'The recovery control must lack the rewritten native commit')
        metadata = self.folder / 'exported-metadata'
        metadata.mkdir()
        for path in (work / 'provenance').iterdir():
            (metadata / path.name).write_bytes(self.git(repository, 'show',
                document['provenance_commit'] + ':.gitlab-mirror/' + path.name))
        spec = importlib.util.spec_from_file_location('append_actual_restoration', metadata / 'restore_gitlab_history.py')
        restore = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(restore)
        run = restore.run
        def fixed_storage(repository, *args, **kwargs):
            if args == ('lfs', 'env'):
                return ('LocalMediaDir=' + str(self.media.resolve()) + '\n').encode()
            return run(repository, *args, **kwargs)
        def hidden(function, arguments, **kwargs):
            kwargs.setdefault('creationflags', getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            return function(arguments, **kwargs)
        hidden_process = SimpleNamespace(
            check_output=lambda args, **kw: hidden(subprocess.check_output, args, **kw),
            run=lambda args, **kw: hidden(subprocess.run, args, **kw), DEVNULL=subprocess.DEVNULL)
        with (mock.patch.object(restore, 'run', fixed_storage),
              mock.patch.object(restore, 'subprocess', hidden_process), mock.patch('builtins.print')):
            restore.recover(standalone, metadata, fetch_lfs=False)
        self.assertEqual(mirror.refs(standalone), expected_refs)
        for ref, oid in document['source_refs'].items():
            recovered = 'refs/recovered-source/' + ref.removeprefix('refs/')
            self.assertEqual(self.git(standalone, 'rev-parse', recovered).decode().strip(), oid)
        old_ids = set((self.baseline / 'provenance/original-object-ids.txt').read_text().splitlines())
        new_ids = set((metadata / 'original-object-ids.txt').read_text().splitlines())
        self.assertLessEqual(old_ids, new_ids)
        checked = self.git(standalone, 'cat-file', '--batch-check=%(objectname) %(objecttype)',
                           input=('\n'.join(sorted(new_ids)) + '\n').encode())
        self.assertNotIn(b' missing', checked)

    def test_append_refs_only_new_annotated_tag_retains_normal_plan_and_old_mapping(self):
        tag = self.tag_object(self.source, self.native, 'source-snapshot', b'New annotation on the held source tip.\n')
        self.git(self.source, 'update-ref', 'refs/tags/source-snapshot', tag)
        work, document = self.append('tag-only')
        self.assertEqual(document['schema'], 'byzantine_gitlab_mirror/1')
        self.assertEqual(document['source_refs'], mirror.refs(self.source))
        self.assertEqual(document['incremental_append']['appended_commits'], 0)
        self.assertEqual(self.mapping(work), self.mapping(self.baseline))
        for ref, oid in self.converted_refs.items():
            self.assertEqual(document['converted_refs'][ref], oid)
        self.assertEqual(json.loads((work / 'plan.json').read_text()), document)
        expected_manifest = dict(document)
        expected_manifest.pop('provenance_commit')
        self.assertEqual(json.loads((work / 'provenance/manifest.json').read_text()), expected_manifest)
        converted_tag = document['converted_refs']['refs/tags/source-snapshot']
        expected_tag = self.git(self.source, 'cat-file', 'tag', tag).replace(
            f'object {self.native}\n'.encode(), f'object {self.converted}\n'.encode(), 1)
        self.assertEqual(self.git(work / 'mirror.git', 'cat-file', 'tag', converted_tag), expected_tag)

    def test_append_reuses_covered_pointer_without_new_payload_copy(self):
        files = dict(self.native_files)
        del files['large.bin']
        files['renamed.bin'] = self.payload
        self.advance(files)
        work, document = self.append()
        head = document['converted_refs']['refs/heads/main']
        self.assertEqual(self.git(work / 'mirror.git', 'show', head + ':renamed.bin'), self.pointer)
        self.assertEqual(document['lfs_objects'], [{'oid': self.payload_sha, 'size': len(self.payload)}])
        self.assertEqual(document['restored_lfs_blobs'], json.loads((self.baseline / 'plan.json').read_text())['restored_lfs_blobs'])
        self.assertFalse((work / 'mirror.git/lfs/objects').exists(), 'Append must reuse the held store, not copy payloads')

    def test_append_rejects_pointer_rename_without_effective_lfs_attributes(self):
        files = dict(self.native_files)
        del files['large.bin']
        files['renamed.dat'] = self.payload
        self.advance(files)
        self.assert_refused()

    def test_append_rejects_new_large_blob_and_new_unheld_pointer(self):
        self.advance(self.native_files | {'new.dat': b'New unsupported large fixture.\n' * 32})
        with mock.patch.object(mirror, 'APPEND_BLOB_LIMIT', 256):
            self.assert_refused('new-large')
        self.advance(self.native_files | {'new.dat': (
            'version https://git-lfs.github.com/spec/v1\noid sha256:' + 'f' * 64 + '\nsize 1\n').encode()})
        self.assert_refused('new-pointer')

    def test_append_rejects_new_raw_content_at_lfs_path_and_attribute_changes(self):
        self.advance(self.native_files | {'large.bin': b'Unconverted replacement.\n'})
        self.assert_refused('raw-lfs')
        self.advance(self.native_files | {'.gitattributes': b'*.txt text\n*.dat filter=lfs\n'})
        self.assert_refused('changed-attributes')
        self.advance(self.native_files | {'nested/.gitattributes': b'*.dat filter=lfs diff=lfs merge=lfs -text\n'})
        self.assert_refused('new-nested-lfs-attributes')
        self.advance(self.native_files | {'nested/.lfsconfig': b'[lfs]\nurl = https://invalid.example/\n'})
        self.assert_refused('new-nested-lfsconfig')
        self.advance(self.native_files | {'.lfsconfig': b'[lfs]\nurl = https://invalid.example/\n'})
        self.assert_refused('new-lfsconfig')

    def test_append_replays_nested_non_lfs_attributes_exactly(self):
        nested = b'# Exact bytes.\n* -text\n*.map binary\n'
        files = self.native_files | {'nested/.gitattributes': nested, 'nested/fixture.map': b'\x00map\r\n'}
        merge = self.advance(files)
        changed = dict(files)
        changed['nested/.gitattributes'] = nested + b'*.json -text whitespace=cr-at-eol\n'
        head = self.advance(changed, merge)
        work, document = self.append('nested-attributes')
        converted = document['converted_refs']['refs/heads/main']
        self.assertEqual(self.git(work / 'mirror.git', 'show', converted + ':nested/.gitattributes'),
                         changed['nested/.gitattributes'])
        self.assertEqual(self.git(work / 'mirror.git', 'show', converted + ':.gitattributes'), self.converted_attrs)
        self.assertEqual(self.git(work / 'mirror.git', 'show', converted + ':large.bin'), self.pointer)
        self.assertEqual(document['incremental_append']['appended_commits'], 2)
        self.assertEqual(document['source_refs']['refs/heads/main'], head)

    def test_append_rejects_nested_attributes_that_strand_a_held_pointer(self):
        files = dict(self.native_files)
        files['sub/large.bin'] = files.pop('large.bin')
        files['sub/.gitattributes'] = b'* -text -filter\n'
        self.advance(files)
        self.assert_refused('nested-strands-pointer')

    def test_append_rejects_changed_old_tag_removed_ref_and_rewound_branch(self):
        other = self.tag_object(self.source, self.native, 'release', b'Changed annotation on the same commit.\n')
        self.git(self.source, 'update-ref', 'refs/tags/release', other)
        self.assert_refused('changed-tag')
        self.git(self.source, 'update-ref', 'refs/tags/release', self.tag)
        self.git(self.source, 'update-ref', '-d', 'refs/heads/feature')
        self.assert_refused('removed-ref')
        self.git(self.source, 'update-ref', 'refs/heads/feature', self.identity)
        self.git(self.source, 'update-ref', 'refs/heads/main', self.identity)
        self.checkout()
        self.assert_refused('rewound-main')

    def test_append_rejects_unrelated_root_and_signed_rewrite(self):
        unrelated = self.commit(self.source, self.initial_files, message=b'New unrelated root\n')
        self.git(self.source, 'update-ref', 'refs/heads/unrelated', unrelated)
        self.assert_refused('unrelated-root')
        self.git(self.source, 'update-ref', '-d', 'refs/heads/unrelated')
        self.advance(self.native_files | {'base.txt': b'Signed source.\n'},
                     extra=b'gpgsig -----BEGIN PGP SIGNATURE-----\n fixture\n -----END PGP SIGNATURE-----\n')
        self.assert_refused('signed-commit')
        self.advance(self.native_files | {'base.txt': b'Merge-tag source.\n'},
                     extra=b'mergetag object ' + self.native.encode() + b'\n type commit\n tag fixture\n\n')
        self.assert_refused('mergetag-commit')
        new = self.advance(self.native_files | {'base.txt': b'Unsigned new source.\n'})
        signed_tag = self.tag_object(self.source, new, 'signed-release',
            b'Original annotation.\n-----BEGIN PGP SIGNATURE-----\nfixture\n-----END PGP SIGNATURE-----\n')
        self.git(self.source, 'update-ref', 'refs/tags/signed-release', signed_tag)
        self.assert_refused('signed-tag')

    def test_append_refuses_missing_parent_and_ambiguous_source_graph_modes(self):
        self.advance(self.native_files | {'base.txt': b'Missing parent.\n'}, 'f' * 40)
        self.assert_refused('missing-parent')
        self.git(self.source, 'update-ref', 'refs/heads/main', self.native)
        self.checkout()
        self.git(self.source, 'update-ref', 'refs/replace/' + self.native, self.identity)
        self.assert_refused('replace-ref')
        self.git(self.source, 'update-ref', '-d', 'refs/replace/' + self.native)
        shallow = self.source / '.git/shallow'
        shallow.write_text(self.native + '\n', encoding='ascii')
        try:
            self.assert_refused('shallow-source')
        finally:
            shallow.unlink()
        self.git(self.source, 'config', 'remote.fixture.promisor', 'true')
        try:
            self.assert_refused('promisor-source')
        finally:
            self.git(self.source, 'config', '--unset', 'remote.fixture.promisor')
        grafts = self.source / '.git/info/grafts'
        grafts.write_text(self.native + '\n', encoding='ascii')
        try:
            self.assert_refused('grafted-source')
        finally:
            grafts.unlink()

    def test_append_over_frozen_snapshot_then_consolidate_drops_baseline_link(self):
        captured = self.advance(self.native_files | {'base.txt': b'Snapshot source.\n'})
        snapshot = mirror.snapshot_source(self.source / '_work' / 'append-source.git')
        # A later commit in the live checkout must not reach this append or its bookend.
        self.advance(self.native_files | {'base.txt': b'Committed after the snapshot.\n'}, captured)
        work = self.source / '_work' / 'append'
        document = mirror.append(work, self.baseline, snapshot)
        self.assertEqual(document['source_refs']['refs/heads/main'], captured)
        self.assertEqual(self.baseline_snapshot(), self.base_snapshot)
        record = mirror.consolidate(work)
        self.assertGreater(record['own_objects_packed'], 0)
        repository = work / 'mirror.git'
        alternates = (repository / 'objects/info/alternates').read_bytes().decode().splitlines()
        self.assertEqual(alternates, [str((self.source / '.git/objects').resolve()).replace('\\', '/')])
        expected = document['converted_refs'] | {'refs/heads/mirror-provenance': document['provenance_commit']}
        moved = self.baseline.with_name('baseline-moved')
        self.baseline.rename(moved)
        try:
            self.assertEqual(mirror.refs(repository), expected)
            ids = mirror.objects(repository, list(expected.values()))
            checked = self.git(repository, 'cat-file', '--batch-check=%(objectname) %(objecttype)',
                               input=('\n'.join(sorted(ids)) + '\n').encode())
            self.assertNotIn(b' missing', checked)
        finally:
            moved.rename(self.baseline)

    def test_append_late_transaction_failure_publishes_no_partial_refs(self):
        self.advance(self.native_files | {'base.txt': b'Late transaction refusal.\n'})
        with self.assertRaises((RuntimeError, subprocess.CalledProcessError)):
            self.append('transaction-failed', transaction_error=True)
        self.assertEqual(self.failed_transactions, 1, 'The injected fault must be the final real ref transaction')
        repository = self.source / '_work/transaction-failed/mirror.git'
        self.assertTrue(repository.is_dir(), 'The injected refusal must reach the real final ref transaction')
        self.assertEqual(mirror.refs(repository), {})

    def worktree_state(self):
        files = {}
        for path in sorted(self.source.rglob('*')):
            relative = path.relative_to(self.source).as_posix()
            if path.is_file() and not relative.startswith(('.git/', '_work/')):
                files[relative] = (path.read_bytes(), path.stat().st_mtime_ns)
        store = self.source / '.git/objects'
        return files, sorted(path.relative_to(store).as_posix() for path in store.rglob('*') if path.is_file())

    def test_worktree_backup_captures_policy_without_writing_the_checkout(self):
        (self.source / 'base.txt').write_bytes(b'Uncommitted edit.\n')
        (self.source / 'replace-dir/leaf.txt').unlink()
        (self.source / 'notes.md').write_bytes(b'New untracked note.\n')
        (self.source / 'render.png').write_bytes(b'png bytes')
        (self.source / 'big.dat').write_bytes(b'x' * 200)
        (self.source / '.gitattributes').write_bytes(self.native_attrs + b'*.md text\n')
        (self.source / 'large.bin').write_bytes(b'Edited raw payload at the LFS path.\n')
        (self.source / 'staged.txt').write_bytes(b'Staged by another session.\n')
        self.git(self.source, 'add', 'staged.txt')
        nested = self.source / 'nested'
        nested.mkdir()
        self.git(nested, 'init', '--quiet')
        (nested / 'inner.txt').write_bytes(b'Inner repository file.\n')
        before, state = self.source_snapshot(), self.worktree_state()
        store = mirror.backup_store()
        with mock.patch.object(mirror, 'BACKUP_FILE_LIMIT', 100):
            capture = mirror.capture_worktree(store)
        summary = mirror.convert_worktree(store, self.baseline, capture, '20261210')
        self.assertEqual(self.source_snapshot(), before, 'Capture wrote the checkout refs/index/config')
        self.assertEqual(self.worktree_state(), state, 'Capture wrote working files or the native object store')
        self.assertEqual(self.baseline_snapshot(), self.base_snapshot)
        commit = mirror.refs(store)['refs/heads/backup/worktree-20261210']
        self.assertEqual(summary['commit'], commit)
        self.assertEqual(self.git(store, 'rev-parse', commit + '^').decode().strip(), self.converted)
        entries = self.tree_entries(store, commit)
        content = lambda path: self.git(store, 'cat-file', 'blob', entries[path][2].decode())
        self.assertEqual(content(b'base.txt'), b'Uncommitted edit.\n')
        self.assertEqual(content(b'notes.md'), b'New untracked note.\n')
        self.assertEqual(content(b'staged.txt'), b'Staged by another session.\n')
        self.assertEqual(content(b'.gitattributes'), self.converted_attrs)
        self.assertEqual(content(b'large.bin'), self.pointer)
        for absent in (b'replace-dir/leaf.txt', b'render.png', b'big.dat', b'nested/inner.txt'):
            self.assertNotIn(absent, entries)
        reasons = {json.loads(line)['path']: json.loads(line)['reason']
                   for line in content(b'.worktree-backup/excluded.jsonl').decode().splitlines()}
        self.assertEqual(reasons, {'render.png': 'render-scene-or-binary', 'big.dat': 'over-file-limit',
                                   'nested/': 'nested-repository', '.gitattributes': 'attribute-policy',
                                   'large.bin': 'lfs-path'})
        manifest = json.loads(content(b'.worktree-backup/manifest.json'))
        self.assertEqual((manifest['native_head'], manifest['converted_parent']), (self.native, self.converted))

    def test_worktree_backup_over_budget_refuses_before_hashing(self):
        (self.source / 'notes.md').write_bytes(b'n' * 64)
        before = self.source_snapshot()
        store = mirror.backup_store()
        with mock.patch.object(mirror, 'BACKUP_TOTAL_LIMIT', 10), self.assertRaises(RuntimeError):
            mirror.capture_worktree(store)
        self.assertEqual(self.source_snapshot(), before)
        self.assertEqual(mirror.refs(store), {})
        blob = hashlib.sha1(b'blob 64\0' + b'n' * 64).hexdigest()
        self.assertFalse((store / 'objects' / blob[:2] / blob[2:]).exists())

    def test_worktree_backup_publish_creates_dated_branch_and_keeps_newest_seven(self):
        # Local bare repositories stand in for the hosts; no network or LFS.
        (self.source / 'notes.md').write_bytes(b'Note.\n')
        store = mirror.backup_store()
        mirror.convert_worktree(store, self.baseline, mirror.capture_worktree(store), '20261210')
        hosts = {'github': self.folder / 'github.git', 'gitlab': self.folder / 'gitlab.git'}
        for remote in hosts.values():
            self.git(self.folder, 'init', '--bare', '--quiet', str(remote))
        self.git(self.repo, 'push', '--quiet', str(hosts['github']), 'main', 'feature')
        old = [f'202611{day:02d}' for day in range(20, 28)]
        for day in old:
            self.git(hosts['github'], 'update-ref', mirror.BACKUP_REF + day, self.converted)
        self.git(hosts['github'], 'update-ref', 'refs/heads/backup/keep-me', self.converted)
        configure = lambda repository, host: self.git(
            repository, 'config', 'remote.' + mirror.HOSTS[host]['remote'] + '.url', str(hosts[host]))
        with mock.patch.object(mirror, 'remote_project', lambda host: None), \
                mock.patch.object(mirror, 'configure_remote', configure):
            result = mirror.publish_worktree_backup(store, self.baseline, '20261210', ['github', 'gitlab'])
            again = mirror.publish_worktree_backup(store, self.baseline, '20261210', ['github'])
        heads = mirror.refs(hosts['github'])
        dated = sorted(ref for ref in heads if mirror.BACKUP_NAME.match(ref))
        self.assertEqual(dated, sorted([mirror.BACKUP_REF + day for day in old[-6:]] + [mirror.BACKUP_REF + '20261210']))
        self.assertEqual(heads['refs/heads/backup/worktree-20261210'], mirror.refs(store)[mirror.BACKUP_REF + '20261210'])
        self.assertEqual((heads['refs/heads/main'], heads['refs/heads/feature'], heads['refs/heads/backup/keep-me']),
                         (self.converted, self.identity, self.converted))
        self.assertEqual(result['github']['status'], 'published')
        self.assertEqual(result['github']['deleted'], [mirror.BACKUP_REF + day for day in old[1::-1]])
        self.assertEqual(result['gitlab']['status'], 'skipped')
        self.assertEqual(mirror.refs(hosts['gitlab']), {})
        self.assertEqual((again['github']['status'], again['github']['deleted']), ('published', []))


if __name__ == '__main__':
    unittest.main()
