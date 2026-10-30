"""Strict final-output qualification with separately reported repeat controls."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess

import qualify
import reference

HERE, ROOT, GIB = qualify.HERE, qualify.ROOT, qualify.GIB
BINARY_SHA256 = qualify.COMPARATOR_SHA256
CONTROL_BINARY_SHA256 = 'e04d79c459dcef3f1611060f7c9455da83479bc987477e20ceb2a072c3bd3ffb'
HISTORICAL_SHA256 = '5e8f9575dd87904ecfc8694ed1b48e890a26a8bce725da2a9c6f616f9fa8c4e5'
COMPARATOR_SOURCE = '50f4023709dc20fdbf05a8651b33ff02056feecf'
CONTROL_COMPARATOR_SOURCE = '24b05fbaac8a07bba7995d9e122d3e93882d2288'
PREVIOUS_VARIATION_SHA256 = '3545c66d3b76aca7957bd5a5919638227372dcb0f2aa705c7d8588ebdafcb8ac'
require = qualify.require


def report_gate(value, manifests, *, control_only=False):
    require(value['schema'] == 'cat-native-variation-comparison/2' and
            (control_only or value['passed'] is True) and
            value['synthetic'] is False and value['actualProductionDecoderCompositorAndShadow'] is True,
            'Actual full original-repeat and candidate comparison must pass')
    require(value['productionSourceCommit'] == qualify.PRODUCTION_SOURCE and
            value['productionSourceHashes'] == qualify.PRODUCTION_HASHES, 'Production source changed')
    expected = [{'action': a, 'phases': p, 'width': 384, 'height': 384, 'groundY': 240}
                for a, p in reference.SCENARIOS.items()]
    require(value['scenarios'] == expected, 'Exact complete native scenarios required')
    for name, path in zip(['original', 'repeat', 'candidate'], manifests):
        require(value['manifests'][name] == {'path': str(path.resolve()), 'sha256': reference.sha(path)},
                'Compared manifest changed: ' + name)
    for name in (['originalRepeat'] if control_only else ['originalRepeat', 'originalCandidate']):
        result = value[name]
        require(result['passed'] is True and result['packetPairs'] == 1920 and result['compositions'] == 39744,
                'Missing full native comparison: ' + name)
        require(result['validatedTeamPropagations'] == result['rawTeamChanges'], 'Team quantizer propagation incomplete')
        for field in ['rawOriginExtentChanges', 'rawAlphaChanges', 'rawRgbUlpViolations', 'rawTeamUlpViolations',
                      'constantTeamChanges', 'coveredDepthViolations', 'illegalCrossings', 'extentChanges',
                      'changedColourAlphaBytes', 'changedMaskBytes', 'changedShadowBytes', 'maximumMaskByteDifference']:
            require(result[field] == 0, 'Native legality or final identity failed: ' + field)
        for field in ['maximumRgbUlpDistance', 'maximumTeamUlpDistance', 'maximumDepthDifferenceMm',
                      'maximumCrossingOriginalGapMm', 'maximumColourByteDifference']:
            require(0 <= result[field] <= 1, 'Native/final limit exceeded: ' + field)
    require(value['originalRepeat']['coveredDepthChanges'] > 0, 'Original variability must actually be observed')
    for name in ['originalRepeat', 'originalCandidate']:
        require(type(value[name]['passed']) is bool and value[name]['packetPairs'] == 1920 and
                value[name]['compositions'] == 39744, 'Diagnostic status/coverage changed')
    require(type(value['passed']) is bool and value['passed'] ==
            (value['originalRepeat']['passed'] and value['originalCandidate']['passed']), 'Overall diagnostic status changed')


def reload_gate(value):
    require(value['schema'] == 'cat-clean-decoded-reload-proof/1' and value['failure'] is None and
            value['original_metadata_hash_retained'] is True and value['source_pixels_or_properties_written'] is False,
            'Decoded texture reload proof failed')
    rows = value['proofs']
    require(len(rows) == value['decoded_unique_proofs'] > 0, 'Missing decoded texture proofs')
    require(0 < value['peak_temporary_array_bytes'] <= value['temporary_array_limit_bytes'] == 512 * 1024**2,
            'Decoded proof temporary bound changed')
    for row in rows:
        require(row['equal'] is True and row['before'] == row['after'], 'Decoded texture pixels changed')
        before = row['before']
        require(0 < before['temporary_bytes'] <= 512 * 1024**2 and
                before['temporary_bytes'] == before['values'] * 4, 'Decoded proof extent changed')
        digest = before['float32_pixel_sha256']
        require(len(digest) == 64 and all(c in '0123456789abcdef' for c in digest), 'Missing decoded digest')


def executed_sources(manifest, expected_names):
    pins = manifest['executed']
    require({Path(row['path']).resolve() for row in pins} == {HERE / n for n in expected_names} and
            len(pins) == len(expected_names), 'Executed source domain changed')
    for row in pins:
        path = Path(row['path']).resolve()
        require(reference.pin(path) == row, 'Executed source changed after native render')
        canonical = subprocess.check_output(['git', '-C', str(ROOT), 'show', manifest['source_ref'] + ':' + path.relative_to(ROOT).as_posix()])
        require(path.read_bytes().replace(b'\r\n', b'\n') == canonical, 'Executed source differs from commit')


def source_guard_gate(guard, item):
    require(guard['original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged'] is True and
            guard['source'] == item and 0 <= guard['maximum_snapshot_error_m'] < 4e-6, 'Native source guard changed')


def baseline_binding_gate(closed, job, manifest, recipe_pin, item, action, arm):
    require(closed['schema'] == 'cat-frozen-native-repeat/1' and closed['action'] == job['action'] == action,
            'Original control action binding changed')
    require(closed['source_guard'] == manifest['source_guard'] and manifest['retained_recipe'] == recipe_pin,
            'Original control recipe/guard binding changed')
    require(manifest['arm'] == arm and manifest['source_ref'] == job['source_ref'] == closed['source_ref'],
            'Original execution identity changed')
    source_guard_gate(manifest['source_guard'], item)


def corpus_gate(merged, actions, source_ref):
    """Control merge may use same-file hardlinks; candidate paths remain direct."""
    require(merged['source_ref'] == source_ref and merged['core'] == reference.CORE, 'Corpus source identity changed')
    expected, scenarios = {}, []
    for action in reference.SCENARIOS:
        value = actions[action]
        require(value['source_ref'] == source_ref and value['core'] == reference.CORE, 'Action source identity changed')
        scenarios.extend(value['scenarios'])
        for row in value['packets']:
            key = tuple(row[n] for n in ['action', 'phase', 'face', 'part'])
            require(key not in expected, 'Duplicate action packet')
            expected[key] = (row, Path(value['directory']) / row['file'])
    require(merged['scenarios'] == scenarios and len(expected) == len(merged['packets']) == 1920,
            'Compared corpus coverage differs')
    seen = set()
    for row in merged['packets']:
        key = tuple(row[n] for n in ['action', 'phase', 'face', 'part'])
        require(key in expected and key not in seen, 'Compared corpus identity differs')
        seen.add(key)
        original, path = expected[key]
        require((row['bytes'], row['sha256']) == (original['bytes'], original['sha256']) and
                os.path.samefile(path, Path(merged['directory']) / row['file']),
                'Compared corpus differs from measured native files')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--work', required=True, type=Path)
    parser.add_argument('--evidence', required=True, type=Path)
    parser.add_argument('--bank', required=True, type=Path)
    parser.add_argument('--source-ref', required=True)
    parser.add_argument('--qualification-source-ref', required=True)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    work, evidence, bank = args.work.resolve(), args.evidence.resolve(), args.bank.resolve()
    require(not args.out.exists(), 'Preserve prior qualification')
    paths = [work / 'baseline_A_manifest.json', work / 'baseline_A2_manifest.json', work / 'cache_candidate_manifest.json']
    report = work / 'cache_strict_comparison.json'
    qualify.comparison_gate(reference.read(report), paths[0], paths[2])
    binary = HERE / 'comparison/bin/Release/net9.0/Comparator.dll'
    require(reference.sha(binary) == BINARY_SHA256, 'Unchanged strict comparator changed')
    invocation_path = work / 'cache_strict_job.json'
    invocation = reference.read(invocation_path)
    require(invocation['exit_code'] == 0 and invocation['failure'] is None and invocation['binary'] == reference.pin(binary),
            'Actual strict comparison did not close')
    require(invocation['argv'][1:] == [str(binary), '--left', str(paths[0]), '--right', str(paths[2]),
                                     '--out', str(report)], 'Different actual strict comparison inputs')
    control_report_path = work / 'variation.json'
    control_report = reference.read(control_report_path)
    report_gate(control_report, paths, control_only=True)
    control_binary = HERE / 'variation/bin/Release/net9.0/Variation.dll'
    require(reference.sha(control_binary) == CONTROL_BINARY_SHA256, 'Repeat control comparator changed')
    control_invocation_path = work / 'variation_job.json'
    control_invocation = reference.read(control_invocation_path)
    require(control_invocation['failure'] is None and control_invocation['exit_code'] ==
            (0 if control_report['passed'] else 1) and control_invocation['binary'] == reference.pin(control_binary),
            'Repeat control invocation/status changed')
    require(control_invocation['argv'][1:] == [str(control_binary), '--original', str(paths[0]), '--repeat', str(paths[1]),
            '--candidate', str(paths[2]), '--out', str(control_report_path)], 'Different repeat control inputs')
    historical = work / 'comparison.json'
    require(reference.sha(historical) == HISTORICAL_SHA256 and reference.read(historical)['passed'] is False,
            'Historical strict failure changed')
    previous_variation = work / 'variation_preflight.json'
    previous = reference.read(previous_variation)
    require(reference.sha(previous_variation) == PREVIOUS_VARIATION_SHA256 and previous['passed'] is False and
            previous['schema'] == 'cat-native-variation-comparison/1', 'Previous native model failure changed')
    preservation = work / 'reference/completed_work_before.json'
    require(reference.protected(bank) == reference.read(preservation), 'Completed/checkpointed work changed')
    candidate, jobs, baseline, baseline_evidence, source_evidence = {}, {}, {'A': {}, 'A2': {}}, [], []
    for action in reference.SCENARIOS:
        recipe = reference.read(bank / action / 'recipe.json')
        reference.frozen_sources(recipe)
        candidate_root = evidence / 'cache_only'
        path = candidate_root / action / 'manifest.json'
        candidate[action] = reference.read(path)
        jobs[action] = reference.read(candidate_root / (action + '.job.json'))
        require(candidate[action]['source_ref'] == jobs[action]['source_ref'] == args.source_ref, 'Candidate execution changed')
        executed_sources(candidate[action], ['cache_capture.py', 'cache_pilot.py', 'policy.py', 'reference.py', 'pilot.py'])
        source_guard_gate(candidate[action]['source_guard'], recipe['action'])
        source_evidence.extend([reference.pin(path), reference.pin(candidate_root / (action + '.job.json'))])
        folder = evidence / 'baseline_repeat' / action
        closed = reference.read(folder / 'CLOSED.json')
        job_path = evidence / 'baseline_repeat' / (action + '.job.json')
        job = reference.read(job_path)
        require(job['exit_code'] == 0 and job['failure'] is None and job['samples'] > 0 and
                min(job['minimumPhysicalBytes'], job['minimumCommitBytes']) >= 4 * GIB and
                0 < job['elapsedSeconds'] < 1200, 'Original control did not close under guards')
        require(closed['qualified'] is False and closed['packets_per_arm'] == len(reference.SCENARIOS[action]) * 640,
                'Original control domain or status changed')
        proof_path = folder / 'decoded_reload_proof.json'
        reload_gate(reference.read(proof_path))
        require(closed['decoded_reload_proof'] == reference.pin(proof_path), 'Reload proof changed since original close')
        for arm in ['A', 'A2']:
            arm_path = folder / arm / 'manifest.json'
            value = reference.read(arm_path)
            require(closed['manifests'][arm] == reference.pin(arm_path), 'Original action manifest changed')
            baseline_binding_gate(closed, job, value, reference.pin(bank / action / 'recipe.json'), recipe['action'], action, arm)
            require(value['decoded_reload_proof'] == reference.pin(proof_path), 'Manifest reload proof differs')
            executed_sources(value, ['baseline_repeat.py', 'capture.py', 'policy.py', 'reference.py', 'pilot.py'])
            baseline[arm][action] = value
            baseline_evidence.append(reference.pin(arm_path))
        baseline_evidence.extend([reference.pin(folder / 'CLOSED.json'), reference.pin(job_path), reference.pin(proof_path)])
    for arm, path in zip(['A', 'A2'], paths):
        corpus_gate(reference.read(path), baseline[arm], baseline[arm]['lance_walk']['source_ref'])
    corpus_gate(reference.read(paths[2]), candidate, args.source_ref)
    memory, times = qualify.measurement_gate(candidate, jobs)
    memory['evidence'] = source_evidence
    qualification_sources = []
    for name in ['qualify_variation.py', 'qualify.py', 'reference.py']:
        path = HERE / name
        canonical = subprocess.check_output(['git', '-C', str(ROOT), 'show', args.qualification_source_ref + ':' + path.relative_to(ROOT).as_posix()])
        require(path.read_bytes().replace(b'\r\n', b'\n') == canonical, 'Uncommitted qualification implementation')
        qualification_sources.append(reference.pin(path))
    comparator_sources = []
    for directory, source_ref, names in [
            ('comparison', COMPARATOR_SOURCE, ['Program.cs', 'Comparator.csproj', 'README.md', 'test_comparator.py']),
            ('variation', CONTROL_COMPARATOR_SOURCE, ['Program.cs', 'Variation.csproj', 'README.md', 'test_variation.py'])]:
        for name in names:
            path = HERE / directory / name
            canonical = subprocess.check_output(['git', '-C', str(ROOT), 'show', source_ref + ':' + path.relative_to(ROOT).as_posix()])
            require(path.read_bytes().replace(b'\r\n', b'\n') == canonical, 'Uncommitted comparison implementation')
            comparator_sources.append(dict(reference.pin(path), source_ref=source_ref))
    result = dict(schema='cat-low-memory-native-qualification/3', passed=True, core=reference.CORE,
        implementation='frozen-all-tiles-clean-cache-v1',
        captureSources={p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes().replace(b'\r\n', b'\n')).hexdigest()
                        for p in [HERE / 'cache_capture.py', HERE / 'policy.py']},
        comparison=dict(reference.pin(report), passed=True, kind='strict-final-output-with-original-repeat-controls', binary=reference.pin(binary)),
        comparisonInvocation=reference.pin(invocation_path), manifests=[reference.pin(p) for p in paths],
        originalRepeatControl=dict(report=reference.pin(control_report_path), invocation=reference.pin(control_invocation_path),
            binary=reference.pin(control_binary), originalRepeatPassed=True, reportPassed=control_report['passed'],
            candidateDiagnosticPassed=control_report['originalCandidate']['passed']),
        qualificationSourceRef=args.qualification_source_ref, qualificationSources=qualification_sources,
        comparatorSourceRef=COMPARATOR_SOURCE, comparatorSources=comparator_sources, baselineControls=dict(passed=True, evidence=baseline_evidence),
        strictHistoricalComparison=dict(reference.pin(historical), passed=False),
        previousVariationComparison=dict(reference.pin(previous_variation), passed=False),
        sourceGuards=dict(passed=True, evidence=source_evidence + baseline_evidence), memory=memory,
        timing=dict(phaseSeconds=times, historicalMedianSeconds=121.105, maximumAllowedSeconds=121.105 * 1.25, simultaneousAB=False),
        preservation=dict(passed=True, before=reference.pin(preservation)),
        limits='Finite three-phase unchanged strict FINAL output gates against a matched original renderer. Original-repeat numerical control is separate; overall/native-candidate diagnostic failures remain explicit. No raw RGB half-ULP promise. Full-run growth, full-action/author review and installation remain separate.')
    reference.save(args.out, result)
    print(reference.pin(args.out))


if __name__ == '__main__':
    main()
