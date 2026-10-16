"""Small isolated fixtures only: no renders, giant buffers or production pruning."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import storage_retention as storage


class RetentionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='preview-retention-')
        self.repo = Path(self.temp.name).resolve()
        self.out = self.repo / 'runtime' / 'preview' / 'out'
        self.out.mkdir(parents=True)
        self.git('init', '-q')
        (self.repo / '.gitignore').write_text('out/\n', encoding='utf-8')
        self.current = self.out / 'fixture' / 'frames'
        self.finished(self.current)

    def tearDown(self):
        self.temp.cleanup()

    def git(self, *args):
        return subprocess.run(['git', '-C', str(self.repo), *args], check=True,
                              capture_output=True).stdout

    def finished(self, path):
        group = path / 'idle'
        group.mkdir(parents=True)
        (group / 'frame.png').write_bytes(b'png')
        (group / 'frame_m.png').write_bytes(b'mask')
        (group / 'frames.json').write_text(json.dumps({
            'finish': {'shadow_alpha': 149},
            'frames': [{'image': 'frame.png', 'mask': 'frame_m.png'}]}), encoding='utf-8')
        (group / 'clipping.json').write_text('[]', encoding='utf-8')

    def backup(self, version):
        path = self.current.with_name(f'frames.bak.v{version}')
        path.mkdir()
        (path / 'old.png').write_bytes(str(version).encode())
        return path

    def prune(self, **kwargs):
        return storage.prune_backups(self.current, 'frames', repo=self.repo,
                                     out_root=self.out, verified_success=True, **kwargs)

    def test_keeps_two_newest_generations(self):
        copies = [self.backup(n) for n in range(1, 5)]
        result = self.prune()
        self.assertEqual(result['status'], 'ok')
        self.assertEqual([p.exists() for p in copies], [False, False, True, True])

    def test_exact_two_gib_and_two_copy_boundary_without_allocating(self):
        self.assertEqual(storage.retained_versions([(3, storage.GIB), (2, storage.GIB), (1, 1)]),
                         ([3, 2], 2 * storage.GIB))
        self.assertEqual(storage.retained_versions([(3, 2 * storage.GIB + 1), (2, 2 * storage.GIB), (1, 1)]),
                         ([2], 2 * storage.GIB))
        self.assertEqual(storage.retained_versions([(4, 1), (3, 1), (2, 1), (1, 1)])[0], [4, 3])

    def test_repeated_generation_never_reuses_pruned_low_version(self):
        parent = self.current.parent
        for version in range(1, 7):
            self.assertEqual(storage.next_backup_version(parent, 'frames'), version)
            newest = self.backup(version)
            result = self.prune()
            self.assertEqual(result['status'], 'ok')
            self.assertTrue(newest.exists())
            self.assertEqual({p.name for p in parent.glob('frames.bak.v*')},
                             {f'frames.bak.v{n}' for n in range(max(1, version - 1), version + 1)})

    def test_total_budget_is_enforced_on_real_tiny_files(self):
        copies = [self.backup(n) for n in range(1, 5)]
        with patch.object(storage, 'MAX_BYTES', 1):
            result = self.prune()
        self.assertEqual(result['kept_bytes'], 1)
        self.assertEqual([p.exists() for p in copies], [False, False, False, True])

    def test_failed_generation_never_prunes(self):
        copies = [self.backup(n) for n in range(1, 4)]
        result = storage.prune_backups(self.current, 'frames', repo=self.repo,
                                      out_root=self.out, verified_success=False)
        self.assertEqual(result['status'], 'generation_not_verified')
        self.assertTrue(all(p.exists() for p in copies))

    def test_missing_or_invalid_current_keeps_every_backup(self):
        copies = [self.backup(n) for n in range(1, 4)]
        (self.current / 'idle' / 'frame.png').unlink()
        self.assertEqual(self.prune()['status'], 'skipped_unsafe_family')
        self.assertTrue(all(p.exists() for p in copies))

    def test_current_clipping_refuses_pruning(self):
        copies = [self.backup(n) for n in range(1, 4)]
        (self.current / 'idle' / 'clipping.json').write_text('[{"bad":true}]', encoding='utf-8')
        self.assertEqual(self.prune()['status'], 'skipped_unsafe_family')
        self.assertTrue(all(p.exists() for p in copies))

    def test_source_or_unexpected_asset_skips_entire_family(self):
        for extension in ('.blend', '.dat', '.dll', '.zip'):
            with self.subTest(extension=extension):
                folder = self.backup(1)
                unexpected = folder / ('source' + extension)
                unexpected.write_bytes(b'source')
                self.assertEqual(self.prune()['status'], 'skipped_unsafe_family')
                self.assertTrue(unexpected.exists())
                unexpected.unlink()
                (folder / 'old.png').unlink()
                folder.rmdir()

    def test_tracked_even_unchanged_file_preserves_family(self):
        copies = [self.backup(n) for n in range(1, 4)]
        self.git('add', '-f', '--', str(copies[0] / 'old.png'))
        self.assertEqual(self.prune()['status'], 'skipped_unsafe_family')
        self.assertTrue(all(p.exists() for p in copies))

    def test_dirty_unignored_file_preserves_family(self):
        copies = [self.backup(n) for n in range(1, 4)]
        (self.repo / '.gitignore').write_text('', encoding='utf-8')
        self.assertEqual(self.prune()['status'], 'skipped_unsafe_family')
        self.assertTrue(all(p.exists() for p in copies))

    def test_escape_or_unrecognized_family_is_refused(self):
        with self.assertRaises(storage.UnsafeOutput):
            storage.confined(self.repo / 'outside', self.out)
        result = storage.prune_backups(self.out / 'other' / 'source', 'frames',
                                      verified_success=True, repo=self.repo, out_root=self.out)
        self.assertEqual(result['status'], 'skipped_unsafe_family')

    def test_hardlink_is_refused(self):
        folder = self.backup(1)
        source = self.repo / 'source.png'
        source.write_bytes(b'keep')
        os.link(source, folder / 'linked.png')
        self.assertEqual(self.prune()['status'], 'skipped_unsafe_family')
        self.assertEqual(source.read_bytes(), b'keep')

    def test_directory_junction_descendant_is_refused(self):
        folder = self.backup(1)
        target = self.repo / 'external-source'
        target.mkdir()
        (target / 'keep.png').write_bytes(b'keep')
        link = folder / 'linked'
        if os.name == 'nt':
            import _winapi
            _winapi.CreateJunction(str(target), str(link))
            self.assertTrue(link.is_junction())
        else:
            link.symlink_to(target, target_is_directory=True)
        self.assertEqual(self.prune()['status'], 'skipped_unsafe_family')
        self.assertEqual((target / 'keep.png').read_bytes(), b'keep')

    def test_link_ancestor_is_refused(self):
        target = self.repo / 'external'
        target.mkdir()
        link = self.out / 'linked'
        if os.name == 'nt':
            import _winapi
            _winapi.CreateJunction(str(target), str(link))
            self.assertTrue(link.is_junction())
        else:
            link.symlink_to(target, target_is_directory=True)
        with self.assertRaises(storage.UnsafeOutput):
            storage.confined(link / 'frames', self.out)

    def test_atlas_requires_matching_roundtrip_hashes(self):
        current = self.out / 'units' / 'Fixture' / 'body_fixture'
        current.mkdir(parents=True)
        for name in ('page0.png', 'page0_m.png', 'frames.tsv'):
            (current / name).write_bytes(b'current')
        digest = hashlib.sha256(b'current').hexdigest()
        manifest = {'roundTrip': 'every crop read back identical', 'framesSha256': digest,
                    'pages': [{'name': 'page0.png', 'mask': 'page0_m.png',
                               'sha256': digest, 'maskSha256': digest}]}
        (current / 'manifest.json').write_text(json.dumps(manifest), encoding='utf-8')
        old = self.out / 'old' / 'Fixture'
        old.mkdir(parents=True)
        copies = []
        for version in range(1, 4):
            folder = old / f'body_fixture.bak.v{version}'
            folder.mkdir()
            (folder / 'old.png').write_bytes(b'old')
            copies.append(folder)
        (current / 'page0.png').write_bytes(b'corrupted')
        result = storage.prune_backups(current, 'atlas', verified_success=True,
                                       repo=self.repo, out_root=self.out)
        self.assertEqual(result['status'], 'skipped_unsafe_family')
        self.assertTrue(all(p.exists() for p in copies))
        (current / 'page0.png').write_bytes(b'current')
        result = storage.prune_backups(current, 'atlas', verified_success=True,
                                       repo=self.repo, out_root=self.out)
        self.assertEqual(result['status'], 'ok')
        self.assertEqual([p.exists() for p in copies], [False, True, True])

    def test_preview_preflight_uses_global_readonly_free_space_gate(self):
        with patch.object(storage, 'confined'), patch.object(Path, 'is_file', return_value=True), \
                patch.object(storage.subprocess, 'run') as run:
            storage.preflight(1.5, path=self.current)
        command = run.call_args.args[0]
        self.assertIn('Invoke-AIStorageMaintenance.ps1', command[6])
        self.assertEqual(command[-4:], ['-Mode', 'FreeSpace', '-RequiredGiB', '1.500000'])
        self.assertTrue(run.call_args.kwargs['check'])
        self.assertEqual(run.call_args.kwargs['creationflags'], getattr(subprocess, 'CREATE_NO_WINDOW', 0))

    def test_art_review_preflight_uses_global_check_and_review_caps(self):
        with patch.object(storage, 'confined') as confined, patch.object(Path, 'is_file', return_value=True), \
                patch.object(storage.subprocess, 'run') as run:
            storage.preflight(0.125)
        confined.assert_not_called()
        self.assertEqual(run.call_args.args[0][-4:], ['-Mode', 'Check', '-RequiredGiB', '0.125000'])

    def test_estimate_and_real_carrier_count_do_not_render(self):
        self.assertEqual(storage.frame_count('hoplite_b3', ['walk', 'idle']), 158)
        self.assertGreater(storage.render_estimate(158, 384, 384), 0.25)
        with self.assertRaises(storage.UnsafeOutput):
            storage.render_estimate(0, 384, 384)


if __name__ == '__main__':
    unittest.main()
