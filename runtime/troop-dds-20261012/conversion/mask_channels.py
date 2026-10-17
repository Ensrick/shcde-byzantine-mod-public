"""Shader-R/G mask receipt over the complete direct-conversion reports.

No image, metadata or loader is changed. All raw report identities must match
the original captured frame tables. Recorded metrics are consumed, not decoded
or measured again; native shader behavior remains outside this gate.
"""
import argparse
import ast
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
from mask_policy import CUTOFFS, MASK_POLICY, require_encoding, shader_policy

BASELINE_SHA = '43343f686598ff6fa44f3c2792f3aeeabfcef693c870054467255f0d95a43064'
QUALITY_SHA = '6795a66d07d0545da7de1dbc68f2117976b6260a70ce3f0c913bb597c60fe0b1'
FRAME_HEADER = 'slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu'
CHANNELS = ('redTeamTint', 'greenChop', 'blue', 'alpha')


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate JSON key: ' + key)
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError('Non-finite JSON number: ' + value)


def parse(text):
    return json.loads(text, object_pairs_hook=unique_object, parse_constant=reject_constant)


def read_json(path):
    return parse(Path(path).read_text(encoding='utf-8-sig'))


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def within(root, name):
    result = (root / name).resolve()
    if not result.is_relative_to(root.resolve()):
        raise ValueError('Input path escapes its bound tree: ' + str(name))
    return result


def bound(path, expected):
    actual = sha(path)
    if actual != expected:
        raise ValueError('Input hash differs from its declared binding: ' + str(path))
    return {'sha256': actual, 'bytes': path.stat().st_size}


def thresholds(path):
    bound(path, QUALITY_SHA)
    tree = ast.parse(path.read_text(encoding='utf-8'))
    declarations = [node for node in tree.body if isinstance(node, ast.Assign)
                    and any(isinstance(target, ast.Name) and target.id == 'LIMITS' for target in node.targets)]
    if len(declarations) != 1:
        raise ValueError('Frozen quality source has no unique literal LIMITS')
    limits = ast.literal_eval(declarations[0].value)
    expected = {'weightedMaskMae': 3.0, 'weightedMaskP99': 24,
                'alphaMax': 64, 'alphaMae': 2.0, 'alphaP99': 24}
    if any(limits[key] != value for key, value in expected.items()):
        raise ValueError('Original numerical limits changed')
    return limits, {'visibleWeightedRG': {'mae': limits['weightedMaskMae'], 'p99': limits['weightedMaskP99']}}


def metric(value, maximum_samples):
    if not isinstance(value, dict) or set(value) != {'samples', 'mae', 'p99', 'max'}:
        raise ValueError('Malformed recorded channel metric')
    samples = value['samples']
    if type(samples) is not int or samples < 0 or samples > maximum_samples:
        raise ValueError('Recorded channel sample count is outside its original rectangle')
    for key in ('mae', 'p99', 'max'):
        number = value[key]
        if type(number) not in (int, float) or not math.isfinite(number) or not 0 <= number <= 255:
            raise ValueError('Invalid recorded channel error')
    if value['p99'] > value['max'] or value['mae'] > value['max']:
        raise ValueError('Recorded percentile/mean exceeds the maximum')
    if samples == 0 and any(value[k] != 0 for k in ('mae', 'p99', 'max')):
        raise ValueError('A zero-sample metric contains errors')
    return value


def channel_failures(row, area, limits):
    if row.get('passed') is not True or row.get('failures') != []:
        raise ValueError('Original frame fidelity is not passing')
    alpha = metric(row.get('alpha'), area)
    if alpha['samples'] != area:
        raise ValueError('Original frame alpha sample count differs from captured rectangle')
    weighted = row.get('maskVisibleWeighted')
    if not isinstance(weighted, dict) or set(weighted) != set(CHANNELS):
        raise ValueError('Missing or unexpected mask channels')
    channels = {name: metric(weighted[name], area) for name in CHANNELS}
    if len({m['samples'] for m in channels.values()}) != 1:
        raise ValueError('Mask channels do not cover the same original visible pixels')
    cutoffs = row.get('sevenCutoffAlphaCPU')
    if (row.get('maskPolicySchema') != MASK_POLICY['schema'] or not isinstance(cutoffs, dict)
            or set(cutoffs) != {str(value) for value in CUTOFFS}
            or any(metric(value, area)['samples'] != area for value in cutoffs.values())):
        raise ValueError('Missing complete seven-cutoff CPU diagnostics')
    return [name + ':' + key for name in ('redTeamTint', 'greenChop') for key in ('mae', 'p99')
            if channels[name][key] > limits['visibleWeightedRG'][key]]


