"""Real recovery file operations on tiny fixtures; never original art/game paths.

The original production receipt validator is the old RED witness. Raw images,
shadow files and process-state results below are named synthetic boundaries;
these tests establish preservation/refusal, not Blender output or art quality.
"""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import recover_stale_pilot as recovery

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location('original_export_support', HERE.parent / 'r164/export_support.py')
original = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(original)


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding='utf-8')


class Fixture:
    def __init__(self, root):
        self.root = root
        self.source = root / recovery.SOURCE
        self.source.mkdir(parents=True)
        pilot_frames = []
        for phase in range(64):
            pilot_frames.append(dict(phase_index=phase, horse_facing=3))
            for layer in ('lower', 'lower_m', 'upper', 'upper_m', 'composite'):
                (self.source / f'{phase:03d}_3_{layer}.png').write_bytes(b'synthetic-pilot')
        save(self.source / 'frames.json', dict(action='standing_aim_3', complete=False,
             input_sha256='1' * 64, frames=pilot_frames, raw_receipt_sha256='0' * 64))
        self.raw = root / recovery.RAW
        self.raw.mkdir(parents=True)
        self.raw_materialized = False
        digest = recovery.hashlib.sha256(b'synthetic-raw').hexdigest()
        raw_frames = []
        for phase in range(64):
            for facing in range(8):
                key = f'{phase:03d}_{facing}'
                images = {}
                for layer in ('lower', 'upper', 'lower_id', 'upper_id'):
                    path = self.raw / f'{key}_{layer}.png'
                    images[layer] = dict(path=path.name, sha256=digest)
                geometry = self.raw / (key + '.shadow.npz')
                raw_frames.append(dict(key=key, phase_index=phase, horse_facing=facing,
                                       images=images, shadow_geometry=geometry.name))
        save(self.raw / 'frames.json', dict(action='standing_aim_3', complete=True,
             input_sha256='1' * 64, frames=raw_frames))
        evidence = 'art/border_rider/production/r165/_work/progress.json'
        save(root / evidence, dict(state='stopped-needs-review', worker_pid=4321, child_pid=None,
             error='AssertionError: Wrong finished input receipt'))
        control = 'art/border_rider/production/r165/plan.json'
        save(root / control, dict(scope='synthetic frozen recipe boundary'))
        self.known = dict(schema='border-rider-known-stale-pilot/1', action='standing_aim_3',
             source=recovery.SOURCE, rawReceiptSha256=recovery.sha(self.raw / 'frames.json'),
             pilotReceiptSha256=recovery.sha(self.source / 'frames.json'),
             pilotFiles={p.name:dict(bytes=p.stat().st_size, sha256=recovery.sha(p)) for p in sorted(self.source.iterdir())},
             controls={control:recovery.sha(root / control)},
             evidence={evidence:dict(bytes=(root / evidence).stat().st_size, sha256=recovery.sha(root / evidence))})
        self.other = root / 'art/border_rider/production/r164/_work/finished/moving_aim_0/frames.json'
        self.other.parent.mkdir()
        self.other.write_bytes(b'protected-completed-action')
        self.tool = recovery.PilotRecovery(root, self.known, process_live=lambda pid: False)

    def apply(self):
        self.materialize_raw()
        plan = self.tool.snapshot()
        return self.tool.apply(plan, recovery.hashlib.sha256(recovery.canonical(plan)).hexdigest())

    def materialize_raw(self):
        if self.raw_materialized:
            return
        for frame in json.loads((self.raw / 'frames.json').read_bytes())['frames']:
            for image in frame['images'].values():
                (self.raw / image['path']).write_bytes(b'synthetic-raw')
            (self.raw / frame['shadow_geometry']).write_bytes(b'synthetic-shadow-presence-boundary')
        self.raw_materialized = True


