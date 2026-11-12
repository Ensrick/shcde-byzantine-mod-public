"""Offline publisher regression: real helper and Git object graph; remote/LFS are fakes.

No real glab, remote fetch/push, LFS upload, canonical repository edits or large
objects. The adjacent gitlab_mirror.py is the exact private maintained-source
candidate. After integration, this test can remain beside that maintained helper.
"""
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

HELPER = Path(__file__).with_name('gitlab_mirror.py')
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
            source_refs={'refs/heads/main': self.head}, provenance_commit=self.provenance)
        self.remote = {
            'refs/heads/main': self.base,
            'refs/heads/feature': self.base,
            'refs/tags/release': self.tag,
            'refs/heads/mirror-provenance': self.old_provenance,
            'refs/heads/unrelated': self.unrelated,
        }
        self.events = []
        self.after_lfs = None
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
        if command[0] == 'glab':
            self.assertEqual(command[1:3], ('api', 'projects/ensrick7%2Fshcde-byzantine-mod'))
            return json.dumps(dict(visibility='private', path_with_namespace=mirror.PROJECT,
                                   lfs_enabled=True)).encode()
        self.assertEqual(command[:3], ('git', '-C', str(self.repo)))
        operation = command[3]
        self.assertNotIn(operation, ('fetch', 'push', 'clone', 'remote'))
        if operation == 'ls-remote':
            self.assertIn('gitlab', command)
            patterns = command[command.index('gitlab') + 1:]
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
        if command[3:7] == ('lfs', 'push', '--all', 'gitlab'):
            self.assertEqual(len(command), 7)
            self.events.append(('lfs', command))
            if self.after_lfs is not None:
                self.after_lfs()
            return SimpleNamespace(returncode=0)
        self.assertEqual(command[3:6], ('push', '--progress', 'gitlab'))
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

    def assert_refused_before_upload(self, message):
        with self.assertRaisesRegex(RuntimeError, message):
            mirror.publish(self.work)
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


if __name__ == '__main__':
    unittest.main()
