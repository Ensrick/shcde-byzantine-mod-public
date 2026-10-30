"""Actual continuation loop/checkpoint/refusal controls; no Blender or bank writes."""
import importlib.util
import ast
import copy
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import continue_bank as control

# The production loop is tested directly. Only Blender-only Writer/Shadow import
# is substituted; rendering, bpy ownership and native-pixel parity remain untested.
stub = types.ModuleType('export_action')
stub.Writer = stub.Shadow = object
with patch.dict(sys.modules, {'export_action': stub}):
    spec = importlib.util.spec_from_file_location('cat_low_memory_full_test', HERE / 'full_driver.py')
    driver = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(driver)


class Writer:
    def __init__(self, count):
        self.count = count
        self.rows = []
        self.flushed = False

    def add(self, slot, packet):
        if slot != self.count:
            raise ValueError('Nonsequential native slot')
        self.rows.append((slot, packet))
        self.count += 1

    def flush(self):
        self.flushed = True


class Capture:
    def __init__(self, omit=None, fail_at=None):
        self.rows = []
        self.events = []
        self.group = None
        self.omit, self.fail_at = omit, fail_at

    def snapshot(self, frame):
        if self.group is not None:
            raise ValueError('Live previous group')
        self.events.append(('snapshot', frame))

    def prepare_group(self, group):
        if self.group is not None:
            raise ValueError('Two simultaneously resident groups')
        self.group = tuple(group)
        self.events.append(('prepare', self.group))

    def batch(self, group, face):
        if tuple(group) != self.group:
            raise ValueError('Wrong resident group')
        if face == self.fail_at:
            raise RuntimeError('Injected render failure')
        self.events.append(('batch', face))
        self.rows.append(face)
        return {key: ((key, face), None, None) for key in group if key != self.omit}

    def release_group(self):
        self.events.append(('release', self.group))
        self.group = None


class Shadow:
    def packet(self, capture, native, face):
        if capture.group is not None:
            raise ValueError('Shadow emitted before group release')
        return native, face


class LoopTests(unittest.TestCase):
    def setUp(self):
        self.keys = ['part_' + str(i) for i in range(74)]
        self.groups = control.component_groups(self.keys)
        self.shadows = {'shadow_' + str(i): 'reference_' + str(i) for i in range(6)}
        self.writers = {key: Writer(76 * 8) for key in self.keys + list(self.shadows)}

    def test_actual_loop_retains_per_key_order_across_two_resumed_phases(self):
        capture = Capture()
        self.assertEqual([len(group) for group in self.groups], [14, 30, 30])
        for phase in [76, 77]:
            self.assertEqual(driver.emit_phase_legacy(capture, self.writers, Shadow(), self.groups, self.shadows, phase, phase + .5), phase + 1)
        expected = list(range(76 * 8, 78 * 8))
        for writer in self.writers.values():
            self.assertEqual([slot for slot, packet in writer.rows], expected)
            self.assertTrue(writer.flushed)
        events = [event[0] for event in capture.events]
        self.assertEqual(events, (['snapshot'] + (['prepare'] + ['batch'] * 8 + ['release']) * 3) * 2)
        self.assertEqual(capture.rows, [])

    def test_missing_component_refuses_checkpoint(self):
        with self.assertRaisesRegex(ValueError, 'All 80 streams'):
            driver.emit_phase_legacy(Capture(omit=self.keys[0]), self.writers, Shadow(), self.groups, self.shadows, 76, 76)

    def test_render_failure_never_claims_complete_checkpoint(self):
        with self.assertRaisesRegex(RuntimeError, 'Injected'):
            driver.emit_phase_legacy(Capture(fail_at=3), self.writers, Shadow(), self.groups, self.shadows, 76, 76)
        self.assertTrue(all(not writer.flushed for writer in self.writers.values()))
        with self.assertRaises(ValueError):
            control.checkpoint_after(76, {key: writer.count for key, writer in self.writers.items()})

    def test_groups_reject_missing_duplicate_or_extra(self):
        for keys in [self.keys[:-1], self.keys + ['extra'], [self.keys[0]] * 74]:
            with self.assertRaises(ValueError):
                control.component_groups(keys)

    def test_slot_boundaries(self):
        self.assertEqual(control.slot_for(75, 7), 607)
        self.assertEqual(control.slot_for(76, 0), 608)
        for phase, face in [(-1, 0), (0, 8), (0, -1), (1.5, 0)]:
            with self.assertRaises(ValueError):
                control.slot_for(phase, face)

    def test_checkpoint_requires_all80_complete(self):
        counts = {str(i): 616 for i in range(80)}
        self.assertEqual(control.checkpoint_after(76, counts), 77)
        for bad in [{**counts, '0': 615}, {**counts, '0': 617}, {key: value for key, value in list(counts.items())[:-1]}]:
            with self.assertRaises(ValueError):
                control.checkpoint_after(76, bad)

    def test_retry_only_recognized_failure_with_forward_phase_progress(self):
        for reason in ['memory-reserve', 'game-or-renderer', 'action-timeout']:
            self.assertEqual(control.retry_reason(reason, 204, 205, 1), reason)
            self.assertIsNone(control.retry_reason(reason, 204, 204, 1))
            self.assertIsNone(control.retry_reason(reason, 204, 203, 1))
            self.assertIsNone(control.retry_reason(reason, 204, 205, 0))
        for reason in [None, 'unknown-crash', 'stop-requested', 'disk-reserve', 'legacy-stop-changed']:
            self.assertIsNone(control.retry_reason(reason, 204, 205, 1))