class RecoveryChecks(unittest.TestCase):
    def setUp(self):
        work = HERE / '_work/tests'
        work.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=work)
        self.addCleanup(self.temp.cleanup)
        self.f = Fixture(Path(self.temp.name).resolve())

    def assert_original_unchanged(self):
        self.assertEqual(self.f.tool.inventory(self.f.source), self.f.known['pilotFiles'])
        self.assertEqual(self.f.other.read_bytes(), b'protected-completed-action')
        self.assertFalse((self.f.root / recovery.LOCK).exists())

    def test_original_production_path_is_red_then_recovery_requests_fresh_finish(self):
        with self.assertRaisesRegex(AssertionError, 'Wrong finished input receipt'):
            original.finished_receipt(self.f.source, self.f.raw / 'frames.json', 'synthetic-finisher')
        result = self.f.apply()
        archived = self.f.root / recovery.ARCHIVE
        self.assertTrue(result['pilotPreserved'])
        self.assertEqual(self.f.tool.inventory(archived / 'finished'), self.f.known['pilotFiles'])
        self.assertIsNone(original.finished_receipt(self.f.source, self.f.raw / 'frames.json', 'synthetic-finisher'))
        self.assertEqual(recovery.sha(self.f.raw / 'frames.json'), self.f.known['rawReceiptSha256'])
        self.assertEqual(self.f.other.read_bytes(), b'protected-completed-action')
        self.assertTrue((archived / 'restore-instructions.json').is_file())
        for relative, value in self.f.known['evidence'].items():
            self.assertEqual(recovery.sha(archived / 'evidence' / relative), value['sha256'])
        self.assertFalse((self.f.root / recovery.LOCK).exists())

    def test_plan_reads_without_archiving_or_mutating_art(self):
        plan = self.f.tool.snapshot()
        self.assertEqual(plan['pilotFiles'], 321)
        self.assert_original_unchanged()
        self.assertFalse((self.f.root / recovery.ARCHIVE).exists())

    def test_changed_pilot_is_refused(self):
        (self.f.source / '000_3_lower.png').write_bytes(b'foreign-change')
        with self.assertRaisesRegex(recovery.RecoveryRefused, 'inventory changed'):
            self.f.tool.snapshot()
        self.assertTrue(self.f.source.exists())

    def test_unknown_extra_file_is_refused(self):
        (self.f.source / 'foreign.bin').write_bytes(b'foreign')
        with self.assertRaisesRegex(recovery.RecoveryRefused, 'inventory changed'):
            self.f.tool.snapshot()

    def test_changed_raw_receipt_is_refused(self):
        (self.f.raw / 'frames.json').write_text('{}')
        with self.assertRaisesRegex(recovery.RecoveryRefused, 'raw receipt changed'):
            self.f.tool.snapshot()
        self.assert_original_unchanged()

    def test_changed_raw_pixel_is_refused_without_preservation_side_effects(self):
        self.f.materialize_raw()
        (self.f.raw / '000_0_lower.png').write_bytes(b'changed-raw')
        with self.assertRaisesRegex(recovery.RecoveryRefused, 'Raw image changed'):
            self.f.apply()
        self.assert_original_unchanged()
        self.assertFalse((self.f.root / recovery.ARCHIVE).exists())

    def test_live_worker_is_protected(self):
        self.f.tool.process_live = lambda pid: True
        with self.assertRaisesRegex(recovery.RecoveryRefused, 'worker is live'):
            self.f.tool.snapshot()
        self.assert_original_unchanged()

    def test_existing_worker_lock_is_protected(self):
        lock = self.f.root / recovery.LOCK
        lock.write_bytes(b'foreign-owner')
        with self.assertRaisesRegex(recovery.RecoveryRefused, 'Worker lock'):
            self.f.tool.snapshot()
        plan = dict(fixture='not a reviewed production plan')
        with self.assertRaises(FileExistsError):
            self.f.tool.apply(plan, recovery.hashlib.sha256(recovery.canonical(plan)).hexdigest())
        self.assertEqual(lock.read_bytes(), b'foreign-owner')

    def test_wrong_reviewed_plan_hash_is_refused(self):
        with self.assertRaisesRegex(recovery.RecoveryRefused, 'plan hash differs'):
            self.f.tool.apply(self.f.tool.snapshot(), '0' * 64)
        self.assert_original_unchanged()

    def test_changed_failure_evidence_is_refused(self):
        path = self.f.root / next(iter(self.f.known['evidence']))
        path.write_bytes(b'new-worker-state')
        with self.assertRaisesRegex(recovery.RecoveryRefused, 'evidence changed'):
            self.f.tool.snapshot()
        self.assert_original_unchanged()

    def test_partial_preservation_failure_keeps_original_and_blocks_retry(self):
        with patch.object(recovery.shutil, 'copyfile', side_effect=OSError('injected-copy-failure')):
            with self.assertRaisesRegex(OSError, 'injected-copy-failure'):
                self.f.apply()
        self.assert_original_unchanged()
        self.assertTrue((self.f.root / recovery.ARCHIVE / 'restore-instructions.json').is_file())
        with self.assertRaisesRegex(recovery.RecoveryRefused, 'destination already exists'):
            self.f.tool.snapshot()

    def test_failure_evidence_changed_during_copy_preserves_original(self):
        real_copy = recovery.shutil.copyfile
        relative = next(iter(self.f.known['evidence']))
        def change_after_copy(source, destination):
            result = real_copy(source, destination)
            if Path(source) == self.f.raw / 'frames.json':
                (self.f.root / relative).write_bytes(b'a-concurrent-controller-change')
            return result
        with patch.object(recovery.shutil, 'copyfile', side_effect=change_after_copy):
            with self.assertRaisesRegex(recovery.RecoveryRefused, 'evidence changed'):
                self.f.apply()
        self.assert_original_unchanged()
        preserved = self.f.root / recovery.ARCHIVE / 'evidence' / relative
        self.assertEqual(recovery.sha(preserved), self.f.known['evidence'][relative]['sha256'])

    def test_missing_shadow_input_keeps_original(self):
        self.f.materialize_raw()
        (self.f.raw / '000_0.shadow.npz').unlink()
        with self.assertRaisesRegex(recovery.RecoveryRefused, 'Missing shadow input'):
            self.f.apply()
        self.assert_original_unchanged()

    def test_new_downstream_output_requires_review(self):
        unexpected = self.f.root / 'art/border_rider/production/r164/_work/atlas/standing_aim_3'
        unexpected.mkdir(parents=True)
        with self.assertRaisesRegex(recovery.RecoveryRefused, 'downstream output'):
            self.f.tool.snapshot()
        self.assert_original_unchanged()

    def test_path_escape_is_refused(self):
        with self.assertRaisesRegex(recovery.RecoveryRefused, 'Unsafe relative path'):
            self.f.tool.path('../outside')

    def test_storage_reserve_is_preserved(self):
        with patch.object(recovery.shutil, 'disk_usage', return_value=type('Space', (), {'free': 200 * recovery.GiB})()):
            with self.assertRaisesRegex(recovery.RecoveryRefused, 'working reserve'):
                self.f.apply()
        self.assert_original_unchanged()
        self.assertFalse((self.f.root / recovery.ARCHIVE).exists())


if __name__ == '__main__':
    if sys.argv[1:] == ['--baseline-red']:
        work = HERE / '_work/tests'
        work.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=work) as folder:
            fixture = Fixture(Path(folder).resolve())
            # Deliberately uncaught: same real production failure as the incident.
            original.finished_receipt(fixture.source, fixture.raw / 'frames.json', 'synthetic-finisher')
        raise SystemExit('Unexpected baseline PASS')
    unittest.main(verbosity=2)
