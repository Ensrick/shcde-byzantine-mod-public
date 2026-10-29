"""Bind finite native-pixel/source/resource evidence before a resumable export."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess

import reference

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
COMPARATOR_SHA256 = '6d64b96ecfd58b6e46ba0ecb18df580b78fa0f1a57a76d3048f403351949c562'
PRODUCTION_SOURCE = 'b3b3269eddacc85091784d0eda7616125e156d7b'
PRODUCTION_HASHES = {
    'NativeLayer.cs': '9b6c8352512b09078f789847b6c603517484b13027b65e9223c0e415bb17463b',
    'NativeAssets.cs': '3c9083e78e8c5259beb858c13566295a59df05c1ba156574d5852677b2db45a0',
    'AppearanceState.cs': '1a049db7494c380338d42ecc06a121c9ea761df4d9a3c80c4c40b705552fc2c7'}
GIB = 2 ** 30


def require(value, message):
    if not value:
        raise ValueError(message)


def comparison_gate(report, left, right):
    require(report['schema'] == 'cat-low-memory-comparison/1', 'Comparison schema')
    require(report['passed'] is True and report['synthetic'] is False, 'Actual native comparison must pass')
    require(report['actualProductionDecoderCompositorAndShadow'] is True, 'Production decoder required')
    require(report['productionSourceCommit'] == PRODUCTION_SOURCE and report['productionSourceHashes'] == PRODUCTION_HASHES,
            'Production source changed')
    require(report['packetPairs'] == 1920 and report['compositions'] == 39744, 'Complete finite domain required')
    expected = [{'action': action, 'phases': phases, 'width': 384, 'height': 384, 'groundY': 240}
                for action, phases in reference.SCENARIOS.items()]
    require(report['scenarios'] == expected, 'Exact two-action/three-phase/all-facing scenario required')
    for field in ['rawOriginExtentChanges', 'rawAlphaChanges', 'extentChanges', 'changedColourAlphaBytes',
                  'changedMaskBytes', 'changedShadowBytes', 'maximumMaskByteDifference']:
        require(report[field] == 0, 'Changed native identity channel: ' + field)
    require(0 <= report['maximumColourByteDifference'] <= 1, 'Final RGB tolerance exceeded')
    for name, path in [('left', left), ('right', right)]:
        require(report['manifests'][name] == {'path': str(path.resolve()), 'sha256': reference.pin(path)['sha256']},
                'Comparison manifest changed: ' + name)


def corpus_gate(merged, manifests, source_ref):
    require(merged['core'] == reference.CORE and merged['source_ref'] == source_ref, 'Merged execution identity differs')

    def rows(manifest):
        result = {}
        for row in manifest['packets']:
            identity = tuple(row[name] for name in ['action', 'phase', 'face', 'part'])
            require(identity not in result, 'Duplicate measured packet')
            result[identity] = (row['bytes'], row['sha256'],
                                str((Path(manifest['directory']) / row['file']).resolve()).casefold())
        return result

    expected, scenarios = {}, []
    for action in reference.SCENARIOS:
        manifest = manifests[action]
        require(manifest['core'] == reference.CORE and manifest['source_ref'] == source_ref, 'Measured execution identity differs')
        scenarios.extend(manifest['scenarios'])
        packets = rows(manifest)
        require(not (expected.keys() & packets.keys()), 'Duplicate action identity')
        expected.update(packets)
    require(merged['scenarios'] == scenarios and len(expected) == 1920 and rows(merged) == expected,
            'Compared corpus differs from measured pilot packets')


def measurement_gate(manifests, jobs):
    peak_ws = peak_private = peak_commit = 0
    times = []
    for action, phases in reference.SCENARIOS.items():
        manifest, job = manifests[action], jobs[action]
        require(job['action'] == action and job['exit_code'] == 0 and job['failure'] is None, 'Pilot did not close')
        require(job['samples'] > 0 and 0 < job['elapsedSeconds'] < 900, 'Missing bounded process measurements')
        require(job['minimumPhysicalBytes'] >= 4 * GIB and job['minimumCommitBytes'] >= 4 * GIB,
                'Original resource reserve crossed')
        require(manifest['core'] == reference.CORE, 'Frozen producer changed')
        require(manifest['source_guard']['original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged'] is True,
                'Source guard did not pass')
        rows = manifest['phase_seconds']
        require([row['phase'] for row in rows] == phases, 'Incomplete phase timings')
        times.extend({'action': action, **row} for row in rows)
        require(all(math.isfinite(row['seconds']) and 0 < row['seconds'] <= 121.105 * 1.25 for row in rows),
                'Pilot phase exceeds predeclared 25 percent historical timing allowance')
        peak_ws = max(peak_ws, job['peakResidentBytes'])
        peak_private = max(peak_private, job['peakPrivateBytes'])
        peak_commit = max(peak_commit, job['peakCommitBytes'])
    require(0 < peak_ws <= 8.524 * GIB * .75 and 0 < peak_private <= 11.557 * GIB * .75,
            'Pilot must reduce both historical peak measures by at least 25 percent')
    require(peak_commit >= peak_private, 'Commit peak inconsistent with private measurement')
    return {'passed': True, 'peakResidentBytes': peak_ws, 'peakPrivateBytes': peak_private,
            'peakCommitBytes': peak_commit,
            'admissionPhysicalGiB': math.ceil((peak_ws / GIB + 5) * 2) / 2,
            'admissionCommitGiB': math.ceil((peak_commit / GIB + 5) * 2) / 2,
            'reserveGiB': 4, 'additionalAdmissionMarginGiB': 1,
            'historicalReferenceGiB': {'workingSet': 8.524, 'private': 11.557},
            'limits': 'Historical comparison, not simultaneous A/B. Three phases do not prove full-run peaks or absence of growth.'}, times


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--comparison', required=True, type=Path)
    parser.add_argument('--comparison-job', required=True, type=Path)
    parser.add_argument('--left', required=True, type=Path)
    parser.add_argument('--right', required=True, type=Path)
    parser.add_argument('--evidence', required=True, type=Path)
    parser.add_argument('--preservation', required=True, type=Path)
    parser.add_argument('--bank', required=True, type=Path)
    parser.add_argument('--source-ref', required=True)
    parser.add_argument('--qualification-source-ref', required=True)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    require(not args.out.exists(), 'Preserve existing qualification')
    comparison_gate(reference.read(args.comparison), args.left, args.right)
    dll = HERE / 'comparison/bin/Release/net9.0/Comparator.dll'
    require(reference.pin(dll)['sha256'] == COMPARATOR_SHA256, 'Qualified comparator binary changed')
    comparison_job = reference.read(args.comparison_job)
    require(comparison_job['exit_code'] == 0 and comparison_job['failure'] is None and
            comparison_job['binary'] == reference.pin(dll), 'Actual comparator invocation did not pass')
    require(comparison_job['argv'][1:] == [str(dll), '--left', str(args.left.resolve()), '--right',
                                         str(args.right.resolve()), '--out', str(args.comparison.resolve())],
            'Actual comparator invocation used different inputs')
    qualification_sources = []
    for path in [HERE / 'qualify.py', HERE / 'reference.py']:
        canonical = subprocess.check_output(['git', '-C', str(ROOT), 'show', args.qualification_source_ref + ':' + path.relative_to(ROOT).as_posix()])
        require(path.read_bytes().replace(b'\r\n', b'\n') == canonical, 'Uncommitted qualification implementation')
        qualification_sources.append(reference.pin(path))
    require(reference.protected(args.bank.resolve()) == reference.read(args.preservation),
            'Completed/checkpointed work changed during pilot')
    manifests, jobs, evidence = {}, {}, []
    for action in reference.SCENARIOS:
        manifest = args.evidence / action / 'manifest.json'
        job = args.evidence / (action + '.job.json')
        manifests[action], jobs[action] = reference.read(manifest), reference.read(job)
        evidence.extend([reference.pin(manifest), reference.pin(job)])
        require(manifests[action]['source_ref'] == args.source_ref and jobs[action]['source_ref'] == args.source_ref,
                'Pilot execution source differs')
        reference.frozen_sources(reference.read(args.bank / action / 'recipe.json'))
        for pin in manifests[action]['executed']:
            path = Path(pin['path'])
            require(reference.pin(path) == pin, 'Executed source changed since render')
            canonical = subprocess.check_output(['git', '-C', str(ROOT), 'show', args.source_ref + ':' + path.relative_to(ROOT).as_posix()])
            require(path.read_bytes().replace(b'\r\n', b'\n') == canonical, 'Pilot source differs from committed source')
    corpus_gate(reference.read(args.right), manifests, args.source_ref)
    memory, times = measurement_gate(manifests, jobs)
    memory['evidence'] = evidence
    capture_sources = {path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes().replace(b'\r\n', b'\n')).hexdigest()
                       for path in [HERE / 'capture.py', HERE / 'policy.py']}
    result = {'schema': 'cat-low-memory-native-qualification/1', 'passed': True, 'core': reference.CORE,
              'captureSources': capture_sources,
              'comparison': {**reference.pin(args.comparison), 'passed': True, 'binary': reference.pin(dll)},
              'comparisonInvocation': reference.pin(args.comparison_job),
              'qualificationSourceRef': args.qualification_source_ref, 'qualificationSources': qualification_sources,
              'manifests': [reference.pin(args.left), reference.pin(args.right)],
              'sourceGuards': {'passed': True, 'evidence': evidence}, 'memory': memory,
              'timing': {'phaseSeconds': times, 'historicalMedianSeconds': 121.105,
                         'maximumAllowedSeconds': 121.105 * 1.25, 'simultaneousAB': False},
              'preservation': {'passed': True, 'before': reference.pin(args.preservation)},
              'limits': 'Qualifies only this capture policy and finite native pilot for guarded export continuation. No installation/game or full-action visual acceptance.'}
    reference.save(args.out, result)
    print(json.dumps(reference.pin(args.out)))


if __name__ == '__main__':
    main()