def page_alpha_failures(row, limits):
    area = row['logicalWidth'] * row['logicalHeight']
    failures = []
    for scope in ('allPixels', 'nonzeroSourcePixels'):
        channels = row.get('quality', {}).get(scope)
        if not isinstance(channels, list) or len(channels) != 4:
            raise ValueError('Missing raw mask-page RGBA metric array')
        channels = [metric(channel, area) for channel in channels]
        if len({channel['samples'] for channel in channels}) != 1:
            raise ValueError('Mask-page channels do not cover the same logical region')
        alpha = channels[3]
        if scope == 'allPixels' and alpha['samples'] != area:
            raise ValueError('Mask-page alpha samples differ from original logical pixels')
        # Validate the diagnostic record/coverage, but mask A is unread by this shader.
        # Its magnitude cannot cause fitting, rejection or a fabricated old raw-A PASS.
    return failures


def captured_inputs(source, index_path, mapping, census):
    bound(index_path, BASELINE_SHA)
    index = read_json(index_path)
    if index.get('schema') != 'troop_dds_baseline/1' or index.get('complete') is not True:
        raise ValueError('Incomplete capture')
    if source.resolve() != (index_path.parent / 'art').resolve():
        raise ValueError('Original art does not belong to the bound capture')
    records = {}
    for row in index['records']:
        if not row['copy'].startswith('art/'):
            continue
        if (row['copy'][4:] != row['source'] or row['stableDuringCopy'] is not True
                or row['copyMatchesSource'] is not True
                or row['sourceSha256Before'] != row['sha256'] or row['sourceSha256After'] != row['sha256']
                or row['source'] in records):
            raise ValueError('Unstable or ambiguous captured art')
        records[row['source']] = row['sha256']
    if (mapping.get('schema') != 'troop_dds_conversion/1' or mapping.get('complete') is not True
            or mapping.get('quality', {}).get('passed') is not True
            or mapping.get('companionQuality', {}).get('passed') is not True):
        raise ValueError('Supplemental gate requires the complete passing conversion map')
    assets = {row['path']: row for row in census['assets']}
    if (len(assets) != 983 or census['baselineIndexSha256'] != BASELINE_SHA
            or len(mapping['files']) != len(assets) or {r['source'] for r in mapping['files']} != set(assets)):
        raise ValueError('Conversion map differs from the exact original census')
    by_path = {}
    for row in mapping['files']:
        original = assets[row['source']]
        if (row['oldSHA256'] != original['sha256'] or records.get(row['source']) != row['oldSHA256']
                or row['role'] != original['role']
                or [row['logicalWidth'], row['logicalHeight']] != original['dimensions']
                or row['target'] != Path(row['source']).with_suffix('.dds').as_posix()):
            raise ValueError('Map source identity/dimensions changed: ' + row['source'])
        by_path[row['source']] = row
    return records, by_path


def expected_frames(source, records, by_path):
    expected, tables, count = {}, {}, 0
    for relative in sorted(records):
        if Path(relative).name != 'frames.tsv':
            continue
        table = within(source, relative)
        bound(table, records[relative])
        bank = Path(relative).parent.as_posix()
        lines = table.read_text(encoding='utf-8-sig').splitlines()
        if not lines or lines[0] != FRAME_HEADER:
            raise ValueError('Unexpected captured frame table header')
        identities, slots = {}, set()
        for line in lines[1:]:
            if not line:
                continue
            fields = line.split('\t')
            if len(fields) != 10:
                raise ValueError('Corrupt captured frame row')
            slot, alternate, page, x, y, width, height = map(int, fields[:7])
            identity = (page, slot, alternate)
            mask_path = bank + '/page' + str(page) + '_m.png'
            mask = by_path.get(mask_path)
            if (slot < 0 or alternate not in (0, 1) or (slot, alternate) in slots or mask is None
                    or x < 0 or y < 0 or width <= 0 or height <= 0
                    or x + width > mask['logicalWidth'] or y + height > mask['logicalHeight']
                    or not all(math.isfinite(float(v)) for v in fields[7:]) or float(fields[9]) <= 0):
                raise ValueError('Captured frame identity/bounds changed')
            slots.add((slot, alternate))
            identities[identity] = (width * height, mask_path)
            count += 1
        expected[bank] = identities
        tables[relative] = records[relative]
    return expected, tables, count


