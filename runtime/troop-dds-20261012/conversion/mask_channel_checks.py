"""Focused offline controls for the supplemental recorded mask-channel gate."""
import copy
import argparse
import json
from pathlib import Path
import tempfile

import mask_channels as gate


def run(quality):
    checks = 0
    def check(value, label):
        nonlocal checks
        if not value:
            raise AssertionError(label)
        checks += 1
    def refuses(action, label):
        nonlocal checks
        try:
            action()
        except (ValueError, KeyError):
            checks += 1
            return
        raise AssertionError(label)
    original, limits = gate.thresholds(quality)
    check(limits['visibleWeightedBlueAlpha'] == {'mae': 3.0, 'p99': 24}, 'Exact original weighted bounds')
    check(limits['maskPageRawAlpha'] == {'max': 64, 'mae': 2.0, 'p99': 24}, 'Exact original raw alpha bounds')
    channel = {'samples': 10, 'mae': 0.0, 'p99': 0.0, 'max': 0.0}
    row = {'bank': 'bank', 'page': 0, 'slot': 7, 'alternate': 0, 'passed': True, 'failures': [],
           'alpha': dict(channel, samples=12),
           'maskVisibleWeighted': {name: dict(channel) for name in gate.CHANNELS}}
    check(gate.channel_failures(row, 12, limits) == [], 'Exact blue/alpha passes')
    for name in ('blue', 'alpha'):
        for field, value in (('mae', 3.01), ('p99', 24.01)):
            changed = copy.deepcopy(row)
            changed['maskVisibleWeighted'][name].update({field: value, 'max': 100.0})
            check(name + ':' + field in gate.channel_failures(changed, 12, limits), 'Channel overbound refuses')
    boundary = copy.deepcopy(row)
    for name in ('blue', 'alpha'):
        boundary['maskVisibleWeighted'][name].update(mae=3.0, p99=24.0, max=24.0)
    check(gate.channel_failures(boundary, 12, limits) == [], 'Boundary values do not relax bounds')
    page = {'source': 'mask.png', 'logicalWidth': 3, 'logicalHeight': 4,
            'quality': {'allPixels': [dict(channel, samples=12) for _ in range(4)],
                        'nonzeroSourcePixels': [dict(channel) for _ in range(4)]}}
    check(gate.page_alpha_failures(page, limits) == [], 'Exact recorded page alpha passes')
    for scope in ('allPixels', 'nonzeroSourcePixels'):
        for key, value in (('max', 65.0), ('mae', 2.01), ('p99', 25.0)):
            changed = copy.deepcopy(page)
            changed['quality'][scope][3].update({key: value, 'max': max(value, 65.0)})
            check(bool(gate.page_alpha_failures(changed, limits)), 'Raw page alpha overbound refuses')
    changed = copy.deepcopy(page); changed['quality']['allPixels'][3]['samples'] = 11
    refuses(lambda: gate.page_alpha_failures(changed, limits), 'Wrong logical page area accepted')
    changed = copy.deepcopy(page); del changed['quality']['nonzeroSourcePixels']
    refuses(lambda: gate.page_alpha_failures(changed, limits), 'Missing page ROI alpha accepted')
    for key, value in (('samples', 13), ('samples', True), ('mae', float('nan')), ('p99', -1), ('max', 256)):
        bad = dict(channel); bad[key] = value
        refuses(lambda: gate.metric(bad, 12), 'Corrupt channel metric accepted')
    bad = dict(channel, samples=0, max=1)
    refuses(lambda: gate.metric(bad, 12), 'Zero-sample error accepted')
    for mutation in ('missing-alpha', 'missing-blue', 'extra-channel', 'wrong-frame-area', 'unequal-visible-samples', 'original-failure'):
        bad = copy.deepcopy(row)
        if mutation.startswith('missing-'): del bad['maskVisibleWeighted'][mutation[8:]]
        elif mutation == 'extra-channel': bad['maskVisibleWeighted']['extra'] = channel
        elif mutation == 'wrong-frame-area': bad['alpha']['samples'] = 11
        elif mutation == 'unequal-visible-samples': bad['maskVisibleWeighted']['blue']['samples'] = 9
        elif mutation == 'original-failure': bad['passed'] = False
        refuses(lambda: gate.channel_failures(bad, 12, limits), 'Incomplete/corrupt report accepted')
    refuses(lambda: gate.parse('{"alpha":1,"alpha":2}'), 'Duplicate JSON key accepted')
    refuses(lambda: gate.parse('{"alpha":NaN}'), 'Non-finite JSON accepted')
    with tempfile.TemporaryDirectory(prefix='mask-channel-controls-') as temporary:
        root = Path(temporary)
        report = root / 'report.jsonl'
        report.write_text(json.dumps(row) + '\n')
        expected = {'bank': {(0, 7, 0): (12, 'bank/page0_m.png')}}
        failures = []
        check(gate.consume_report(report, copy.deepcopy(expected), limits, 'frame', failures.append) == 1
              and not failures, 'Exact frame identity consumed once')
        report.write_text(json.dumps(row) + '\n' + json.dumps(row) + '\n')
        refuses(lambda: gate.consume_report(report, copy.deepcopy(expected), limits, 'frame', failures.append), 'Duplicate frame accepted')
        report.write_text('')
        refuses(lambda: gate.consume_report(report, copy.deepcopy(expected), limits, 'frame', failures.append), 'Missing frame accepted')
        bad = dict(row, slot=8)
        report.write_text(json.dumps(bad) + '\n')
        refuses(lambda: gate.consume_report(report, copy.deepcopy(expected), limits, 'frame', failures.append), 'Unexpected frame accepted')
        bad = dict(row, alternate=False)
        report.write_text(json.dumps(bad) + '\n')
        refuses(lambda: gate.consume_report(report, copy.deepcopy(expected), limits, 'frame', failures.append), 'Boolean frame identity accepted')
        standing = dict(row, bank='standing', facing=2)
        report.write_text(json.dumps(standing) + '\n')
        expected_standing = {('standing', 2): (12, 'standing_m.png')}
        check(gate.consume_report(report, copy.deepcopy(expected_standing), limits, 'standing', failures.append) == 1,
              'Exact standing facing consumed once')
        report.write_text(json.dumps(dict(standing, facing=3)) + '\n')
        refuses(lambda: gate.consume_report(report, copy.deepcopy(expected_standing), limits, 'standing', failures.append), 'Unexpected standing facing accepted')
        report.write_text(json.dumps(row) + '\n')
        fingerprint = gate.sha(report)
        gate.bound(report, fingerprint)
        report.write_text(json.dumps(row) + '\n\n')
        refuses(lambda: gate.bound(report, fingerprint), 'Corrupted report binding accepted')
        refuses(lambda: gate.within(root, '../escape'), 'Escaping bound file path accepted')
        mutated_quality = root / 'quality.py'
        mutated_quality.write_bytes(quality.read_bytes() + b'\n# mutation\n')
        refuses(lambda: gate.thresholds(mutated_quality), 'Changed original quality source accepted')
    return checks


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--quality-source', required=True, help='Exact ce5af committed production export quality.py')
    args = parser.parse_args()
    print('PASS:', run(Path(args.quality_source).resolve()), 'supplemental mask-channel controls; no conversion/game execution')