class FileGateTests(unittest.TestCase):
    def setUp(self):
        owned = control.ROOT / '_work/ram-workflow-audit-20261029/pipeline'
        owned.mkdir(parents=True, exist_ok=True)
        self.temporary = tempfile.TemporaryDirectory(prefix='continuation-tests-', dir=owned)
        self.root = Path(self.temporary.name)

    def tearDown(self):
        self.temporary.cleanup()

    def test_failed_native_qualification_refuses_before_sources_or_bank_mutation(self):
        qualification = self.root / 'failed.json'
        control.save(qualification, dict(schema='cat-low-memory-native-qualification/1', core=control.CORE, passed=False), exclusive=True)
        argv = ['continue_bank.py', '--bank', str(self.root / 'bank'), '--run-root', str(self.root / 'run'),
                '--source-ref', '0' * 40, '--qualification', str(qualification), '--qualification-sha256', control.sha(qualification),
                '--min-physical-gib', '10', '--min-commit-gib', '12.5']
        with patch.object(sys, 'argv', argv), patch.object(control, 'source_pins') as sources:
            with self.assertRaises(AssertionError):
                control.main()
            sources.assert_not_called()
        self.assertFalse((self.root / 'bank').exists())
        self.assertFalse((self.root / 'run').exists())

    def test_changed_qualification_hash_refuses(self):
        path = self.root / 'q.json'
        control.save(path, {}, exclusive=True)
        with self.assertRaisesRegex(AssertionError, 'qualification changed'):
            control.qualified(path, '0' * 64)

    def test_progress_accounting_rejects_foreign_core_and_action(self):
        items = [dict(action='lance_walk', phases=128)]
        folder = self.root / 'lance_walk'; folder.mkdir()
        path = folder / 'progress.json'
        value = dict(producer_commit=control.CORE, action='lance_walk', phases_done=76)
        control.save(path, value)
        self.assertEqual(control.completed(self.root, items), 76)
        for change in [dict(producer_commit='wrong'), dict(action='mace_walk'), dict(phases_done=129)]:
            control.save(path, {**value, **change})
            with self.assertRaises(AssertionError):
                control.completed(self.root, items)

    def test_new_closed_state_and_unchanged_native_catalog_fields(self):
        items, proofs = [], {}
        for i in range(17):
            action = 'action_' + str(i)
            item = dict(action=action, phases=2, duration=.05); items.append(item)
            path = self.root / (action + '.json'); control.save(path, dict(action=action))
            proofs[action] = dict(receipt_pin=control.pin(path), files=[], receipt=dict(
                native_canvas=dict(width=384, height=384, pivot_px=[192, 144]), banks=[dict(key='part_'+str(j), bytes=12, sha256='a', index_bytes=8, index_sha256='b') for j in range(80)]))
        ledger = self.root / 'POLICY_LEDGER.json'; control.save(ledger, {})
        control.seal_closed(self.root, items, proofs, ledger, dict(path='qualification', sha256='q'))
        result = control.read(self.root / 'CLOSED.json')
        self.assertEqual(result['state'], 'CLOSED_NATIVE_LOW_MEMORY_BANK_NOT_INSTALLED')
        self.assertTrue(result['release_gate_integration_pending'])
        self.assertFalse(result['installed'])
        lines = (self.root / 'catalog.tsv').read_text().splitlines()
        self.assertEqual(lines[:3], ['CATV1', 'A\taction_0\t2\t0.05\t384\t384\t192\t240', 'B\taction_0\tpart_0\t12\ta\t8\tb'])
        self.assertEqual(sum(line.startswith('B\t') for line in lines), 1360)
        with self.assertRaisesRegex(AssertionError, 'Preserve prior'):
            control.seal_closed(self.root, items, proofs, ledger, {})

    def qualification_fixture(self):
        namespace = self.root / 'runtime/cataphract-low-memory-pilot-20261029'
        namespace.mkdir(parents=True)
        for name in ['capture.py', 'cache_capture.py', 'policy.py', 'qualify.py', 'reference.py']:
            (namespace / name).write_bytes((name + '\n').encode())
        work = self.root / '_work'; work.mkdir()
        evidence = work / 'evidence.json'; control.save(evidence, dict(passed=True))
        q = dict(schema='cat-low-memory-native-qualification/1', core=control.CORE, passed=True,
            captureSources={path.relative_to(self.root).as_posix(): control.sha(path) for path in [namespace / 'capture.py', namespace / 'policy.py']},
            comparison={**control.pin(evidence), 'passed': True}, comparisonInvocation=control.pin(evidence),
            manifests=[control.pin(evidence)], preservation=dict(passed=True, before=control.pin(evidence)),
            sourceGuards=dict(passed=True, evidence=[control.pin(evidence)]),
            memory=dict(passed=True, evidence=[control.pin(evidence)], admissionPhysicalGiB=10., admissionCommitGiB=12.5),
            timing=dict(phaseSeconds=[dict(seconds=80.)] * 3, simultaneousAB=False),
            qualificationSourceRef='0' * 40, qualificationSources=[control.pin(namespace / name) for name in ['qualify.py', 'reference.py']])
        path = work / 'qualification.json'; control.save(path, q)
        def git(command):
            return (self.root / command[-1].split(':', 1)[1]).read_bytes()
        return path, q, evidence, git

    def test_passed_exact_qualification_checks_evidence_and_capture_sources(self):
        path, q, evidence, git = self.qualification_fixture()
        with patch.object(control.subprocess, 'check_output', side_effect=git):
            self.assertEqual(control.qualified(path, control.sha(path), root=self.root), q)
            control.save(evidence, dict(passed=False))
            with self.assertRaisesRegex(AssertionError, 'evidence changed'):
                control.qualified(path, control.sha(path), root=self.root)

    def test_changed_capture_rejects_otherwise_passed_qualification(self):
        path, q, evidence, git = self.qualification_fixture()
        (self.root / next(iter(q['captureSources']))).write_text('changed\n')
        with self.assertRaisesRegex(AssertionError, 'capture changed'):
            control.qualified(path, control.sha(path), root=self.root)

    def test_nonfinite_admission_refuses(self):
        path, q, evidence, git = self.qualification_fixture()
        q['memory']['admissionPhysicalGiB'] = float('nan'); control.save(path, q)
        with patch.object(control.subprocess, 'check_output', side_effect=git):
            with self.assertRaises(AssertionError):
                control.qualified(path, control.sha(path), root=self.root)

    def variation_fixture(self):
        path, q, evidence, git = self.qualification_fixture()
        namespace = self.root / 'runtime/cataphract-low-memory-pilot-20261029'
        (namespace / 'qualify_variation.py').write_bytes(b'qualify_variation.py\n')
        manifests = []
        for name in ['A', 'A2', 'C']:
            target = path.parent / (name + '.json')
            control.save(target, dict(arm=name))
            manifests.append(control.pin(target))
        metrics = dict(passed=True, packetPairs=1920, compositions=39744,
            rawOriginExtentChanges=0, rawAlphaChanges=0, rawRgbUlpViolations=0, rawTeamUlpViolations=0,
            rawTeamChanges=8, validatedTeamPropagations=8,
            constantTeamChanges=0, coveredDepthViolations=0, illegalCrossings=0, extentChanges=0,
            changedColourAlphaBytes=0, changedMaskBytes=0, changedShadowBytes=0, maximumMaskByteDifference=0,
            maximumRgbUlpDistance=1, maximumTeamUlpDistance=1, maximumDepthDifferenceMm=1,
            maximumCrossingOriginalGapMm=1, maximumColourByteDifference=1)
        report = dict(schema='cat-native-variation-comparison/2', passed=True, synthetic=False,
            actualProductionDecoderCompositorAndShadow=True,
            productionSourceCommit=control.PRODUCTION_SOURCE, productionSourceHashes=control.PRODUCTION_HASHES,
            scenarios=[dict(action='lance_walk', phases=[74, 75], width=384, height=384, groundY=240),
                       dict(action='mace_walk', phases=[127], width=384, height=384, groundY=240)],
            manifests={name: dict(path=row['path'], sha256=row['sha256']) for name, row in zip(['original', 'repeat', 'candidate'], manifests)},
            originalRepeat=copy.deepcopy(metrics), originalCandidate=copy.deepcopy(metrics))
        report_path = path.parent / 'variation.json'; control.save(report_path, report)
        strict = path.parent / 'historical.json'
        control.save(strict, dict(schema='cat-low-memory-comparison/1', passed=False, synthetic=False,
                                 actualProductionDecoderCompositorAndShadow=True, packetPairs=1920, compositions=39744))
        previous = path.parent / 'previous-variation.json'
        control.save(previous, dict(schema='cat-native-variation-comparison/1', passed=False, synthetic=False))
        # Portable fixture trust-pin substitution: this synthetic historical
        # report cannot have the real retained report's frozen SHA256. The real
        # report pin is independently checked outside these synthetic controls.
        patcher = patch.object(control, 'PREVIOUS_VARIATION_SHA256', control.sha(previous))
        patcher.start()
        self.addCleanup(patcher.stop)
        baseline = path.parent / 'baseline-controls.json'; control.save(baseline, dict(passed=True))
        q.update(schema='cat-low-memory-native-qualification/2', implementation=control.IMPLEMENTATION,
                 captureSources={target.relative_to(self.root).as_posix(): control.sha(target) for target in [namespace / 'cache_capture.py', namespace / 'policy.py']},
                 manifests=manifests,
                 comparison={**control.pin(report_path), 'passed': True, 'kind': 'original-repeat-native-variation'},
                 baselineControls=dict(passed=True, evidence=[control.pin(baseline)]),
                 strictHistoricalComparison={**control.pin(strict), 'passed': False},
                 previousVariationComparison={**control.pin(previous), 'passed': False},
                 qualificationSources=[control.pin(namespace / name) for name in ['qualify_variation.py', 'qualify.py', 'reference.py']])
        control.save(path, q)
        return path, q, report, git

    def strict_final_fixture(self):
        path, q, report, git = self.variation_fixture()
        # The separate native diagnostic may fail while the unchanged strict
        # final-output comparison and the original-repeat control both pass.
        report['passed'] = False
        report['originalCandidate'].update(passed=False, rawRgbUlpViolations=18,
                                           maximumRgbUlpDistance=16)
        report['originalRepeat']['coveredDepthChanges'] = 24
        control_report_path = Path(q['comparison']['path'])
        strict_path = path.parent / 'strict-final.json'
        strict = dict(schema='cat-low-memory-comparison/1', passed=True, synthetic=False,
            actualProductionDecoderCompositorAndShadow=True,
            productionSourceCommit=control.PRODUCTION_SOURCE, productionSourceHashes=control.PRODUCTION_HASHES,
            scenarios=copy.deepcopy(report['scenarios']),
            manifests=dict(left=copy.deepcopy(report['manifests']['original']),
                           right=copy.deepcopy(report['manifests']['candidate'])),
            packetPairs=1920, compositions=39744, rawOriginExtentChanges=0, rawAlphaChanges=0,
            extentChanges=0, changedColourAlphaBytes=0, changedMaskBytes=0, changedShadowBytes=0,
            maximumMaskByteDifference=0, maximumColourByteDifference=1)
        strict_binary = path.parent / 'strict-comparator.dll'
        control_binary = path.parent / 'repeat-control-comparator.dll'
        strict_binary.write_bytes(b'synthetic strict comparator identity; never executed\n')
        control_binary.write_bytes(b'synthetic repeat-control comparator identity; never executed\n')
        # Portable fixture authority substitutions: fake comparator identities
        # and the synthetic historical failure cannot match the real frozen
        # binaries/report. Production authority values are checked separately.
        for name, digest in [('STRICT_COMPARATOR_SHA256', control.sha(strict_binary)),
                             ('CONTROL_COMPARATOR_SHA256', control.sha(control_binary)),
                             ('STRICT_HISTORICAL_SHA256', q['strictHistoricalComparison']['sha256'])]:
            patcher = patch.object(control, name, digest)
            patcher.start()
            self.addCleanup(patcher.stop)
        strict_job_path = path.parent / 'strict-final-job.json'
        repeat_job_path = path.parent / 'repeat-control-job.json'
        a, a2, candidate = [row['path'] for row in q['manifests']]
        strict_job = dict(exit_code=0, failure=None, binary=control.pin(strict_binary),
            argv=['dotnet', str(strict_binary), '--left', a, '--right', candidate, '--out', str(strict_path)])
        repeat_job = dict(exit_code=1, failure=None, binary=control.pin(control_binary),
            argv=['dotnet', str(control_binary), '--original', a, '--repeat', a2,
                  '--candidate', candidate, '--out', str(control_report_path)])
        for target, body in [(strict_path, strict), (control_report_path, report),
                             (strict_job_path, strict_job), (repeat_job_path, repeat_job)]:
            control.save(target, body)
        q.update(schema='cat-low-memory-native-qualification/3',
            comparison={**control.pin(strict_path), 'passed': True,
                        'kind': 'strict-final-output-with-original-repeat-controls',
                        'binary': control.pin(strict_binary)},
            comparisonInvocation=control.pin(strict_job_path),
            originalRepeatControl=dict(report=control.pin(control_report_path),
                invocation=control.pin(repeat_job_path), binary=control.pin(control_binary),
                originalRepeatPassed=True, reportPassed=False, candidateDiagnosticPassed=False))
        control.save(path, q)
        return types.SimpleNamespace(path=path, receipt=q, strict=strict, repeat=report,
            strict_job=strict_job, repeat_job=repeat_job, git=git)

    def persist_strict_final_fixture(self, fixture, **changes):
        """Reset small fixture reports/jobs before each independent mutation."""
        q = copy.deepcopy(fixture.receipt)
        outputs = [('strict', q['comparison']),
                   ('repeat', q['originalRepeatControl']['report']),
                   ('strict_job', q['comparisonInvocation']),
                   ('repeat_job', q['originalRepeatControl']['invocation'])]
        for name, row in outputs:
            control.save(row['path'], changes.get(name, getattr(fixture, name)))
            row.update(control.pin(row['path']))
        control.save(fixture.path, q)
        return q

    def test_v2_passed_exact_variation_receipt(self):
        path, q, report, git = self.variation_fixture()
        with patch.object(control.subprocess, 'check_output', side_effect=git):
            self.assertEqual(control.qualified(path, control.sha(path), root=self.root), q)

    def test_v2_actual_report_failure_synthetic_or_wrong_schema_refuses(self):
        path, q, report, git = self.variation_fixture()
        for field, bad in [('passed', False), ('synthetic', True), ('schema', 'cat-low-memory-comparison/1'),
                           ('schema', 'cat-native-variation-comparison/1'),
                           ('actualProductionDecoderCompositorAndShadow', False), ('productionSourceCommit', '0' * 40),
                           ('productionSourceHashes', {**control.PRODUCTION_HASHES, 'NativeLayer.cs': '0' * 64})]:
            with self.subTest(field=field):
                changed = {**report, field: bad}
                control.save(q['comparison']['path'], changed)
                q['comparison'].update(control.pin(q['comparison']['path'])); control.save(path, q)
                with patch.object(control.subprocess, 'check_output', side_effect=git), self.assertRaises(AssertionError):
                    control.qualified(path, control.sha(path), root=self.root)

    def test_v2_both_domains_and_all_legality_boundaries_refuse(self):
        path, q, report, git = self.variation_fixture()
        bad_values = dict(passed=False, packetPairs=1919, compositions=39743,
            rawOriginExtentChanges=1, rawAlphaChanges=1, rawRgbUlpViolations=1, rawTeamUlpViolations=1,
            constantTeamChanges=1, coveredDepthViolations=1, illegalCrossings=1, extentChanges=1,
            changedColourAlphaBytes=1, changedMaskBytes=1, changedShadowBytes=1, maximumMaskByteDifference=1,
            maximumRgbUlpDistance=2, maximumTeamUlpDistance=2, maximumDepthDifferenceMm=2,
            maximumCrossingOriginalGapMm=2, maximumColourByteDifference=2)
        for arm in ['originalRepeat', 'originalCandidate']:
            for field, bad in bad_values.items():
                with self.subTest(arm=arm, field=field):
                    changed = copy.deepcopy(report); changed[arm][field] = bad
                    control.save(q['comparison']['path'], changed)
                    q['comparison'].update(control.pin(q['comparison']['path'])); control.save(path, q)
                    with patch.object(control.subprocess, 'check_output', side_effect=git), self.assertRaises(AssertionError):
                        control.qualified(path, control.sha(path), root=self.root)

    def test_v2_both_arms_require_matching_nonnegative_integer_team_propagation_counts(self):
        path, q, report, git = self.variation_fixture()
        cases = [dict(rawTeamChanges=7, validatedTeamPropagations=8),
                 dict(rawTeamChanges=8, validatedTeamPropagations=7),
                 dict(rawTeamChanges=-1, validatedTeamPropagations=-1),
                 dict(rawTeamChanges=True, validatedTeamPropagations=True),
                 dict(rawTeamChanges=True, validatedTeamPropagations=1),
                 dict(rawTeamChanges=1, validatedTeamPropagations=True),
                 dict(rawTeamChanges=1.0, validatedTeamPropagations=1.0)]
        for arm in ['originalRepeat', 'originalCandidate']:
            for counters in cases:
                with self.subTest(arm=arm, counters=counters):
                    changed = copy.deepcopy(report)
                    changed[arm].update(counters)
                    control.save(q['comparison']['path'], changed)
                    q['comparison'].update(control.pin(q['comparison']['path']))
                    control.save(path, q)
                    with patch.object(control.subprocess, 'check_output', side_effect=git), \
                         self.assertRaisesRegex(AssertionError, 'Incomplete validated team propagation: ' + arm):
                        control.qualified(path, control.sha(path), root=self.root)

    def test_v2_three_manifest_roles_and_exact_qualifier_sources_required(self):
        path, q, report, git = self.variation_fixture()
        changes = [dict(manifests=q['manifests'][:2]), dict(manifests=list(reversed(q['manifests']))),
                   dict(manifests=[q['manifests'][0]] * 3), dict(qualificationSources=q['qualificationSources'][1:]),
                   dict(comparison={**q['comparison'], 'kind': 'strict-historical-report'})]
        for change in changes:
            with self.subTest(change=change):
                control.save(path, {**q, **change})
                with patch.object(control.subprocess, 'check_output', side_effect=git), self.assertRaises(AssertionError):
                    control.qualified(path, control.sha(path), root=self.root)

    def test_v2_baseline_control_failure_and_changed_evidence_refuse(self):
        path, q, report, git = self.variation_fixture()
        for control_value in [dict(passed=False, evidence=q['baselineControls']['evidence']), dict(passed=True, evidence=[])]:
            control.save(path, {**q, 'baselineControls': control_value})
            with patch.object(control.subprocess, 'check_output', side_effect=git), self.assertRaises(AssertionError):
                control.qualified(path, control.sha(path), root=self.root)
        control.save(path, q)
        control.save(q['baselineControls']['evidence'][0]['path'], dict(passed=False))
        with self.assertRaisesRegex(AssertionError, 'evidence changed'):
            control.qualified(path, control.sha(path), root=self.root)

    def test_v2_historical_failure_is_pinned_and_still_false(self):
        path, q, report, git = self.variation_fixture()
        historical = control.read(q['strictHistoricalComparison']['path'])
        historical['passed'] = True
        control.save(q['strictHistoricalComparison']['path'], historical)
        q['strictHistoricalComparison'].update(control.pin(q['strictHistoricalComparison']['path']))
        control.save(path, q)
        with patch.object(control.subprocess, 'check_output', side_effect=git), self.assertRaisesRegex(AssertionError, 'failed strict historical'):
            control.qualified(path, control.sha(path), root=self.root)

    def test_v2_previous_variation_field_and_metadata_are_required(self):
        path, q, report, git = self.variation_fixture()
        cases = [None,
                 {**q['previousVariationComparison'], 'passed': True},
                 {**q['previousVariationComparison'], 'sha256': '0' * 64},
                 {**q['previousVariationComparison'], 'bytes': q['previousVariationComparison']['bytes'] + 1}]
        for previous in cases:
            with self.subTest(previous=previous):
                changed = copy.deepcopy(q)
                if previous is None:
                    del changed['previousVariationComparison']
                else:
                    changed['previousVariationComparison'] = previous
                control.save(path, changed)
                with patch.object(control.subprocess, 'check_output', side_effect=git), self.assertRaises((AssertionError, KeyError)):
                    control.qualified(path, control.sha(path), root=self.root)

    def test_v2_previous_variation_evidence_drift_refuses(self):
        path, q, report, git = self.variation_fixture()
        previous = Path(q['previousVariationComparison']['path'])
        previous.write_bytes(previous.read_bytes() + b'\n')
        with self.assertRaisesRegex(AssertionError, 'evidence changed'):
            control.qualified(path, control.sha(path), root=self.root)

    def test_v2_previous_variation_rehashed_replacement_cannot_change_frozen_pin(self):
        path, q, report, git = self.variation_fixture()
        previous = Path(q['previousVariationComparison']['path'])
        body = control.read(previous)
        control.save(previous, {**body, 'changedEvidence': True})
        q['previousVariationComparison'].update(control.pin(previous))
        control.save(path, q)
        with patch.object(control.subprocess, 'check_output', side_effect=git), \
             self.assertRaisesRegex(AssertionError, 'Preserve the pinned failed model1 comparison'):
            control.qualified(path, control.sha(path), root=self.root)

    def test_v2_previous_variation_body_must_remain_failed_v1_even_with_matching_pin(self):
        path, q, report, git = self.variation_fixture()
        previous = Path(q['previousVariationComparison']['path'])
        body = control.read(previous)
        for field, bad in [('schema', 'cat-native-variation-comparison/2'), ('passed', True)]:
            with self.subTest(field=field):
                control.save(previous, {**body, field: bad})
                q['previousVariationComparison'].update(control.pin(previous))
                control.save(path, q)
                # Deliberately substitute the trust pin again so this negative
                # reaches the historical body gate rather than a hash mismatch.
                with patch.object(control, 'PREVIOUS_VARIATION_SHA256', control.sha(previous)), \
                     patch.object(control.subprocess, 'check_output', side_effect=git), \
                     self.assertRaisesRegex(AssertionError, 'Preserve the failed model1 comparison body'):
                    control.qualified(path, control.sha(path), root=self.root)

    def test_v2_evidence_size_is_verified(self):
        path, q, report, git = self.variation_fixture()
        q['baselineControls']['evidence'][0]['bytes'] += 1; control.save(path, q)
        with self.assertRaisesRegex(AssertionError, 'evidence size changed'):
            control.qualified(path, control.sha(path), root=self.root)

    def test_v2_rejects_other_implementation_and_prototype_capture(self):
        path, q, report, git = self.variation_fixture()
        namespace = self.root / 'runtime/cataphract-low-memory-pilot-20261029'
        legacy_sources = {target.relative_to(self.root).as_posix(): control.sha(target) for target in [namespace / 'capture.py', namespace / 'policy.py']}
        for change in [dict(implementation='one-group-clean-packed-cache-eviction-v1'), dict(implementation=None), dict(captureSources=legacy_sources)]:
            with self.subTest(change=change):
                control.save(path, {**q, **change})
                with self.assertRaises(AssertionError):
                    control.qualified(path, control.sha(path), root=self.root)

    def test_qualification_metadata_preserves_each_explicit_schema_and_source_kind(self):
        cases = [('cat-low-memory-native-qualification/1', {}, 'legacy-native-pilot'),
                 ('cat-low-memory-native-qualification/2', {'kind': 'original-repeat-native-variation'},
                  'original-repeat-native-variation'),
                 ('cat-low-memory-native-qualification/3', {'kind': 'strict-final-output-with-original-repeat-controls'},
                  'strict-final-output-with-original-repeat-controls')]
        for schema, comparison, kind in cases:
            with self.subTest(schema=schema):
                self.assertEqual(control.qualification_metadata(dict(schema=schema, comparison=comparison)),
                    dict(qualification_schema=schema, qualification_source_kind=kind))
        with self.assertRaises(AssertionError):
            control.qualification_metadata(dict(schema='cat-low-memory-native-qualification/4', comparison={}))

    def test_v3_strict_final_pass_accepts_failed_candidate_native_diagnostic(self):
        f = self.strict_final_fixture()
        with patch.object(control.subprocess, 'check_output', side_effect=f.git):
            self.assertEqual(control.qualified(f.path, control.sha(f.path), root=self.root), f.receipt)
        self.assertTrue(f.strict['passed'])
        self.assertTrue(f.repeat['originalRepeat']['passed'])
        self.assertFalse(f.repeat['passed'])
        self.assertFalse(f.repeat['originalCandidate']['passed'])
        self.assertEqual(f.repeat['originalCandidate']['rawRgbUlpViolations'], 18)
        self.assertEqual(f.repeat['originalCandidate']['maximumRgbUlpDistance'], 16)

    def test_v3_control_overall_pass_requires_matching_status_metadata_and_zero_exit(self):
        f = self.strict_final_fixture()
        repeat = copy.deepcopy(f.repeat)
        repeat['originalCandidate'] = copy.deepcopy(repeat['originalRepeat'])
        repeat['passed'] = True
        job = {**f.repeat_job, 'exit_code': 0}
        q = self.persist_strict_final_fixture(f, repeat=repeat, repeat_job=job)
        q['originalRepeatControl'].update(reportPassed=True, candidateDiagnosticPassed=True)
        control.save(f.path, q)
        with patch.object(control.subprocess, 'check_output', side_effect=f.git):
            self.assertEqual(control.qualified(f.path, control.sha(f.path), root=self.root), q)

    def test_v3_strict_final_requires_typed_complete_counts_exact_mask_and_bounded_rgb(self):
        f = self.strict_final_fixture()
        cases = [('passed', False), ('synthetic', True),
                 ('schema', 'cat-native-variation-comparison/2'),
                 ('actualProductionDecoderCompositorAndShadow', False),
                 ('packetPairs', 1919), ('packetPairs', 1920.0),
                 ('compositions', 39743), ('compositions', 39744.0),
                 ('maximumColourByteDifference', 2), ('maximumColourByteDifference', -1),
                 ('maximumColourByteDifference', True), ('maximumColourByteDifference', 1.0)]
        for field in ['rawOriginExtentChanges', 'rawAlphaChanges', 'extentChanges',
                      'changedColourAlphaBytes', 'changedMaskBytes', 'changedShadowBytes',
                      'maximumMaskByteDifference']:
            cases.extend([(field, 1), (field, False), (field, 0.0)])
        for field, bad in cases:
            with self.subTest(field=field, bad=bad):
                strict = {**f.strict, field: bad}
                self.persist_strict_final_fixture(f, strict=strict)
                with patch.object(control.subprocess, 'check_output', side_effect=f.git), self.assertRaises(AssertionError):
                    control.qualified(f.path, control.sha(f.path), root=self.root)

    def test_v3_strict_final_source_scenarios_and_manifest_bindings_cannot_change(self):
        f = self.strict_final_fixture()
        reports = [{**f.strict, 'productionSourceCommit': '0' * 40},
                   {**f.strict, 'productionSourceHashes': {**control.PRODUCTION_HASHES, 'NativeLayer.cs': '0' * 64}},
                   {**f.strict, 'scenarios': f.strict['scenarios'][:1]},
                   {**f.strict, 'manifests': {**f.strict['manifests'], 'left': f.repeat['manifests']['repeat']}},
                   {**f.strict, 'manifests': {**f.strict['manifests'], 'right': f.repeat['manifests']['repeat']}},
                   {**f.strict, 'manifests': {**f.strict['manifests'], 'right': {
                       **f.strict['manifests']['right'], 'sha256': '0' * 64}}}]
        for index, strict in enumerate(reports):
            with self.subTest(index=index):
                self.persist_strict_final_fixture(f, strict=strict)
                with patch.object(control.subprocess, 'check_output', side_effect=f.git), self.assertRaises(AssertionError):
                    control.qualified(f.path, control.sha(f.path), root=self.root)

    def test_v3_receipt_preserves_three_ordered_manifest_roles_and_cache_implementation(self):
        f = self.strict_final_fixture()
        changes = [dict(manifests=f.receipt['manifests'][:2]),
                   dict(manifests=list(reversed(f.receipt['manifests']))),
                   dict(manifests=[f.receipt['manifests'][0]] * 3),
                   dict(implementation='one-group-clean-packed-cache-eviction-v1'),
                   dict(comparison={**f.receipt['comparison'], 'kind': 'original-repeat-native-variation'})]
        for change in changes:
            with self.subTest(change=change):
                q = self.persist_strict_final_fixture(f)
                q.update(change)
                control.save(f.path, q)
                with patch.object(control.subprocess, 'check_output', side_effect=f.git), self.assertRaises(AssertionError):
                    control.qualified(f.path, control.sha(f.path), root=self.root)

    def test_v3_original_repeat_must_pass_every_native_legality_gate(self):
        f = self.strict_final_fixture()
        cases = dict(passed=False, packetPairs=1919, compositions=39743,
            rawOriginExtentChanges=1, rawAlphaChanges=1, rawRgbUlpViolations=1, rawTeamUlpViolations=1,
            constantTeamChanges=1, coveredDepthViolations=1, illegalCrossings=1, extentChanges=1,
            changedColourAlphaBytes=1, changedMaskBytes=1, changedShadowBytes=1, maximumMaskByteDifference=1,
            maximumRgbUlpDistance=2, maximumTeamUlpDistance=2, maximumDepthDifferenceMm=2,
            maximumCrossingOriginalGapMm=2, maximumColourByteDifference=2,
            validatedTeamPropagations=7)
        for field, bad in cases.items():
            with self.subTest(field=field):
                repeat = copy.deepcopy(f.repeat)
                repeat['originalRepeat'][field] = bad
                self.persist_strict_final_fixture(f, repeat=repeat)
                with patch.object(control.subprocess, 'check_output', side_effect=f.git), self.assertRaises(AssertionError):
                    control.qualified(f.path, control.sha(f.path), root=self.root)

    def test_v3_control_source_scenarios_and_all_three_manifest_bindings_are_preserved(self):
        f = self.strict_final_fixture()
        reports = [{**f.repeat, 'schema': 'cat-native-variation-comparison/1'},
                   {**f.repeat, 'synthetic': True},
                   {**f.repeat, 'actualProductionDecoderCompositorAndShadow': False},
                   {**f.repeat, 'productionSourceCommit': '0' * 40},
                   {**f.repeat, 'productionSourceHashes': {**control.PRODUCTION_HASHES, 'NativeAssets.cs': '0' * 64}},
                   {**f.repeat, 'scenarios': f.repeat['scenarios'][:1]}]
        for role in ['original', 'repeat', 'candidate']:
            changed = copy.deepcopy(f.repeat)
            changed['manifests'][role]['sha256'] = '0' * 64
            reports.append(changed)
        for index, repeat in enumerate(reports):
            with self.subTest(index=index):
                self.persist_strict_final_fixture(f, repeat=repeat)
                with patch.object(control.subprocess, 'check_output', side_effect=f.git), self.assertRaises(AssertionError):
                    control.qualified(f.path, control.sha(f.path), root=self.root)

    def test_v3_control_diagnostic_status_and_coverage_are_typed_and_internally_consistent(self):
        f = self.strict_final_fixture()
        reports = [{**f.repeat, 'passed': True}, {**f.repeat, 'passed': 0}]
        for arm in ['originalRepeat', 'originalCandidate']:
            for field, bad in [('passed', 0), ('packetPairs', 1919), ('packetPairs', 1920.0),
                               ('compositions', 39743), ('compositions', 39744.0)]:
                changed = copy.deepcopy(f.repeat)
                changed[arm][field] = bad
                reports.append(changed)
        for index, repeat in enumerate(reports):
            with self.subTest(index=index):
                self.persist_strict_final_fixture(f, repeat=repeat)
                with patch.object(control.subprocess, 'check_output', side_effect=f.git), self.assertRaises(AssertionError):
                    control.qualified(f.path, control.sha(f.path), root=self.root)
        for field, bad in [('originalRepeatPassed', False), ('originalRepeatPassed', 1),
                           ('reportPassed', True), ('reportPassed', 0),
                           ('candidateDiagnosticPassed', True), ('candidateDiagnosticPassed', 0)]:
            with self.subTest(metadata=field, bad=bad):
                q = self.persist_strict_final_fixture(f)
                q['originalRepeatControl'][field] = bad
                control.save(f.path, q)
                with patch.object(control.subprocess, 'check_output', side_effect=f.git), self.assertRaises(AssertionError):
                    control.qualified(f.path, control.sha(f.path), root=self.root)

    def test_v3_comparator_invocations_require_exact_success_failure_inputs_and_binary_identity(self):
        f = self.strict_final_fixture()
        for name in ['strict_job', 'repeat_job']:
            original = getattr(f, name)
            cases = [{**original, 'exit_code': 1 if name == 'strict_job' else 0},
                     {**original, 'exit_code': False if name == 'strict_job' else True},
                     {**original, 'failure': 'injected-comparison-failure'},
                     {**original, 'argv': original['argv'][:-1]},
                     {**original, 'argv': original['argv'] + ['--extra']},
                     {**original, 'binary': {**original['binary'], 'sha256': '0' * 64}}]
            changed = copy.deepcopy(original)
            changed['argv'][3] = f.receipt['manifests'][1]['path']
            cases.append(changed)
            for index, job in enumerate(cases):
                with self.subTest(job=name, index=index):
                    self.persist_strict_final_fixture(f, **{name: job})
                    with patch.object(control.subprocess, 'check_output', side_effect=f.git), self.assertRaises(AssertionError):
                        control.qualified(f.path, control.sha(f.path), root=self.root)

    def test_v3_comparator_binaries_cannot_be_replaced_even_when_all_local_pins_match(self):
        f = self.strict_final_fixture()
        for name in ['strict_job', 'repeat_job']:
            binary = Path(getattr(f, name)['binary']['path'])
            original = binary.read_bytes()
            try:
                binary.write_bytes(original + b'replacement\n')
                changed_pin = control.pin(binary)
                job = {**getattr(f, name), 'binary': changed_pin}
                q = self.persist_strict_final_fixture(f, **{name: job})
                row = q['comparison'] if name == 'strict_job' else q['originalRepeatControl']
                row['binary'] = changed_pin
                control.save(f.path, q)
                with self.subTest(binary=name), \
                     patch.object(control.subprocess, 'check_output', side_effect=f.git), self.assertRaises(AssertionError):
                    control.qualified(f.path, control.sha(f.path), root=self.root)
            finally:
                binary.write_bytes(original)

    def test_v3_all_new_comparison_evidence_is_pinned_and_retained(self):
        f = self.strict_final_fixture()
        paths = [f.receipt['comparison']['path'], f.receipt['comparisonInvocation']['path'],
                 f.receipt['originalRepeatControl']['report']['path'],
                 f.receipt['originalRepeatControl']['invocation']['path']]
        for name in paths:
            self.persist_strict_final_fixture(f)
            target = Path(name)
            original = target.read_bytes()
            try:
                target.write_bytes(original + b'\n')
                with self.subTest(path=name), self.assertRaisesRegex(AssertionError, 'evidence changed'):
                    control.qualified(f.path, control.sha(f.path), root=self.root)
            finally:
                target.write_bytes(original)
        q = self.persist_strict_final_fixture(f)
        outside = self.root / 'outside-retained-work.json'
        control.save(outside, f.repeat)
        q['originalRepeatControl']['report'] = control.pin(outside)
        control.save(f.path, q)
        with self.assertRaisesRegex(AssertionError, 'retained work'):
            control.qualified(f.path, control.sha(f.path), root=self.root)

    def test_v3_both_failed_historical_comparisons_remain_required_and_false(self):
        f = self.strict_final_fixture()
        for field in ['strictHistoricalComparison', 'previousVariationComparison']:
            for remove in [False, True]:
                with self.subTest(field=field, remove=remove):
                    q = self.persist_strict_final_fixture(f)
                    if remove:
                        del q[field]
                    else:
                        q[field]['passed'] = True
                    control.save(f.path, q)
                    with self.assertRaises((AssertionError, KeyError)):
                        control.qualified(f.path, control.sha(f.path), root=self.root)
        for field, authority in [('strictHistoricalComparison', 'STRICT_HISTORICAL_SHA256'),
                                 ('previousVariationComparison', 'PREVIOUS_VARIATION_SHA256')]:
            with self.subTest(body=field):
                q = self.persist_strict_final_fixture(f)
                target = Path(q[field]['path'])
                original = target.read_bytes()
                try:
                    control.save(target, {**control.read(target), 'passed': True})
                    q[field].update(control.pin(target))
                    control.save(f.path, q)
                    # Match the substituted authority to reach the body gate.
                    with patch.object(control, authority, control.sha(target)), \
                         patch.object(control.subprocess, 'check_output', side_effect=f.git), self.assertRaises(AssertionError):
                        control.qualified(f.path, control.sha(f.path), root=self.root)
                finally:
                    target.write_bytes(original)


