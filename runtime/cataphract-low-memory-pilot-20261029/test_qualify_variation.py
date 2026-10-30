"""Metadata refusal tests; these do not claim native rendering or texture proof."""
import copy
import hashlib
import os
from pathlib import Path
import tempfile
import unittest

import qualify_variation as gate


class QualificationControls(unittest.TestCase):
    def test_actual_failure_refused_before_inputs(self):
        with self.assertRaisesRegex(ValueError, 'must pass'):
            gate.report_gate(dict(schema='cat-native-variation-comparison/2', passed=False), [])

    def test_complete_report_and_role_metric_source_negatives(self):
        with tempfile.TemporaryDirectory() as temporary:
            paths = [Path(temporary) / name for name in ['A.json', 'A2.json', 'C.json']]
            for path in paths:
                path.write_text('{}')
            metrics = dict(passed=True, packetPairs=1920, compositions=39744, coveredDepthChanges=1,
                           rawTeamChanges=1, validatedTeamPropagations=1)
            for field in ['rawOriginExtentChanges', 'rawAlphaChanges', 'rawRgbUlpViolations', 'rawTeamUlpViolations',
                          'constantTeamChanges', 'coveredDepthViolations', 'illegalCrossings', 'extentChanges',
                          'changedColourAlphaBytes', 'changedMaskBytes', 'changedShadowBytes', 'maximumMaskByteDifference',
                          'maximumRgbUlpDistance', 'maximumTeamUlpDistance', 'maximumDepthDifferenceMm',
                          'maximumCrossingOriginalGapMm', 'maximumColourByteDifference']:
                metrics[field] = 0
            value = dict(schema='cat-native-variation-comparison/2', passed=True, synthetic=False,
                         actualProductionDecoderCompositorAndShadow=True, productionSourceCommit=gate.qualify.PRODUCTION_SOURCE,
                         productionSourceHashes=gate.qualify.PRODUCTION_HASHES,
                         scenarios=[dict(action=a, phases=p, width=384, height=384, groundY=240)
                                    for a, p in gate.reference.SCENARIOS.items()],
                         manifests={n: dict(path=str(p.resolve()), sha256=gate.reference.sha(p))
                                    for n, p in zip(['original', 'repeat', 'candidate'], paths)},
                         originalRepeat=copy.deepcopy(metrics), originalCandidate=copy.deepcopy(metrics))
            gate.report_gate(value, paths)
            diagnostic_failure = copy.deepcopy(value)
            diagnostic_failure['passed'] = False
            diagnostic_failure['originalCandidate']['passed'] = False
            diagnostic_failure['originalCandidate']['rawRgbUlpViolations'] = 18
            diagnostic_failure['originalCandidate']['maximumRgbUlpDistance'] = 16
            gate.report_gate(diagnostic_failure, paths, control_only=True)
            self.assertFalse(diagnostic_failure['passed'])
            self.assertFalse(diagnostic_failure['originalCandidate']['passed'])
            with self.assertRaises(ValueError):
                gate.report_gate(diagnostic_failure, paths)
            broken_control = copy.deepcopy(diagnostic_failure)
            broken_control['originalRepeat']['passed'] = False
            with self.assertRaises(ValueError):
                gate.report_gate(broken_control, paths, control_only=True)
            for role in ['originalRepeat', 'originalCandidate']:
                for field in ['changedMaskBytes', 'illegalCrossings', 'rawTeamUlpViolations',
                              'maximumColourByteDifference', 'compositions', 'validatedTeamPropagations']:
                    with self.subTest(role=role, field=field):
                        bad = copy.deepcopy(value)
                        bad[role][field] = 2
                        with self.assertRaises(ValueError):
                            gate.report_gate(bad, paths)
            for mutation in ['source', 'role', 'synthetic', 'no_repeat_variation']:
                with self.subTest(mutation=mutation):
                    bad = copy.deepcopy(value)
                    if mutation == 'source':
                        bad['productionSourceCommit'] = 'different'
                    elif mutation == 'role':
                        bad['manifests']['repeat']['path'] = str(paths[0].resolve())
                    elif mutation == 'synthetic':
                        bad['synthetic'] = True
                    else:
                        bad['originalRepeat']['coveredDepthChanges'] = 0
                    with self.assertRaises(ValueError):
                        gate.report_gate(bad, paths)

    def test_baseline_action_recipe_guard_bindings(self):
        item = {'action': 'lance_walk', 'frames': [74, 75]}
        source_guard = dict(original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged=True,
                            source=item, maximum_snapshot_error_m=0.000001)
        recipe_pin = dict(path='owned/recipe.json', bytes=10, sha256='a' * 64)
        closed = dict(schema='cat-frozen-native-repeat/1', action='lance_walk', source_guard=source_guard, source_ref='test')
        job = dict(action='lance_walk', source_ref='test')
        manifest = dict(source_guard=source_guard, retained_recipe=recipe_pin, arm='A', source_ref='test')
        gate.baseline_binding_gate(closed, job, manifest, recipe_pin, item, 'lance_walk', 'A')
        for mutation in ['job_action', 'closed_action', 'recipe', 'guard', 'source']:
            with self.subTest(mutation=mutation):
                c, j, m = copy.deepcopy(closed), copy.deepcopy(job), copy.deepcopy(manifest)
                if mutation == 'job_action':
                    j['action'] = 'mace_walk'
                elif mutation == 'closed_action':
                    c['action'] = 'mace_walk'
                elif mutation == 'recipe':
                    m['retained_recipe']['sha256'] = 'b' * 64
                elif mutation == 'guard':
                    m['source_guard']['maximum_snapshot_error_m'] = 1
                else:
                    m['source_guard']['source']['action'] = 'different'
                with self.assertRaises(ValueError):
                    gate.baseline_binding_gate(c, j, m, recipe_pin, item, 'lance_walk', 'A')

    def proof(self):
        before = dict(dimensions=[1, 1], values=4, temporary_bytes=16, float32_pixel_sha256='a' * 64)
        return dict(schema='cat-clean-decoded-reload-proof/1', failure=None, original_metadata_hash_retained=True,
                    source_pixels_or_properties_written=False, decoded_unique_proofs=1,
                    peak_temporary_array_bytes=16, temporary_array_limit_bytes=512 * 1024**2,
                    proofs=[dict(equal=True, before=before, after=copy.deepcopy(before))])

    def test_exact_decoded_proof(self):
        gate.reload_gate(self.proof())

    def test_decoded_drift_and_missing_proof_refuse(self):
        for mutation in ['pixels', 'bound', 'empty', 'metadata_only', 'extent']:
            with self.subTest(mutation=mutation):
                value = self.proof()
                if mutation == 'pixels':
                    value['proofs'][0]['after']['float32_pixel_sha256'] = 'b' * 64
                elif mutation == 'bound':
                    value['peak_temporary_array_bytes'] = 513 * 1024**2
                elif mutation == 'empty':
                    value['proofs'] = []
                    value['decoded_unique_proofs'] = 0
                elif mutation == 'metadata_only':
                    value['proofs'][0]['before'].pop('float32_pixel_sha256')
                    value['proofs'][0]['after'].pop('float32_pixel_sha256')
                else:
                    for arm in ['before', 'after']:
                        value['proofs'][0][arm]['values'] = 5
                with self.assertRaises((ValueError, KeyError)):
                    gate.reload_gate(value)

    def test_same_file_control_merge_and_substitution_refusal(self):
        # Metadata-only corpus to test provenance binding, not the native codec.
        owned = gate.ROOT / '_work/cataphract-low-memory-pilot-20261029/test-fixtures'
        owned.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=owned) as temporary:
            root = Path(temporary).resolve()
            self.assertTrue(root.is_relative_to(owned.resolve()))
            original, linked = root / 'original', root / 'linked'
            original.mkdir()
            linked.mkdir()
            actions, merged_rows, scenarios = {}, [], []
            for action, phases in gate.reference.SCENARIOS.items():
                source = original / action
                source.mkdir()
                target = linked / action
                target.mkdir()
                scenario = dict(action=action, phases=phases, width=384, height=384, groundY=240)
                scenarios.append(scenario)
                rows = []
                for phase in phases:
                    for face in range(8):
                        for part in range(80):
                            name = f'{phase}_{face}_{part}.fixture'
                            (source / name).write_bytes(b'owned diagnostic fixture')
                            os.link(source / name, target / name)
                            row = dict(action=action, phase=phase, face=face, part='fixture_' + str(part), file=name,
                                       bytes=24, sha256=hashlib.sha256(b'owned diagnostic fixture').hexdigest())
                            rows.append(row)
                            merged_rows.append(dict(row, file=action + '/' + name))
                actions[action] = dict(core=gate.reference.CORE, source_ref='fixture-source', directory=str(source),
                                       scenarios=[scenario], packets=rows)
            merged = dict(core=gate.reference.CORE, source_ref='fixture-source', directory=str(linked),
                          scenarios=scenarios, packets=merged_rows)
            gate.corpus_gate(merged, actions, 'fixture-source')
            substitute = linked / 'substitute.fixture'
            substitute.write_bytes(b'owned diagnostic fixture')
            bad = copy.deepcopy(merged)
            bad['packets'][0]['file'] = substitute.name
            with self.assertRaisesRegex(ValueError, 'measured native files'):
                gate.corpus_gate(bad, actions, 'fixture-source')
            bad = copy.deepcopy(merged)
            bad['packets'][0]['sha256'] = 'b' * 64
            with self.assertRaisesRegex(ValueError, 'measured native files'):
                gate.corpus_gate(bad, actions, 'fixture-source')


if __name__ == '__main__':
    unittest.main()