def expected_standing(source, records, by_path):
    root = 'BepInEx/plugins/ByzantineTeamHeraldry/'
    tables = {root + name: records[root + name] for name in ('standing-pages.tsv', 'standing-frames.tsv')}
    for path, fingerprint in tables.items():
        bound(within(source, path), fingerprint)
    pages = {}
    for line in (source / root / 'standing-pages.tsv').read_text().splitlines():
        if not line or line.startswith('#'):
            continue
        f = line.split('\t')
        if len(f) != 5 or f[0] in pages:
            raise ValueError('Invalid captured standing page')
        mask_path = root + f[3]
        mask = by_path[mask_path]
        if mask['oldSHA256'] != f[4]:
            raise ValueError('Standing mask lost original hash binding')
        pages[f[0]] = mask_path
    expected = {}
    for line in (source / root / 'standing-frames.tsv').read_text().splitlines():
        if not line or line.startswith('#'):
            continue
        f = line.split('\t')
        if len(f) != 8 or f[0] not in pages:
            raise ValueError('Invalid captured standing frame')
        face, x, y, width, height = map(int, f[1:6])
        identity = (f[0], face)
        mask = by_path[pages[f[0]]]
        if (face not in range(8) or identity in expected or x < 0 or y < 0 or width <= 0 or height <= 0
                or x + width > mask['logicalWidth'] or y + height > mask['logicalHeight']
                or not all(math.isfinite(float(v)) for v in f[6:])):
            raise ValueError('Standing frame identity/bounds changed')
        expected[identity] = (width * height, pages[f[0]])
    if any(sum(1 for identity in expected if identity[0] == name) != 8 for name in pages):
        raise ValueError('Captured standing bank lacks exactly eight facings')
    return expected, tables


def identity_digest(frames, standing):
    digest = hashlib.sha256()
    for bank, entries in sorted(frames.items()):
        for identity, value in sorted(entries.items()):
            digest.update((json.dumps(['frame', bank, *identity, *value], separators=(',', ':')) + '\n').encode())
    for identity, value in sorted(standing.items()):
        digest.update((json.dumps(['standing', *identity, *value], separators=(',', ':')) + '\n').encode())
    return digest.hexdigest()


def consume_report(path, expected, limits, kind, failure_sink):
    count = 0
    with path.open('r', encoding='utf-8') as stream:
        for line_number, line in enumerate(stream, 1):
            if not line.strip():
                raise ValueError('Blank/missing report row')
            row = parse(line)
            if kind == 'frame':
                fields = [row.get(key) for key in ('page', 'slot', 'alternate')]
                if any(type(value) is not int for value in fields) or not isinstance(row.get('bank'), str):
                    raise ValueError('Corrupt raw frame identity')
                bank = expected.get(row['bank'])
                if bank is None or tuple(fields) not in bank:
                    raise ValueError('Duplicate or unexpected raw frame identity')
                area, mask_path = bank.pop(tuple(fields))
                identity = [row['bank'], *fields]
            else:
                if type(row.get('facing')) is not int or not isinstance(row.get('bank'), str):
                    raise ValueError('Corrupt raw standing identity')
                identity = (row['bank'], row['facing'])
                if identity not in expected:
                    raise ValueError('Duplicate or unexpected raw standing identity')
                area, mask_path = expected.pop(identity)
            failures = channel_failures(row, area, limits)
            if failures:
                failure_sink({'scope': kind + '-visible-original-colour-alpha-weighted',
                              'identity': identity, 'mask': mask_path, 'failures': failures,
                              'redTeamTint': row['maskVisibleWeighted']['redTeamTint'],
                              'greenChop': row['maskVisibleWeighted']['greenChop']})
            count += 1
    missing = sum(len(v) for v in expected.values()) if kind == 'frame' else len(expected)
    if missing:
        raise ValueError('Missing ' + str(missing) + ' expected ' + kind + ' report identities')
    return count


