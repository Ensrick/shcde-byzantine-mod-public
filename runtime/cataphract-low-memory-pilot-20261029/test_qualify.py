"""Refuse partial/synthetic/drifted quality evidence and unsafe resource outcomes."""
import copy
from pathlib import Path
import unittest
import tempfile

import qualify


class Gates(unittest.TestCase):
    def fixture(self):
        manifests, jobs = {}, {}
        for action, phases in qualify.reference.SCENARIOS.items():
            manifests[action] = {'core': qualify.reference.CORE,
                                 'source_guard': {'original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged': True},
                                 'phase_seconds': [{'phase': p, 'seconds': 110} for p in phases]}
            jobs[action] = {'action': action, 'exit_code': 0, 'failure': None, 'samples': 30, 'elapsedSeconds': 400,
                            'minimumPhysicalBytes': 5 * qualify.GIB, 'minimumCommitBytes': 8 * qualify.GIB,
                            'peakResidentBytes': 5 * qualify.GIB, 'peakPrivateBytes': 8 * qualify.GIB,
                            'peakCommitBytes': 8 * qualify.GIB}
        return manifests, jobs

    def test_complete_measured_success_keeps_reserve(self):
        result, times = qualify.measurement_gate(*self.fixture())
        self.assertEqual((result['admissionPhysicalGiB'], result['admissionCommitGiB']), (10, 13))
        self.assertEqual(len(times), 3)

    def test_refuse_source_change(self):
        manifests, jobs = self.fixture()
        manifests['lance_walk']['source_guard'][next(iter(manifests['lance_walk']['source_guard']))] = False
        with self.assertRaisesRegex(ValueError, 'Source guard'):
            qualify.measurement_gate(manifests, jobs)

    def test_refuse_guard_crossing(self):
        manifests, jobs = self.fixture()
        jobs['mace_walk']['minimumPhysicalBytes'] = 4 * qualify.GIB - 1
        with self.assertRaisesRegex(ValueError, 'reserve'):
            qualify.measurement_gate(manifests, jobs)

    def test_refuse_no_memory_improvement(self):
        manifests, jobs = self.fixture()
        jobs['mace_walk']['peakPrivateBytes'] = 10 * qualify.GIB
        with self.assertRaisesRegex(ValueError, 'reduce'):
            qualify.measurement_gate(manifests, jobs)

    def test_refuse_missing_or_slow_phase(self):
        manifests, jobs = self.fixture()
        manifests['lance_walk']['phase_seconds'].pop()
        with self.assertRaisesRegex(ValueError, 'timings'):
            qualify.measurement_gate(manifests, jobs)
        manifests, jobs = self.fixture()
        manifests['mace_walk']['phase_seconds'][0]['seconds'] = 152
        with self.assertRaisesRegex(ValueError, 'timing allowance'):
            qualify.measurement_gate(manifests, jobs)

    def test_refuse_synthetic_comparison_before_path_reads(self):
        for flag in [False, True]:
            with self.assertRaisesRegex(ValueError, 'Actual native'):
                qualify.comparison_gate({'schema': 'cat-low-memory-comparison/1', 'passed': flag, 'synthetic': True},
                                        Path('missing_left'), Path('missing_right'))

    def test_refuse_different_production_compositor(self):
        with tempfile.TemporaryDirectory() as work:
            left, right = Path(work) / 'left.json', Path(work) / 'right.json'
            left.write_text('{}')
            right.write_text('{}')
            report = {'schema': 'cat-low-memory-comparison/1', 'passed': True, 'synthetic': False,
                      'actualProductionDecoderCompositorAndShadow': True, 'packetPairs': 1920, 'compositions': 39744,
                      'scenarios': [{'action': a, 'phases': p, 'width': 384, 'height': 384, 'groundY': 240}
                                    for a, p in qualify.reference.SCENARIOS.items()],
                      'productionSourceCommit': 'different-source', 'productionSourceHashes': {},
                      'rawOriginExtentChanges': 0, 'rawAlphaChanges': 0, 'extentChanges': 0,
                      'changedColourAlphaBytes': 0, 'changedMaskBytes': 0, 'changedShadowBytes': 0,
                      'maximumMaskByteDifference': 0, 'maximumColourByteDifference': 0,
                      'manifests': {n: {'path': str(p.resolve()), 'sha256': qualify.reference.pin(p)['sha256']}
                                    for n, p in [('left', left), ('right', right)]}}
            with self.assertRaisesRegex(ValueError, 'Production source'):
                qualify.comparison_gate(report, left, right)

    def test_bind_compared_corpus_to_measured_corpus(self):
        with tempfile.TemporaryDirectory() as work:
            manifests, scenarios, rows = {}, [], []
            for action, phases in qualify.reference.SCENARIOS.items():
                action_rows = [{'action': action, 'phase': phase, 'face': face, 'part': 'test_part_' + str(part),
                                'file': f'{phase}_{face}_{part}.packet', 'bytes': 10, 'sha256': 'a' * 64}
                               for phase in phases for face in range(8) for part in range(80)]
                scenario = {'action': action, 'phases': phases, 'width': 384, 'height': 384, 'groundY': 240}
                manifests[action] = {'core': qualify.reference.CORE, 'source_ref': 'test-source',
                                     'directory': str(Path(work) / action), 'scenarios': [scenario], 'packets': action_rows}
                scenarios.append(scenario)
                rows.extend(dict(row, file=action + '/' + row['file']) for row in action_rows)
            merged = {'core': qualify.reference.CORE, 'source_ref': 'test-source', 'directory': work,
                      'scenarios': scenarios, 'packets': rows}
            qualify.corpus_gate(merged, manifests, 'test-source')
            for field, value in [('sha256', 'b' * 64), ('bytes', 11), ('file', 'different.packet')]:
                with self.subTest(field=field):
                    bad = copy.deepcopy(merged)
                    bad['packets'][0][field] = value
                    with self.assertRaisesRegex(ValueError, 'corpus differs'):
                        qualify.corpus_gate(bad, manifests, 'test-source')
            for operation in ['omit', 'duplicate', 'core', 'source']:
                with self.subTest(operation=operation):
                    bad = copy.deepcopy(merged)
                    if operation == 'omit':
                        bad['packets'].pop()
                    elif operation == 'duplicate':
                        bad['packets'].append(bad['packets'][0])
                    else:
                        bad['core' if operation == 'core' else 'source_ref'] = 'different'
                    with self.assertRaises(ValueError):
                        qualify.corpus_gate(bad, manifests, 'test-source')


if __name__ == '__main__':
    unittest.main()