class CacheLoopTests(unittest.TestCase):
    class Capture:
        group = None

        def __init__(self, groups, omit=None):
            self.groups, self.omit = groups, omit
            self.events, self.rows = [], []

        def snapshot(self, frame): self.events.append(('snapshot', frame))

        def batch(self, group, face):
            self.events.append(('batch', face, self.groups.index(group)))
            self.rows.append(face)
            return {key: ((key, face), None, None) for key in group if key != self.omit}

        def prepare_group(self, group): raise AssertionError('Cache-only must retain original all-tile residency')

        def release_group(self): raise AssertionError('Cache-only must not destroy/rebuild tile groups')

    def setUp(self):
        self.keys = ['part_' + str(i) for i in range(74)]
        self.groups = control.component_groups(self.keys)
        self.shadows = {'shadow_' + str(i): 'reference_' + str(i) for i in range(6)}

    def run_phases(self, phases):
        capture = self.Capture(self.groups)
        writers = {key: Writer(phases[0] * 8) for key in self.keys + list(self.shadows)}
        for phase in phases:
            self.assertEqual(driver.emit_phase(capture, writers, Shadow(), self.groups, self.shadows, phase, phase), phase + 1)
        expected_events = [event for phase in phases for event in [('snapshot', phase)] + [('batch', face, group) for face in range(8) for group in range(3)]]
        self.assertEqual(capture.events, expected_events)
        self.assertEqual(capture.rows, [])
        for writer in writers.values():
            self.assertEqual([slot for slot, packet in writer.rows], list(range(phases[0] * 8, (phases[-1] + 1) * 8)))
            self.assertTrue(writer.flushed)
        return writers

    def test_original_face_group_order_all80_streams_64_slots(self):
        writers = self.run_phases(list(range(8)))
        self.assertEqual(len(writers), 80)
        self.assertTrue(all(writer.count == 64 for writer in writers.values()))

    def test_original_order_resumes_complete_checkpoint(self):
        writers = self.run_phases([76, 77])
        self.assertTrue(all(writer.count == 624 for writer in writers.values()))

    def test_missing_component_refuses_original_loop_checkpoint(self):
        writers = {key: Writer(608) for key in self.keys + list(self.shadows)}
        with self.assertRaisesRegex(ValueError, 'All 80 streams'):
            driver.emit_phase(self.Capture(self.groups, omit=self.keys[0]), writers, Shadow(), self.groups, self.shadows, 76, 76)