def run(args):
    source, candidate = Path(args.source).resolve(), Path(args.candidate).resolve()
    output = Path(args.out).resolve()
    if any(output.is_relative_to(root) or root.is_relative_to(output) for root in (source, candidate)):
        raise ValueError('Supplemental output must be isolated from original/candidate art')
    output.mkdir(parents=True, exist_ok=False)
    map_path, index_path, quality_path = (Path(v).resolve() for v in (args.mapping, args.index, args.quality_source))
    frame_path, standing_path = Path(args.frames).resolve(), Path(args.standing).resolve()
    bindings = {'map': bound(map_path, args.map_sha), 'rawFrames': bound(frame_path, args.frames_sha),
                'rawStanding': bound(standing_path, args.standing_sha),
                'baselineIndex': bound(index_path, BASELINE_SHA), 'frozenQualitySource': bound(quality_path, QUALITY_SHA),
                'supplementalSource': {'sha256': sha(Path(__file__))}}
    original_limits, limits = thresholds(quality_path)
    mapping = read_json(map_path)
    policy = shader_policy(args.mask_shader_proof)
    if mapping.get('maskPolicy') != MASK_POLICY or mapping.get('maskShaderProof') != policy['shaderProof']:
        raise ValueError('Map is not bound to the reviewed canonical shader-R/G route')
    bindings['shaderProof'] = policy['shaderProof']
    bindings['maskPolicySource'] = policy['policySource']
    if mapping.get('gateSettings', {}).get('limits') != original_limits:
        raise ValueError('Map original gate settings differ from the exact frozen quality source')
    census_path = Path(__file__).resolve().parent.parent / 'design/ASSET_CENSUS.json'
    census = read_json(census_path)
    bindings['committedCensus'] = {'sha256': sha(census_path)}
    records, by_path = captured_inputs(source, index_path, mapping, census)
    frames, frame_tables, expected_count = expected_frames(source, records, by_path)
    standing, standing_tables = expected_standing(source, records, by_path)
    if expected_count != 296442 or len(standing) != 888:
        raise ValueError('Captured corpus count differs from the reviewed original scope')
    identity_sha = identity_digest(frames, standing)
    failures, failure_types, first_failures = 0, Counter(), []
    failure_path = output / 'failures.jsonl'
    with failure_path.open('w', encoding='utf-8') as log:
        def failed(row):
            nonlocal failures
            failures += 1
            failure_types.update(row['failures'])
            log.write(json.dumps(row, allow_nan=False, separators=(',', ':')) + '\n')
            if len(first_failures) < 30:
                first_failures.append(row)
        frame_count = consume_report(frame_path, frames, limits, 'frame', failed)
        standing_count = consume_report(standing_path, standing, limits, 'standing', failed)
        masks = [row for row in mapping['files'] if row['role'] == 'mask']
        if len(masks) != 436:
            raise ValueError('Mask page count differs from the reviewed original scope')
        mask_bindings = {}
        for row in masks:
            require_encoding(row, policy)
            old = bound(within(source, row['source']), row['oldSHA256'])
            new = bound(within(candidate, row['target']), row['newSHA256'])
            mask_bindings[row['source']] = {'original': old, 'candidate': new}
            for failure in page_alpha_failures(row, limits):
                failed(failure)
    # Rebind raw inputs after streaming, before creating a promotion receipt.
    for path, fingerprint in ((map_path, args.map_sha), (frame_path, args.frames_sha), (standing_path, args.standing_sha),
                              (index_path, BASELINE_SHA), (quality_path, QUALITY_SHA)):
        bound(path, fingerprint)
    for relative, fingerprint in {**frame_tables, **standing_tables}.items():
        bound(within(source, relative), fingerprint)
    bound(census_path, bindings['committedCensus']['sha256'])
    bound(Path(__file__), bindings['supplementalSource']['sha256'])
    if shader_policy(args.mask_shader_proof) != policy:
        raise ValueError('Shader proof changed during complete mask comparison')
    result = {'schema': 'troop_dds_mask_channels/2', 'passed': failures == 0,
              'policy': MASK_POLICY, 'unreadChannelsDiagnosticOnly': ['blue', 'alpha'],
              'failedCount': failures, 'failureTypes': dict(failure_types), 'firstFailures': first_failures,
              'bindings': bindings, 'thresholds': limits,
              'coverage': {'frames': frame_count, 'standingFacings': standing_count, 'maskPages': len(masks),
                           'expectedIdentitySHA256': identity_sha, 'allExpectedIdentitiesConsumedExactlyOnce': True,
                           'frameTables': frame_tables, 'standingTables': standing_tables},
              'maskBindings': mask_bindings,
              'failureEvidence': {'source': failure_path.name, 'sha256': sha(failure_path)},
              'metricsScope': 'Original-colour-alpha-weighted R/G acceptance; B/A/raw mask-alpha diagnostics only. Colour alpha/matte gates and all frame/page identities remain required.',
              'rawReportsRecomputed': False, 'imagesChanged': False, 'actualShaderExecuted': False,
              'nativeGameExecuted': False, 'physicalMemoryOrDiskIOMeasured': False}
    write_json(output / 'receipt.json', result)
    print(('PASS' if result['passed'] else 'FAIL') + ': mask channels ' + str(frame_count) + ' frames, '
          + str(standing_count) + ' standing facings, ' + str(len(masks)) + ' mask pages; failures=' + str(failures))
    return result['passed']


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'candidate', 'mapping', 'map-sha', 'index', 'quality-source',
                 'frames', 'frames-sha', 'standing', 'standing-sha', 'mask-shader-proof', 'out'):
        parser.add_argument('--' + name, required=True)
    args = parser.parse_args()
    try:
        passed = run(args)
    except (ValueError, KeyError, OSError, TypeError) as error:
        print('REFUSED: ' + str(error))
        raise SystemExit(1)
    raise SystemExit(0 if passed else 1)
