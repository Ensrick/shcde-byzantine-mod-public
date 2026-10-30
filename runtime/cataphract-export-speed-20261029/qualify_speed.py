"""Assemble real speed evidence; the shared continuation validator owns all gates.

This command never renders or writes a bank. An immutable receipt is written
only after the exact same validator used by continuation accepts every input.
"""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

import continue_speed as consumer

def verify_archives(proof_archives, manifests):
    """Read every retained native member once, bounded, without extraction."""
    if len(proof_archives) != len(manifests):
        raise ValueError('Native archive roles differ')
    for proof, manifest in zip(proof_archives, manifests):
        packets = manifest['packets']
        expected = {row['file']: row for row in packets}
        if len(expected) != len(packets):
            raise ValueError('Duplicate native packet filename')
        with zipfile.ZipFile(proof['archive']['path']) as archive:
            members = archive.infolist()
            if len(members) != len(expected) or {row.filename for row in members} != set(expected):
                raise ValueError('Native archive members differ')
            for member in members:
                row = expected[member.filename]
                if member.is_dir() or member.flag_bits & 1 or member.compress_type != zipfile.ZIP_STORED or member.file_size != row['bytes']:
                    raise ValueError('Native archive storage/size differs')
                digest, count = hashlib.sha256(), 0
                with archive.open(member) as stream:
                    for block in iter(lambda: stream.read(4*1024*1024), b''):
                        count += len(block)
                        if count > row['bytes']:
                            raise ValueError('Native archive member exceeds declared bytes')
                        digest.update(block)
                if count != row['bytes'] or digest.hexdigest() != row['sha256']:
                    raise ValueError('Native archive member content differs')


def build_receipt(args):
    control = consumer.control
    base = control.pin(args.base_qualification)
    if base['sha256'] != args.base_qualification_sha256:
        raise ValueError('Base qualification changed')
    baseline = control.read(args.baseline)
    candidate = control.read(args.candidate)
    job = control.read(args.candidate_supervision)
    report = control.read(args.comparison)
    invocation = control.read(args.comparison_invocation)
    legal = getattr(args, 'quality_strategy', 'strict') == 'legal-original-field'
    manifests, jobs = [baseline], [control.pin(args.baseline_supervision)]
    if legal:
        if not all((args.repeat, args.repeat_supervision, args.strict_comparison, args.strict_invocation,
                    args.strict_historical_comparison, args.strict_historical_invocation)):
            raise ValueError('Legal-reference strategy needs repeat and preserved strict evidence')
        manifests.append(control.read(args.repeat)); jobs.append(control.pin(args.repeat_supervision))
    manifests.append(candidate); jobs.append(control.pin(args.candidate_supervision))
    policy = dict(affinity=job['affinity'], exrCodec=candidate['quality']['exr_codec'],
                  capturePolicy=candidate['capture_policy'], shadowPolicy=candidate.get('shadow_policy', 'original'),
                  threads=candidate['quality']['threads'], samples=candidate['quality']['samples'])
    sources = consumer.speed_source_pins(args.source_ref, policy)
    captures = ['runtime/cataphract-export-speed-20261029/'+name for name in consumer.selected_capture_names(policy)]
    manifest_pins = [control.pin(args.baseline)] + ([control.pin(args.repeat)] if legal else []) + [control.pin(args.candidate)]
    comparison = dict(**control.pin(args.comparison), passed=report['passed'], binary=invocation['binary'])
    if legal:
        comparison.update(kind='legal-original-field-reference-v1', qualityPassed=True,
                          originalRepeatPassed=report['originalRepeat']['passed'], candidatePassed=report['originalCandidate']['passed'])
    value = dict(schema='cat-native-speed-qualification/'+('2' if legal else '1'), passed=True if legal else report['passed'], core=control.CORE,
        implementation=consumer.implementation_for(policy), sourceRef=args.source_ref, continuationSources=sources,
        captureSources={capture: sources[capture] for capture in captures}, baseQualification=base, policy=policy,
        manifests=manifest_pins, comparison=comparison,
        comparisonInvocation=control.pin(args.comparison_invocation),
        timing=dict(passed=True, minimumImprovementFraction=args.minimum_improvement_fraction,
                    baselinePhaseSeconds=baseline['phase_seconds'], candidatePhaseSeconds=candidate['phase_seconds']),
        memory=dict(passed=True, evidence=jobs),
        proofArchives=control.read(args.proof_archives),
        qualificationSourceRef=args.qualification_source_ref or args.source_ref,
        qualificationSources=[control.pin(Path(__file__).resolve())])
    if legal:
        strict = control.read(args.strict_comparison)
        strict_invocation = control.read(args.strict_invocation)
        value['strictComparison'] = dict(**control.pin(args.strict_comparison),
             passed=strict['passed'], binary=strict_invocation['binary'])
        value['strictComparisonInvocation'] = control.pin(args.strict_invocation)
        historical = control.read(args.strict_historical_comparison)
        historical_invocation = control.read(args.strict_historical_invocation)
        value['strictHistoricalComparison'] = dict(**control.pin(args.strict_historical_comparison),
             passed=historical['passed'], binary=historical_invocation['binary'])
        value['strictHistoricalInvocation'] = control.pin(args.strict_historical_invocation)
    if getattr(args, 'calibrate_memory', False):
        value['memory']['measuredActionAdmission'] = consumer.measured_action_admission(
            value['memory']['evidence'][-1], value['manifests'][-1])
    verify_archives(value['proofArchives'], manifests)
    # No local admission predicates: validates actual native output/coverage, both
    # phase improvements, closed jobs/reserves, invocation and committed sources.
    return consumer.validate_speed_receipt(value, base, args.source_ref)


def publish(args):
    output = Path(args.out).resolve()
    if not output.is_relative_to((consumer.ROOT/'_work').resolve()):
        raise ValueError('Keep qualification evidence in retained project work')
    if output.exists():
        raise ValueError('Preserve the existing qualification receipt')
    value = build_receipt(args)
    with output.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, indent=2)
        stream.write('\n')
    return consumer.control.pin(output)


def main():
    parser = argparse.ArgumentParser()
    for name in ['baseline', 'candidate', 'baseline-supervision', 'candidate-supervision', 'comparison',
                 'comparison-invocation', 'base-qualification', 'base-qualification-sha256', 'proof-archives', 'source-ref', 'out']:
        parser.add_argument('--' + name, required=True)
    parser.add_argument('--qualification-source-ref')
    parser.add_argument('--minimum-improvement-fraction', type=float, default=.15)
    parser.add_argument('--calibrate-memory', action='store_true')
    parser.add_argument('--quality-strategy', choices=['strict', 'legal-original-field'], default='strict')
    for name in ['repeat', 'repeat-supervision', 'strict-comparison', 'strict-invocation',
                 'strict-historical-comparison', 'strict-historical-invocation']:
        parser.add_argument('--'+name)
    args = parser.parse_args()
    print(json.dumps(publish(args)))


if __name__ == '__main__':
    main()