class CacheAdapterTests(unittest.TestCase):
    def test_adapter_only_scopes_constructor_and_verify_and_inherits_renderer(self):
        policy_spec = importlib.util.spec_from_file_location('cache_adapter_test_policy', HERE / 'policy.py')
        image_policy = importlib.util.module_from_spec(policy_spec); policy_spec.loader.exec_module(image_policy)
        image = types.SimpleNamespace(source='FILE', packed_file=object(), has_data=True, is_dirty=False)
        evictions = []
        def free(): image.has_data = False; evictions.append(True)
        image.buffers_free = free
        native = types.SimpleNamespace(sha_image=lambda value: 'original-source-guard')
        class Images:
            def image(self, value): return value
        original_hash, original_image = native.sha_image, Images.image
        class Frozen:
            def __init__(self, item, scratch, **options):
                self.tiles = {'case': {}}; self.tile_geometry = {}; self.tile_mats = {}
                self.args = item, scratch, options
                assert native.sha_image(image) == 'original-source-guard'
            def snapshot(self, frame): return 'frozen snapshot', frame
            def batch(self, keys, face): return 'frozen batch', keys, face
            def verify(self):
                image.has_data = True
                assert native.sha_image(image) == 'original-source-guard'
                return dict(original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged=True)
        tree = ast.parse((HERE / 'cache_capture.py').read_text())
        node = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'LowMemoryCapture')
        self.assertEqual({node.name for node in node.body if isinstance(node, ast.FunctionDef)}, {'__init__', 'verify', 'diagnostics'})
        namespace = dict(frozen=types.SimpleNamespace(TiledCapture=Frozen, n=native), Images=Images, policy=image_policy)
        exec(compile(ast.Module(body=[node], type_ignores=[]), str(HERE / 'cache_capture.py'), 'exec'), namespace)
        adapter = namespace['LowMemoryCapture']
        self.assertIs(adapter.snapshot, Frozen.snapshot); self.assertIs(adapter.batch, Frozen.batch)
        capture = adapter('item', 'scratch', mask_mode='native')
        self.assertEqual(capture.args, ('item', 'scratch', dict(mask_mode='native')))
        self.assertIs(native.sha_image, original_hash); self.assertIs(Images.image, original_image)
        result = capture.verify()
        self.assertTrue(result['original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged'])
        self.assertEqual(len(evictions), 2)
        self.assertIs(native.sha_image, original_hash); self.assertIs(Images.image, original_image)
        self.assertEqual(capture.diagnostics()['implementation'], control.IMPLEMENTATION)


if __name__ == '__main__':
    unittest.main()
