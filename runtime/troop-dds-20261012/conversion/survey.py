"""Read-only failure survey using the exact frozen production fidelity checks.

No encoding, repair, gate changes, live installation or image dumps. All writes
are confined to a fresh output directory, including regenerated metadata.
"""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import stat
import sys
import time
import traceback

BASELINE_SHA = '43343f686598ff6fa44f3c2792f3aeeabfcef693c870054467255f0d95a43064'
PINS = {
    'conversion/pipeline.py': 'c1b223ba1a96ef3e7250795987875200d0dc26fc34a85507718e7d18ff89cb71',
    'conversion/quality.py': '325b16559ba9a57d33f0f078b1391afbe42e03c28a5742ee888d3def029fa492',
    'design/ASSET_CENSUS.json': 'ee9f1cc707c12f55c08db7394b7ddf4e6e72273c28990b6e50f5e966e8a27197',
    'design/MANIFEST_REGISTRY_AUDIT.json': 'a7501cf3ed866d7fcd497a431fb8dd7ccae84727579a5e68a61e478caccb45a9',
}
COUNTS = {'files': 983, 'metadata': 168, 'frames': 296442, 'pairs': 111, 'standingFacings': 888}


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def utc():
    return datetime.now(timezone.utc).isoformat()


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def write_json(path, data):
    Path(path).write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')


def safe_path(root, relative):
    text = str(relative)
    pure = PurePosixPath(text)
    if not text or '\\' in text or ':' in text or pure.is_absolute() or '..' in pure.parts:
        raise ValueError('Unsafe relative input path: ' + text)
    path = root / text
    no_reparse(path)
    resolved = path.resolve()
    if not resolved.is_relative_to(root.resolve()):
        raise ValueError('Input escapes declared root: ' + text)
    return resolved


def no_reparse(path):
    for part in (Path(path), *Path(path).parents):
        try:
            info = part.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
            raise ValueError('Reparse or symlink input/output is forbidden: ' + str(part))


def snapshot(root):
    records = []
    for path in sorted(root.rglob('*')):
        no_reparse(path)
        if not path.is_file():
            continue
        before = path.stat()
        fingerprint = sha(path)
        after = path.stat()
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise ValueError('Input changed while hashing: ' + str(path))
        records.append({'path': path.relative_to(root).as_posix(), 'sha256': fingerprint,
                        'bytes': after.st_size, 'mtimeNs': after.st_mtime_ns})
    return records


