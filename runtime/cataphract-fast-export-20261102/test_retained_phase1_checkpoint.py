"""Actual saved-bank/source checks. No renderer, game or synthetic closure."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

import action_export as driver
from action_pilot import ClosedFastCheckpoint, ResidentWindow
from retained_phase1_checkpoint import (
    RetainedPhaseOneCheckpoint, _CapturedSources, ROOT, RELATIVE, PROOF_SHA, SOURCE)


class RetainedReaderChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof = dict(path=str(ROOT / RELATIVE), bytes=15984, sha256=PROOF_SHA)
        cls.body = driver.pinned(cls.proof)
        cls.args = dict(bank=Path(cls.body['bank']), action='lance_walk', source_ref=SOURCE,
                        resident_window=ResidentWindow('lance_walk', 2), original_facing_groups=True)
        cls.actual = RetainedPhaseOneCheckpoint.load(cls.proof, **cls.args)

    def test_actual_complete_saved_checkpoint(self):
        self.assertEqual(self.actual.done, 2)
        self.assertFalse(self.actual.terminal)
        self.assertEqual(len(self.actual.prefixes), 80)
        self.assertTrue(all(row['slots'] == 16 for row in self.actual.prefixes.values()))
        self.assertGreaterEqual(self.actual.source_audit['helpers'], 100)
        self.assertFalse(self.actual.source_audit['historicalPythonExecuted'])
        self.assertFalse(self.actual.source_audit['runtimeAuthority'])
        self.assertFalse(self.actual.source_audit['qualityVerified'])

    def test_actual_phase1_comparison_input_setup(self):
        from actual_phase_quality import ActualPhaseOneCase, WORK
        case = ActualPhaseOneCase.read(WORK / 'resume_readiness_20261208/passive_phase1_case.json')
        checkpoints = []
        latest, keys, reference = case.closed_inputs(lambda: checkpoints.append(True),
                                                     api=RetainedPhaseOneCheckpoint)
        self.assertEqual(latest.done, 2)
        self.assertEqual(case.phase, 1)
        self.assertEqual(len(keys), 80)
        self.assertTrue(checkpoints)
        self.assertTrue(callable(reference.packet))
        self.assertFalse(hasattr(latest, 'bank_proof'))

    def test_ordinary_live_loader_still_refuses_old_worker(self):
        with self.assertRaisesRegex((ValueError, RuntimeError), 'Parent closed FAST checkpoint identity differs'):
            ClosedFastCheckpoint.load(self.proof, **self.args)

    def test_no_launch_or_resume_capability(self):
        for name in ('bank_proof', 'mint', 'mint_yield', 'launch', 'resume', 'start'):
            self.assertFalse(hasattr(self.actual, name), name)

    def test_changed_proof_or_extra_pin_refuses(self):
        for change in (dict(sha256='0' * 64), dict(bytes=15985), dict(extra=True)):
            with self.subTest(change=change):
                with self.assertRaisesRegex(ValueError, 'exact retained resident2 proof'):
                    RetainedPhaseOneCheckpoint.load(dict(self.proof, **change), **self.args)

    def test_different_scope_and_bool_substitution_refuse(self):
        for change in (dict(source_ref='0' * 40), dict(action='mace_walk'),
                       dict(resident_window=ResidentWindow('lance_walk', 1)),
                       dict(original_facing_groups=1), dict(original_facing_groups=False)):
            with self.subTest(change=change):
                with self.assertRaisesRegex(ValueError, 'Exact retained phase1 scope'):
                    RetainedPhaseOneCheckpoint.load(self.proof, **dict(self.args, **change))

    def test_wrong_saved_source_sha_refuses_real_git_blob(self):
        policy = driver.pinned(self.body['policy'])
        report = driver.pinned(self.body['supervision'])
        sources = _CapturedSources(policy, report)
        name = 'runtime/cataphract-fast-export-20261102/action_export.py'
        sources.expected[name] = dict(sources.expected[name], sha256='0' * 64)
        with self.assertRaisesRegex(ValueError, 'Saved helper bytes differ'):
            sources(ROOT / name, SOURCE)

    def test_conflicting_saved_witness_refuses(self):
        policy = driver.pinned(self.body['policy'])
        report = driver.pinned(self.body['supervision'])
        row = deepcopy(report['sources'][0])
        row['sha256'] = '0' * 64
        report['sources'].append(row)
        with self.assertRaisesRegex(ValueError, 'Conflicting captured source witnesses'):
            _CapturedSources(policy, report)


if __name__ == '__main__':
    unittest.main()