def fingerprint(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def write_guard(out):
    """Refuse any mutation outside this fresh survey; refuse encoder processes."""
    flags = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND
    def permitted(path):
        if not isinstance(path, (str, bytes, os.PathLike)):
            raise RuntimeError('Survey mutation has an undeclared file descriptor')
        target = Path(os.fsdecode(path)).absolute()
        no_reparse(target)
        if not target.resolve().is_relative_to(out):
            raise RuntimeError('Read-only survey blocked mutation: ' + str(target))
    def audit(event, args):
        if event == 'open':
            mode, options = args[1], args[2]
            if (isinstance(mode, str) and any(c in mode for c in 'wax+')) or options & flags:
                permitted(args[0])
        elif event in ('os.remove', 'os.rmdir', 'os.mkdir', 'os.chmod', 'os.utime', 'os.truncate'):
            permitted(args[0])
        elif event in ('os.rename', 'os.link', 'os.symlink'):
            permitted(args[0])
            permitted(args[1])
        elif event in ('subprocess.Popen', 'os.system', 'os.posix_spawn', 'os.spawn', 'ctypes.dlopen'):
            raise RuntimeError('Read-only survey blocked native/process action: ' + event)
    sys.addaudithook(audit)


def load_frozen(root, deps):
    tool = root / 'runtime/troop-dds-20261012'
    for relative, expected in PINS.items():
        path = safe_path(tool, relative)
        if sha(path) != expected:
            raise ValueError('Frozen production source changed: ' + relative)
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(deps))
    sys.path.insert(0, str(tool / 'conversion'))
    if 'quality' in sys.modules:
        raise ValueError('Quality module was loaded before the frozen module')
    path = tool / 'conversion/pipeline.py'
    spec = importlib.util.spec_from_file_location('_troop_dds_frozen_survey_pipeline', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    quality = sys.modules['quality']
    if Path(quality.__file__).resolve() != (tool / 'conversion/quality.py').resolve():
        raise ValueError('Frozen quality import resolved to another file')
    return module


def validate_inputs(pipeline, source, baseline, candidate, plan, before):
    if plan.get('schema') != 'troop_dds_conversion/1' or plan.get('complete') is not False:
        raise ValueError('Survey requires the preserved incomplete production mapping')
    index = read_json(baseline / 'index.json')
    if index.get('schema') != 'troop_dds_baseline/1' or index.get('complete') is not True:
        raise ValueError('Incomplete immutable baseline')
    expected = {}
    for row in index['records']:
        if not row['copy'].startswith('art/'):
            continue
        relative = row['copy'][4:]
        if (relative != row['source'] or relative in expected or row['stableDuringCopy'] is not True
                or row['copyMatchesSource'] is not True or row['sourceSha256Before'] != row['sha256']
                or row['sourceSha256After'] != row['sha256']):
            raise ValueError('Ambiguous or unstable baseline record')
        expected[relative] = row['sha256']
    if {r['path']: r['sha256'] for r in before['source']} != expected:
        raise ValueError('Full source tree differs from the immutable capture')
    files = plan['files']
    if len(files) != COUNTS['files'] or len({r['source'] for r in files}) != len(files):
        raise ValueError('Incomplete or ambiguous 983-file conversion mapping')
    # design_scope expects unpadded source dimensions, rather than DDS dimensions.
    original_rows = [dict(r, width=r['logicalWidth'], height=r['logicalHeight']) for r in files]
    scope = pipeline.design_scope(source, original_rows, expected)
    if scope != plan.get('designScope'):
        raise ValueError('Partial mapping does not bind the frozen design scope')
    current = {r['path']: r for r in before['candidate']}
    targets = set()
    for row in files:
        source_path, target = safe_path(source, row['source']), safe_path(candidate, row['target'])
        if row['target'] != PurePosixPath(row['source']).with_suffix('.dds').as_posix():
            raise ValueError('DDS target is not the exact source page replacement')
        if row['target'] in targets or current.get(row['target'], {}).get('sha256') != row['newSHA256']:
            raise ValueError('DDS target identity differs or is duplicated: ' + row['target'])
        targets.add(row['target'])
        if pipeline.png_size(source_path) != (row['logicalWidth'], row['logicalHeight']):
            raise ValueError('Original PNG logical dimensions changed')
        info = pipeline.dds_info(target)
        if (info != row['dds'] or (info['width'], info['height'], info['format']) !=
                (row['width'], row['height'], row['format']) or info['payloadBytes'] != row['payloadBytes']
                or (row['width'], row['height']) != ((row['logicalWidth'] + 3) // 4 * 4,
                                                   (row['logicalHeight'] + 3) // 4 * 4)):
            raise ValueError('DDS metadata differs from the current mapping')
        if row['role'] != 'mask' and row['format'] != 'BC7_UNORM':
            raise ValueError('Colour/white page is not BC7')
    if set(current) != (set(expected) - {r['source'] for r in files}) | targets:
        raise ValueError('Candidate art tree contains missing or foreign files')
    return files, scope


def completed_gate(call, summary_path, expected_message, counts):
    started = time.perf_counter()
    error = None
    try:
        result = call()
    except ValueError as caught:
        error = str(caught)
        if not error.startswith(expected_message) or not summary_path.is_file():
            raise
        result = read_json(summary_path)
        if result.get('passed') is not False:
            raise
    for key, expected in counts.items():
        if result.get(key) != expected:
            raise ValueError('Production survey coverage differs: ' + key)
    return {'result': result, 'expectedCompletedFailure': error,
            'elapsedSeconds': time.perf_counter() - started}


def group_failures(source, files, out, pipeline):
    by_path = {row['source']: row for row in files}
    groups = {}
    samples = Counter()
    def add(kind, paths, failures, identity):
        paths = tuple(paths)
        key = (kind, paths)
        if key not in groups:
            groups[key] = {'kind': kind, 'pages': [{k: by_path[p][k] for k in
                ('source', 'target', 'oldSHA256', 'newSHA256', 'role', 'format')} for p in paths],
                'failedSamples': 0, 'failureTypes': Counter(), 'sampleIdentities': []}
        group = groups[key]
        group['failedSamples'] += 1
        group['failureTypes'].update(failures)
        if len(group['sampleIdentities']) < 32:
            group['sampleIdentities'].append(identity)
    def rows(name):
        with (out / name).open(encoding='utf-8') as stream:
            for line in stream:
                yield json.loads(line)
    def frame(kind, row, colour, mask, identity):
        if row['passed']:
            return
        mask_failures = [f for f in row['failures'] if f.startswith('mask:')]
        colour_failures = [f for f in row['failures'] if not f.startswith('mask:')]
        if mask_failures:
            add(kind + ':mask', [mask], mask_failures, identity)
        if colour_failures:
            add(kind + ':colour', [colour], colour_failures, identity)
    for row in rows('frame-quality.jsonl'):
        samples['frames'] += 1
        bank = row['bank'] + '/page' + str(row['page'])
        frame('frame', row, bank + '.png', bank + '_m.png',
              {k: row[k] for k in ('bank', 'page', 'slot', 'alternate')})
    for row in rows('paired-alpha-quality.jsonl'):
        samples['pairs'] += 1
        delta = row['additionalPairDifference']
        failed = [bound for metric, bound in (('max', 'pairAlphaMax'), ('mae', 'pairAlphaMae'))
                  if delta[metric] > pipeline.LIMITS[bound]]
        if failed:
            add('paired-alpha', [row['normal'], row['white']], failed,
                {'normal': row['normal'], 'white': row['white']})
        for entry in row['whiteFrames']:
            if not entry['passed']:
                add('white-frame:colour', [row['white']], entry['failures'],
                    {'white': row['white'], 'facing': entry['facing']})
    root = 'BepInEx/plugins/ByzantineTeamHeraldry/'
    standing = {}
    for line in (source / root / 'standing-pages.tsv').read_text(encoding='utf-8').splitlines():
        if line and not line.startswith('#'):
            parts = line.split('\t')
            standing[parts[0]] = (root + parts[1], root + parts[3])
    for row in rows('standing-frame-quality.jsonl'):
        samples['standingFacings'] += 1
        colour, mask = standing[row['bank']]
        frame('standing-frame', row, colour, mask,
              {k: row[k] for k in ('bank', 'facing')})
    if dict(samples) != {k: COUNTS[k] for k in ('frames', 'pairs', 'standingFacings')}:
        raise ValueError('Raw report coverage does not match production summaries')
    result = []
    for key in sorted(groups):
        group = groups[key]
        group['failureTypes'] = dict(sorted(group['failureTypes'].items()))
        group['sampleIdentitiesTruncated'] = group['failedSamples'] > len(group['sampleIdentities'])
        result.append(group)
    write_json(out / 'failures-by-page.json', {'schema': 'troop_dds_failure_pages/1',
               'rawCoverage': dict(samples), 'groupCount': len(result), 'groups': result,
               'completeIdentitiesRetainedInRawReports': True})
    return {'rawCoverage': dict(samples), 'groupCount': len(result),
            'groupKinds': dict(Counter(r['kind'] for r in result))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--frozen-root', type=Path, required=True)
    parser.add_argument('--deps', type=Path, required=True)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--mapping', type=Path, required=True)
    parser.add_argument('--mapping-sha256', required=True)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    # Inspect caller-supplied lexical paths before resolve can hide a junction.
    raw_paths = (args.frozen_root, args.baseline, args.candidate, args.out,
                 args.mapping, args.deps, Path(__file__))
    for path in raw_paths:
        no_reparse(path.absolute())
    frozen, baseline, candidate, out = (p.resolve() for p in
        (args.frozen_root, args.baseline, args.candidate, args.out))
    source, mapping = baseline / 'art', args.mapping.resolve()
    deps, wrapper_dir = args.deps.resolve(), Path(__file__).resolve().parent
    for path in (frozen, baseline, candidate, mapping, out, deps, wrapper_dir):
        no_reparse(path)
    if out.exists() or any(out.is_relative_to(p) or p.is_relative_to(out)
                            for p in (frozen, baseline, candidate, mapping.parent, deps, wrapper_dir)):
        raise ValueError('Output must be fresh and separate from all frozen inputs')
    if sha(baseline / 'index.json') != BASELINE_SHA or sha(mapping) != args.mapping_sha256.lower():
        raise ValueError('Explicit baseline/mapping identity pin failed')
    pipeline = load_frozen(frozen, deps)
    out.mkdir(parents=True, exist_ok=False)
    write_guard(out)
    started = time.perf_counter()
    report = {'schema': 'troop_dds_readonly_failure_survey/1', 'beganUTC': utc(),
              'toolSHA256': sha(__file__), 'frozenProductionSHA256': PINS,
              'baselineIndexSHA256': BASELINE_SHA, 'mappingSHA256': sha(mapping),
              'expectedCoverage': COUNTS, 'complete': False, 'qualityPassed': False,
              'actualShaderExecuted': False, 'gameExecuted': False, 'encoderExecuted': False,
              'inputWritesAuthorized': False, 'gateSettingsSHA256': pipeline.GATE_SHA,
              'gateSettings': pipeline.GATE_SETTINGS, 'pythonVersion': sys.version,
              'pageAllocationBoundary': 'Frozen production checks process one colour/mask page pair or one normal/white page pair at a time; no full-page dumps'}
    before = None
    exit_code = 2
    try:
        print('SURVEY binding every source and candidate file before validation', flush=True)
        before = {'source': snapshot(source), 'candidate': snapshot(candidate)}
        write_json(out / 'inputs-before.json', before)
        plan = read_json(mapping)
        files, scope = validate_inputs(pipeline, source, baseline, candidate, plan, before)
        metadata_out = out / 'regenerated-metadata'
        metadata_out.mkdir()
        metadata, frames = pipeline.regenerate_metadata(source, metadata_out, files, scope)
        if len(metadata) != COUNTS['metadata'] or sum(map(len, frames.values())) != COUNTS['frames']:
            raise ValueError('Metadata/frame census differs from the full frozen scope')
        write_json(out / 'metadata-survey.json', {'metadata': metadata,
                   'bankFrameCounts': {bank: len(entries) for bank, entries in frames.items()}})
        print('SURVEY full frame fidelity with encoder=None', flush=True)
        report['frames'] = completed_gate(lambda: pipeline.validate_frame_fidelity(
            source, candidate, files, frames, out, encoder=None),
            out / 'frame-quality-summary.json', 'Frame-local fidelity gate failed for ',
            {'frameCount': COUNTS['frames']})
        print('SURVEY paired and standing fidelity with encoder=None', flush=True)
        report['companions'] = completed_gate(lambda: pipeline.validate_pairs_and_standing(
            source, candidate, files, out, encoder=None),
            out / 'companion-quality-summary.json', 'Paired or standing frame fidelity gate failed;',
            {'pairCount': COUNTS['pairs'], 'standingFacingCount': COUNTS['standingFacings']})
        report['failureGrouping'] = group_failures(source, files, out, pipeline)
        report['qualityPassed'] = report['frames']['result']['passed'] and report['companions']['result']['passed']
        report['complete'] = True
        exit_code = 0 if report['qualityPassed'] else 1
    except Exception as error:
        report['unexpectedError'] = {'type': type(error).__name__, 'message': str(error)}
        (out / 'unexpected-error.txt').write_text(traceback.format_exc(), encoding='utf-8')
    finally:
        print('SURVEY binding every source and candidate file after validation', flush=True)
        try:
            after = {'source': snapshot(source), 'candidate': snapshot(candidate)}
            write_json(out / 'inputs-after.json', after)
            report['inputBindingsUnchanged'] = before is not None and before == after
            report['inputsBeforeSHA256'] = fingerprint(before)
            report['inputsAfterSHA256'] = fingerprint(after)
            report['mappingUnchanged'] = sha(mapping) == report['mappingSHA256']
            report['baselineIndexUnchanged'] = sha(baseline / 'index.json') == BASELINE_SHA
            report['toolUnchanged'] = sha(__file__) == report['toolSHA256']
            tool = frozen / 'runtime/troop-dds-20261012'
            report['frozenProductionUnchanged'] = all(sha(tool / key) == value for key, value in PINS.items())
            if not all(report[k] for k in ('inputBindingsUnchanged', 'mappingUnchanged',
                                           'baselineIndexUnchanged', 'frozenProductionUnchanged', 'toolUnchanged')):
                report['complete'] = False
                exit_code = 2
        except Exception as error:
            report['postBindingError'] = {'type': type(error).__name__, 'message': str(error)}
            report['complete'] = False
            exit_code = 2
        report['completedUTC'] = utc()
        report['elapsedSeconds'] = time.perf_counter() - started
        report['rawReports'] = [{'path': p.relative_to(out).as_posix(), 'sha256': sha(p), 'bytes': p.stat().st_size}
            for name in ('frame-quality.jsonl', 'frame-quality-summary.json', 'paired-alpha-quality.jsonl',
                         'standing-frame-quality.jsonl', 'companion-quality-summary.json', 'failures-by-page.json')
            if (p := out / name).is_file()]
        write_json(out / 'report.json', report)
    print('SURVEY complete=' + str(report['complete']) + ' qualityPassed=' + str(report['qualityPassed'])
          + ' elapsedSeconds=' + str(round(report['elapsedSeconds'], 3)), flush=True)
    return exit_code


if __name__ == '__main__':
    sys.exit(main())
