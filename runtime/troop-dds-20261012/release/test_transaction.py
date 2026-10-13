"""Actual DDS transaction file primitives in retained disposable fixtures.

Game/process callbacks are explicit stubs. No real lock/currency/native ABI,
renderer, compression quality or live installation is claimed by these tests.
"""
import argparse
import copy
import datetime
import importlib.util
import json
from pathlib import Path
import struct
import subprocess
import sys
import types
import stat
from unittest.mock import patch
import zlib

spec = importlib.util.spec_from_file_location('transaction', Path(__file__).with_name('transaction.py'))
t = importlib.util.module_from_spec(spec)
spec.loader.exec_module(t)


class Guard:
    running = False
    other = False

    def game_closed(self):
        if self.running:
            raise RuntimeError('Fixture running game')

    def no_other_installer(self):
        if self.other:
            raise RuntimeError('Fixture other installer')


def refused(action, marker):
    try:
        action()
    except RuntimeError as error:
        assert marker in str(error), (marker, str(error))
        return
    raise AssertionError('Expected refusal: ' + marker)


def put(root, relative, data):
    p = root / relative
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    return p


def png():
    def chunk(tag, body):
        return struct.pack('>I', len(body)) + tag + body + struct.pack('>I', zlib.crc32(tag + body))
    pixels = b''.join(b'\0' + bytes((100, 180, 220, 128)) * 4 for _ in range(4))
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 4, 4, 8, 6, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(pixels)) + chunk(b'IEND', b'')


def dds():
    header = bytearray(148)
    header[:4] = b'DDS '
    for offset, value in ((4, 124), (8, 0x81007), (12, 4), (16, 4), (20, 16),
                          (28, 1), (76, 32), (80, 4), (108, 4096),
                          (128, 98), (132, 3), (140, 1)):
        struct.pack_into('<I', header, offset, value)
    header[84:88] = b'DX10'
    # This is a header/payload fixture, not a valid BC7 quality reference.
    return bytes(header) + bytes(16)


def fixture(root, number):
    r = root / ('case-' + str(number).zfill(3))
    r.mkdir()
    game, stage, base = r / 'game', r / 'stage', r / 'baseline'
    prefix = 'BepInEx/plugins/ByzantinePreview/'
    p = prefix + 'units/Hoplite/body_pikeman/page0.png'
    d = p[:-4] + '.dds'
    meta = prefix + 'units/Hoplite/body_pikeman/manifest.json'
    dll = prefix + 'ByzantinePreview.dll'
    units_dll = 'BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll'
    dlls = [dll, units_dll] + ['BepInEx/plugins/' + name + '/' + name + '.dll' for name in
            ('ByzantineBorderRiderActions', 'ByzantineIconBearerController', 'ByzantineTeamHeraldry')]
    se = 'BepInEx/plugins/000shcdese/SHCDESE.dll'
    frames = prefix + 'units/Hoplite/body_pikeman/frames.tsv'
    old = {p: png(), meta: b'{"page":"page0.png"}', dll: b'Actual file primitive baseline DLL fixture',
           frames: b'slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu\n0\t0\t0\t0\t0\t4\t4\t0\t0\t1\n',
           units_dll: b'Other provider baseline DLL fixture', se: b'SE reference fixture',
           'BepInEx/config/foreign.cfg': b'Protected user config'}
    new = {d: dds(), meta: b'{"page":"page0.dds"}', dll: b'Actual file primitive candidate DLL fixture',
           units_dll: b'Other provider candidate DLL fixture'}
    for path in dlls[2:]:
        old[path] = ('Captured ' + path).encode()
        new[path] = ('Candidate ' + path).encode()
    for path, data in old.items():
        put(game, path, data)
        put(base / ('stack' if path.endswith('.dll') else 'art'), path, data)
    for path, data in new.items():
        put(stage / 'bundle', path, data)
    protected = t.inventory(game)
    art = {path: {'sha256': t.sha(game / path), 'bytes': len(data),
                 **({'width': 4, 'height': 4} if path.endswith('.png') else {})}
           for path, data in old.items() if path.startswith(prefix) and not path.endswith('.dll')}
    stack = {path: protected[path] for path in old if path.endswith('.dll')}
    t.write(base / 'protected-inventory.json', protected)
    t.write(base / 'art-inventory.json', art)
    t.write(base / 'executable-stack.json', stack)
    index = {'schema': 'troop_dds_baseline/1', 'complete': True, 'game': str(game),
             'protectedInventorySHA256': t.sha(base / 'protected-inventory.json'),
             'artInventorySHA256': t.sha(base / 'art-inventory.json'),
             'executableStackSHA256': t.sha(base / 'executable-stack.json')}
    t.write(base / 'index.json', index)
    gates = {'limits': {'fixtureOnly': 1, 'weightedMaskMae': 3.0, 'weightedMaskP99': 24,
                         'alphaMax': 64, 'alphaMae': 2.0, 'alphaP99': 24}, 'coverageAlpha': 128}
    encoder = {'schema': 'troop_dds_encoder_pin/1', 'sha256': 'f' * 64, 'fixtureOnly': True}
    mapping = {'schema': 'troop_dds_conversion/1', 'complete': True,
        'gateSettings': gates, 'gateSettingsSHA256': t.digest(gates), 'encoder': encoder,
        'quality': {'passed': True, 'failedFrameCount': 0, 'failures': [], 'limits': gates['limits'], 'frameCount': 1},
        'companionQuality': {'passed': True, 'failedCount': 0, 'failures': [], 'pairCount': 0, 'standingFacingCount': 0}, 'files': [
        {'source': p, 'target': d, 'oldSHA256': protected[p], 'newSHA256': t.sha(stage / 'bundle' / d),
         'logicalWidth': 4, 'logicalHeight': 4, 'width': 4, 'height': 4,
         'format': 'BC7_UNORM', 'role': 'color', 'payloadBytes': 16}],
        'metadata': [{'source': meta, 'target': meta, 'oldSHA256': protected[meta],
                      'newSHA256': t.sha(stage / 'bundle' / meta)}]}
    t.write(stage / 'mapping.json', mapping)
    t.write(stage / 'src' / t.REL / 'design/ASSET_CENSUS.json', {
        'baselineIndexSha256': t.sha(base / 'index.json'), 'allAssetsMatchCapturedBaseline': True,
        'assets': [{'path': p, 'role': 'color', 'sha256': protected[p], 'fractionalAlphaPixels': 1}]})
    t.write(stage / 'src' / t.REL / 'design/MANIFEST_REGISTRY_AUDIT.json', {
        'baselineIndexSha256': t.sha(base / 'index.json'), 'failures': [],
        'manifests': [{'path': meta, 'declaredCounts': {'frames': 1}}], 'hashInventories': [], 'heraldryRegistries': []})
    operations = sorted([
        {'kind': 'archive', 'target': p, 'before': protected[p], 'after': None, 'source': None},
        {'kind': 'add', 'target': d, 'before': None, 'after': t.sha(stage / 'bundle' / d), 'source': d},
        {'kind': 'replace', 'target': meta, 'before': protected[meta], 'after': t.sha(stage / 'bundle' / meta), 'source': meta}
    ] + [{'kind': 'replace', 'target': path, 'before': protected[path], 'after': t.sha(stage / 'bundle' / path),
          'source': path, 'version': 'fixture-new'} for path in dlls], key=lambda row: row['target'])
    bindings = {}
    for path in (t.REL + '/transform/Fixture.cs', t.REL + '/loader/Fixture.cs', t.REL + '/loader/README.md',
                 t.REL + '/fixtures/Fixture.cs', 'runtime/startup-hash-20261012/FastHash.cs', 'runtime/startup-art-20261012/DeferredArt.cs',
                 *(t.REL + '/measurement/' + n for n in ('measure.py', 'Program.cs', 'ParserBench.csproj'))):
        put(stage / 'src', path, b'Nondeployable source binding fixture')
        bindings[path] = {'blobSHA256': t.sha(stage / 'src' / path), 'exportSHA256': t.sha(stage / 'src' / path)}
    for path, data in ((t.REL + '/conversion/quality.py', ('LIMITS = ' + repr(gates['limits'])).encode()),
                       (t.REL + '/conversion/pipeline.py', b'GATE_SETTINGS = {"limits": LIMITS, "coverageAlpha": 128}'),
                       (t.REL + '/conversion/encoder-pin.json', json.dumps(encoder).encode()),
                       (t.REL + '/conversion/mask_channels.py', b'Nondeployable supplemental source binding fixture')):
        put(stage / 'src', path, data)
        bindings[path] = {'blobSHA256': t.sha(stage / 'src' / path), 'exportSHA256': t.sha(stage / 'src' / path)}
    def evidence_file(path, value):
        t.write(stage / path, value)
        return {'source': path, 'sha256': t.sha(stage / path)}
    scopes, providers, entries = [], [], []
    for path in dlls:
        name = Path(path).stem
        scope = evidence_file('evidence/' + name + '-scope.json', {
            'schema': 'troop_dds_transform_scope/1', 'result': 'PASS',
            'beforeSHA256': protected[path], 'afterSHA256': t.sha(stage / 'bundle' / path),
            'helperSHA256': 'd' * 64, 'recipeSHA256': 'e' * 64,
            'AssetContractSHA256': t.sha(stage / 'mapping.json'), 'AfterVersion': 'fixture-new',
            'originalTokensLayoutsApiMetadataResourcesReferencesPreserved': True,
            'originalStaticInitializersAndNativeHooksPreserved': True, 'exactInjectedAndReusedSourceVerified': True})
        scopes.append(dict(scope, target=path))
        providers.append({'target': path, 'beforeSHA256': protected[path], 'afterSHA256': t.sha(stage / 'bundle' / path),
                          'scopeSHA256': scope['sha256'], 'helperSHA256': 'd' * 64, 'recipeSHA256': 'e' * 64})
        for outcome, green in (('original-red', False), ('candidate-green', True)):
            fingerprint = t.sha(stage / 'bundle' / path) if green else protected[path]
            relative = name + '/' + outcome + '/report.json'
            entry = evidence_file('evidence/entrypoints/' + relative, {
                'schema': 'troop_dds_actual_entrypoint_clr_fixture/1', 'provider': name,
                'passed': True, 'candidate': green, 'expectedRed': not green,
                'demandLoaded': green, 'behaviorPassed': green, 'inputSha256': fingerprint,
                'fixtureHostPlatform': {'CapturedPlatformAssembliesLoaded': False}, 'finalBoundarySnapshot': {'Live': 0},
                'checks': [{'passed': True}] if green else [],
                'loaderBodyReplacedByFixture': False, 'parserBodyReplacedByFixture': False,
                'getterBodyReplacedByFixture': False, 'previewReleaseBodyReplacedByFixture': False})
            entries.append({'provider': name, 'target': path, 'passed': True, 'expected_red': not green,
                            'outcome': outcome, 'input_sha256': fingerprint, 'checks': 1 if green else 0,
                            'report': relative, 'report_sha256': entry['sha256'], 'final_live_owned_stub_resources': 0,
                            'duplicate_destroy_requests': 0})
        if name == 'ByzantineBorderRiderActions':
            relative = name + '/material-order-original-red/report.json'
            entry = evidence_file('evidence/entrypoints/' + relative, {
                'schema': 'troop_dds_actual_entrypoint_clr_fixture/1', 'provider': name,
                'passed': True, 'candidate': False, 'expectedRed': True, 'materialGapRed': True,
                'inputSha256': protected[path], 'fixtureHostPlatform': {'CapturedPlatformAssembliesLoaded': False},
                'finalBoundarySnapshot': {'Live': 1}, 'checks': [],
                'loaderBodyReplacedByFixture': False, 'parserBodyReplacedByFixture': False,
                'getterBodyReplacedByFixture': False, 'previewReleaseBodyReplacedByFixture': False})
            entries.append({'provider': name, 'target': path, 'passed': True, 'expected_red': True,
                'outcome': 'material-order-original-red', 'input_sha256': protected[path], 'checks': 0,
                'report': relative, 'report_sha256': entry['sha256'], 'final_live_owned_stub_resources': 1,
                'duplicate_destroy_requests': 0})
    transform = evidence_file('evidence/transform.json', {
        'schema': 'troop_dds_transform_release/1', 'mode': 'build', 'deployable': True,
        'baselineIndexSHA256': t.sha(base / 'index.json'), 'assetContractSHA256': t.sha(stage / 'mapping.json'),
        'sourceHashes': {path: row['exportSHA256'] for path, row in bindings.items()
                         if path.endswith('/FastHash.cs') or (path.endswith('/Fixture.cs') and
                             any('/' + prefix + '/' in path for prefix in ('transform', 'loader')))}, 'providers': providers})
    adapter = evidence_file('evidence/adapter.json', {
        'schema': 'troop_dds_loader_checks/1', 'passed': True, 'actual_helper_source_compiled': True,
        'exact_se_reference_compile': True, 'source_adapter_fixture': True, 'installed_transform_coverage': False,
        'stack': {'se_sha256': protected[se]}, 'inputs': {'Fixture.cs': bindings[t.REL + '/loader/Fixture.cs']['exportSHA256'],
                                                      'README.md': bindings[t.REL + '/loader/README.md']['exportSHA256']},
        'deferred_art_source_sha256': bindings['runtime/startup-art-20261012/DeferredArt.cs']['exportSHA256'],
        'fast_hash_source_sha256': bindings['runtime/startup-hash-20261012/FastHash.cs']['exportSHA256']})
    entrypoints = evidence_file('evidence/entrypoints/receipt.json', {
        'schema': 'troop_dds_actual_entrypoint_checks/1', 'passed': True, 'runs': entries,
        'source_and_module_identities_stable': True,
        'source_inputs': {'Fixture.cs': bindings[t.REL + '/fixtures/Fixture.cs']['exportSHA256']}})
    corpus_runs = []
    for name, count in (('ByzantinePreview', 123), ('ByzantineUnits', 34)):
        target = 'BepInEx/plugins/' + name + '/' + name + '.dll'
        for outcome, candidate in (('original', False), ('candidate', True)):
            asset = d if candidate else p
            fingerprint = t.sha(stage / 'bundle' / target) if candidate else protected[target]
            asset_fingerprint = t.sha(stage / 'bundle' / d) if candidate else protected[p]
            size = len(new[d]) if candidate else len(old[p])
            visit = {'path': asset, 'entrypoint': 'Nondeployable corpus fixture boundary',
                     'file_opens': 1, 'read_calls': 1, 'returned_bytes': size, 'full_byte_array_reads': 1,
                     'hash_calls': 1, 'hashed_bytes': size, 'algorithms': ['ByzantineStartupHash.WindowsSha256'],
                     'digests': [asset_fingerprint.upper()]}
            totals = {k: visit[k] for k in ('file_opens', 'read_calls', 'returned_bytes', 'full_byte_array_reads', 'hash_calls', 'hashed_bytes')}
            totals.update(unique_paths=1, algorithms=visit['algorithms'])
            for sample in range(4):
                relative = 'sample-' + str(sample) + '/' + name + '/' + outcome + '/report.json'
                detail = evidence_file('evidence/corpus/' + relative, {
                    'schema': 'troop_dds_metadata_corpus_run/1', 'passed': True, 'provider': name,
                    'trace_observation_controls_passed': True,
                    'input_sha256': fingerprint, 'elapsed_us': 1, 'memory': {},
                    'coverage': [{'order': n, 'fixtureOnly': True} for n in range(count)],
                    'trace_totals': totals, 'file_hash_visits': [visit],
                    'host_platform': {'captured_platform_assemblies_loaded': False},
                    'native_boundary_snapshot': {k: 0 for k in ('Textures', 'Materials', 'Sprites', 'Decodes', 'Live')}})
                corpus_runs.append({'provider': name, 'outcome': outcome, 'sample': sample, 'passed': True,
                                    'target': target, 'input_sha256': fingerprint, 'report': relative,
                                    'report_sha256': detail['sha256'], 'elapsed_us': 1, 'memory': {},
                                    'cache_request': 'warm-requested' if sample else 'uncontrolled',
                                    'coverage_banks': count, 'trace_totals': totals})
    corpus = evidence_file('evidence/corpus/receipt.json', {
        'schema': 'troop_dds_metadata_corpus_checks/1', 'passed': True, 'runs': corpus_runs,
        'full_file_hash_length_and_independent_digest_checks_passed': True,
        'source_and_module_identities_stable': True,
        'baseline_index_sha256': t.sha(base / 'index.json'), 'mapping_sha256': t.sha(stage / 'mapping.json'),
        'source_inputs': {'Fixture.cs': bindings[t.REL + '/fixtures/Fixture.cs']['exportSHA256']},
        'asset_inputs': {'original': {p: {'sha256': protected[p], 'bytes': len(old[p])}},
                         'candidate': {d: {'sha256': t.sha(stage / 'bundle' / d), 'bytes': len(new[d])}}}})
    loader = evidence_file('evidence/loader.json', {
        'schema': 'troop_dds_loader_release_evidence/1', 'sourceCommit': 'a' * 40,
        'baselineIndexSHA256': t.sha(base / 'index.json'), 'conversionMappingSHA256': t.sha(stage / 'mapping.json'),
        'operationsSHA256': t.digest(operations), 'transform': transform, 'adapter': adapter,
        'scopes': scopes, 'entrypoints': entrypoints, 'corpus': corpus, 'nativeGameExecution': False, 'liveAcceptance': 'PENDING',
        'claims': {'exactTransformScopes': True, 'loaderAdapterChecks': True,
                   'productionFiveProviderEntryPoints': True, 'completeMetadataCorpus': True}})
    measurement = evidence_file('evidence/measurement.json', {
        'schema': 'troop_dds_offline_measurement/1', 'passed': True,
        'totals': {'baseline_index_sha256': t.sha(base / 'index.json'), 'mapping_sha256': t.sha(stage / 'mapping.json'),
                   'files': 1, 'source_png_disk_bytes': len(old[p]), 'candidate_dds_disk_bytes': len(new[d]),
                   'compressed_base_level_bytes_if_all_mapped_pages_loaded': 16},
        'inputs': {key: bindings[t.REL + '/measurement/' + name]['exportSHA256'] for key, name in
                   (('measurement_script_sha256', 'measure.py'), ('measurement_program_source_sha256', 'Program.cs'),
                    ('measurement_project_source_sha256', 'ParserBench.csproj'))},
        'game_started_or_controlled': False, 'live_acceptance': 'PENDING'})
    evidence = {'conversion': {'source': 'mapping.json', 'sha256': t.sha(stage / 'mapping.json')},
                'loader': loader, 'measurement': measurement}
    reports = {}
    frame_result = {'passed': True, 'bank': Path(frames).parent.as_posix(), 'page': 0, 'slot': 0, 'alternate': 0}
    for name, data in (('frame-quality.jsonl', (json.dumps(frame_result) + '\n').encode()), ('paired-alpha-quality.jsonl', b''),
                       ('standing-frame-quality.jsonl', b'')):
        path = 'evidence/conversion/' + name
        put(stage, path, data)
        reports[name] = {'source': path, 'sha256': t.sha(stage / path)}
    for name, value in (('frame-quality-summary.json', mapping['quality']), ('companion-quality-summary.json', mapping['companionQuality'])):
        reports[name] = evidence_file('evidence/conversion/' + name, value)
    mask_paths = {'map': stage / 'mapping.json', 'rawFrames': stage / reports['frame-quality.jsonl']['source'],
                  'rawStanding': stage / reports['standing-frame-quality.jsonl']['source'], 'baselineIndex': base / 'index.json',
                  'frozenQualitySource': stage / 'src' / t.REL / 'conversion/quality.py'}
    mask_bindings = {k: {'sha256': t.sha(path), 'bytes': path.stat().st_size} for k, path in mask_paths.items()}
    mask_bindings.update({k: {'sha256': t.sha(stage / 'src' / t.REL / path)} for k, path in
                         (('supplementalSource', 'conversion/mask_channels.py'), ('committedCensus', 'design/ASSET_CENSUS.json'))})
    failure_path = put(stage, 'evidence/mask-channels/failures.jsonl', b'')
    bank = Path(frames).parent.as_posix()
    identity = t.hashlib.sha256((json.dumps(['frame', bank, 0, 0, 0, 16, bank + '/page0_m.png'], separators=(',', ':')) + '\n').encode()).hexdigest()
    evidence['maskChannels'] = evidence_file('evidence/mask-channels/receipt.json', {
        'schema': 'troop_dds_mask_channels/1', 'passed': True, 'failedCount': 0, 'failureTypes': {}, 'firstFailures': [],
        'bindings': mask_bindings, 'thresholds': {'visibleWeightedBlueAlpha': {'mae': 3.0, 'p99': 24},
                                               'maskPageRawAlpha': {'max': 64, 'mae': 2.0, 'p99': 24}},
        'coverage': {'frames': 1, 'standingFacings': 0, 'maskPages': 0, 'expectedIdentitySHA256': identity,
                     'allExpectedIdentitiesConsumedExactlyOnce': True, 'frameTables': {frames: protected[frames]}, 'standingTables': {}},
        'maskBindings': {}, 'failureEvidence': {'source': 'failures.jsonl', 'sha256': t.sha(failure_path)},
        **{k: False for k in ('rawReportsRecomputed', 'imagesChanged', 'actualShaderExecuted', 'nativeGameExecuted', 'physicalMemoryOrDiskIOMeasured')}})
    plan = {'schema': 'troop_dds_install_plan/1', 'promotable': True, 'sourceCommit': 'a' * 40,
            'baselineIndexSHA256': t.sha(base / 'index.json'), 'operations': operations,
            'operationsSHA256': t.digest(operations), 'conversionMapping': {'source': 'mapping.json', 'sha256': t.sha(stage / 'mapping.json')},
            'evidence': evidence, 'sourceBindings': bindings, 'conversionReports': reports}
    return game, stage, base, operations, protected, plan, mapping


def canonical_header_census(args):
    """Actual old/corrected check_dds functions; only headers/stat are read."""
    required = ('original_reader', 'candidate_reader', 'mapping', 'art', 'map_sha')
    if any(not getattr(args, name) for name in required):
        raise RuntimeError('Canonical header census requires explicit readers/map/art/hash')
    original, candidate, mapping_path, art = map(t.canonical_absolute,
        (args.original_reader, args.candidate_reader, args.mapping, args.art))
    out = t.canonical_absolute(args.out)
    if out.exists() or any(out.is_relative_to(p) or p.is_relative_to(out) for p in (original, candidate, mapping_path, art)):
        raise RuntimeError('Fresh census output must be outside immutable reader/map/art inputs')
    sources = {str(p): t.sha(p) for p in (original, candidate, Path(__file__).resolve())}
    map_stat = mapping_path.stat()
    if t.sha(mapping_path) != args.map_sha:
        raise RuntimeError('Canonical partial map differs from exact census pin')
    mapping = t.read(mapping_path)
    rows = mapping['files']
    if len(rows) != 983 or len({r['target'].casefold() for r in rows}) != len(rows):
        raise RuntimeError('Canonical header corpus must contain exactly983 distinct mapped paths')
    def actual_reader(path, name):
        module = types.ModuleType(name)
        module.__file__ = str(path)
        # Compile actual frozen source without producing bytecode in that tree.
        exec(compile(path.read_bytes(), str(path), 'exec'), module.__dict__)
        return module
    old, new = actual_reader(original, 'original_dds_reader'), actual_reader(candidate, 'corrected_dds_reader')
    records, combinations = [], {}
    for row in rows:
        path = t.secure(art, row['target'])
        before = path.stat()
        with path.open('rb') as stream:
            header = stream.read(148)
        if len(header) != 148:
            raise RuntimeError('Truncated canonical header')
        error = None
        try:
            old.check_dds(path, row)
        except RuntimeError as failure:
            error = str(failure)
        if error != 'DDS compressed 2D flags/caps/reserved data invalid':
            raise RuntimeError('Original canonical depth rejection differs: ' + str(error))
        new.check_dds(path, row)
        depth = struct.unpack_from('<I', header, 24)[0]
        flags = struct.unpack_from('<I', header, 8)[0]
        dimension = struct.unpack_from('<I', header, 132)[0]
        array = struct.unpack_from('<I', header, 140)[0]
        caps2 = struct.unpack_from('<I', header, 112)[0]
        combo = str((row['format'], depth, hex(flags), dimension, array, caps2))
        combinations[combo] = combinations.get(combo, 0) + 1
        if depth != 1 or flags & 0x800000 or caps2 or dimension != 3 or array != 1:
            raise RuntimeError('Canonical unused2D depth/header contract differs')
        records.append({'target': row['target'], 'format': row['format'], 'bytes': before.st_size,
            'mtimeNs': before.st_mtime_ns, 'headerSHA256': t.hashlib.sha256(header).hexdigest(),
            'mappedPayloadFileSHA256NotRecomputed': row['newSHA256'], 'originalRED': error, 'correctedGREEN': True})
    for row in records:
        path = t.secure(art, row['target'])
        state = path.stat()
        with path.open('rb') as stream:
            header = stream.read(148)
        if ((state.st_size, state.st_mtime_ns) != (row['bytes'], row['mtimeNs'])
                or t.hashlib.sha256(header).hexdigest() != row['headerSHA256']):
            raise RuntimeError('Canonical header/file stat changed during census')
    final_stat = mapping_path.stat()
    if ((map_stat.st_size, map_stat.st_mtime_ns) != (final_stat.st_size, final_stat.st_mtime_ns)
            or t.sha(mapping_path) != args.map_sha or any(t.sha(Path(p)) != fingerprint for p, fingerprint in sources.items())):
        raise RuntimeError('Reader source or pinned canonical map changed during census')
    out.mkdir(parents=True, exist_ok=False)
    report = {'schema': 'troop_dds_canonical_header_census/1', 'result': 'PASS', 'headers': 983,
        'originalREDCount': 983, 'correctedGREENCount': 983, 'inputSources': sources,
        'mapSHA256Before': args.map_sha, 'mapSHA256After': t.sha(mapping_path),
        'mapAndFileStatStable': True, 'headerBytesBeforeAfterStable': True,
        'mappingComplete': mapping.get('complete'), 'combinations': combinations, 'records': records,
        'boundaries': ['Actual old and corrected release readers; no rewritten validator',
            'Only148-byte headers and file stats read; mapped full DDS payload SHA256 values are not independently recomputed',
            'No loader, Pfim, Unity, GPU, native ABI or game execution; no canonical artifact mutation'], 'realGameWrites': False}
    t.write(out / 'header-census.json', report)
    print('PASS:983 canonical headers originalRED/correctedGREEN; preserved no-volume guards; header/stat-only boundary')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--canonical-headers', action='store_true')
    for name in ('original-reader', 'candidate-reader', 'mapping', 'art', 'map-sha'):
        ap.add_argument('--' + name)
    a = ap.parse_args()
    if a.canonical_headers:
        canonical_header_census(a)
        return
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    test_source_inputs = {name: t.sha(Path(__file__).with_name(name)) for name in
              ('transaction.py', 'build_plan.py', 'test_transaction.py')}
    results = []
    number = 0

    def next_fixture():
        nonlocal number
        number += 1
        return fixture(out, number)

    for cut in (None, *range(1, 9)):
        game, stage, base, rows, original, plan, mapping = next_fixture()
        guard = Guard()
        backup = game / 'BepInEx/plugins_archive/fixture'
        t.check_assets(stage, plan, base)
        t.prepare_backup(game, backup, rows, guard)
        calls = []

        def boundary(row):
            calls.append(row['target'])
            if cut is not None and len(calls) == cut:
                raise RuntimeError('Fixture interrupted after atomic operation')

        if cut is None:
            t.install_files(game, stage, backup, rows, guard, boundary)
            t.check_owned(game, rows, after=True)
        else:
            refused(lambda: t.install_files(game, stage, backup, rows, guard, boundary), 'Fixture interrupted')
        t.restore_files(game, backup, rows, guard)
        assert t.inventory(game) == original
    results.append('complete install/rollback and interruption after each of eight operations: PASS')

    game, stage, base, rows, original, plan, mapping = next_fixture()
    guard = Guard()
    backup = game / 'BepInEx/plugins_archive/fixture'
    t.prepare_backup(game, backup, rows, guard)
    source = stage / 'bundle' / rows[0]['source']
    source.write_bytes(b'Candidate changed')
    refused(lambda: t.install_files(game, stage, backup, rows, guard), 'Candidate changed')
    assert t.inventory(game) == original
    results.append('candidate changes during non-scanning staging leave live bytes intact: PASS')

    for condition in ('running', 'other'):
        game, stage, base, rows, original, plan, mapping = next_fixture()
        guard = Guard()
        setattr(guard, condition, True)
        backup = game / 'BepInEx/plugins_archive/fixture'
        refused(lambda: t.prepare_backup(game, backup, rows, guard), 'Fixture')
        assert not backup.exists()
        refused(lambda: t.install_files(game, stage, backup, rows, guard), 'Fixture')
        assert t.inventory(game) == original
    results.append('game/other-installer refusal before first live operation: PASS')

    game, stage, base, rows, original, plan, mapping = next_fixture()
    guard = Guard()
    backup = game / 'BepInEx/plugins_archive/fixture'
    t.prepare_backup(game, backup, rows, guard)
    t.install_files(game, stage, backup, rows, guard)
    foreign = next(r for r in rows if r['kind'] == 'replace' and r['target'].endswith('.json'))
    (game / foreign['target']).write_bytes(b'Foreign replacement')
    before = t.inventory(game)
    refused(lambda: t.restore_files(game, backup, rows, guard), 'Unexpected owned target bytes')
    assert t.inventory(game) == before
    results.append('foreign current target refuses entire rollback before any owned mutation: PASS')

    game, stage, base, rows, original, plan, mapping = next_fixture()
    guard = Guard()
    backup = game / 'BepInEx/plugins_archive/fixture'
    t.prepare_backup(game, backup, rows, guard)
    t.install_files(game, stage, backup, rows, guard)
    (backup / 'before' / next(r['target'] for r in rows if r['kind'] == 'archive')).write_bytes(b'Bad backup')
    before = t.inventory(game)
    refused(lambda: t.restore_files(game, backup, rows, guard), 'Rollback backup differs')
    assert t.inventory(game) == before
    results.append('bad original backup refuses all restoration before mutation: PASS')

    game, stage, base, rows, original, plan, mapping = next_fixture()
    add = next(r for r in rows if r['kind'] == 'add')
    put(game, add['target'], b'Foreign DDS already present')
    backup = game / 'BepInEx/plugins_archive/fixture'
    guard = Guard()
    t.prepare_backup(game, backup, rows, guard)
    refused(lambda: t.install_files(game, stage, backup, [add], guard), 'Target changed')
    assert (game / add['target']).read_bytes() == b'Foreign DDS already present'
    results.append('new-target collision refused without overwrite: PASS')

    game, stage, base, rows, original, plan, mapping = next_fixture()
    refused(lambda: t.secure(game, '../escape'), 'Escaping')
    extra = put(stage / 'bundle', 'Unowned.receipt.json', b'{}')
    refused(lambda: t.check_assets(stage, plan, base), 'Bundle contains undeclared')
    extra.rename(stage / 'preserved-undeclared-receipt.json')
    bad = copy.deepcopy(plan)
    bad['operations'] = list(reversed(bad['operations']))
    refused(lambda: t.check_assets(stage, bad, base), 'Operations not unique/canonical/bound')
    bad = copy.deepcopy(plan)
    bad['evidence']['loader']['sha256'] = '0' * 64
    refused(lambda: t.check_assets(stage, bad, base), 'receipt changed/failed')
    bad = copy.deepcopy(plan)
    bad['operations'] = [r for r in bad['operations'] if r['kind'] != 'archive']
    bad['operationsSHA256'] = t.digest(bad['operations'])
    refused(lambda: t.check_assets(stage, bad, base), 'Every DDS must pair')
    results.append('traversal/extra bundle/order/evidence/unpaired-DDS negative controls: PASS')

    item = mapping['files'][0]
    page = stage / 'bundle' / item['target']
    for depth in (0, 1):
        valid = bytearray(dds())
        struct.pack_into('<I', valid, 24, depth)
        t.check_dds(put(stage, 'dds-2d-depth-' + str(depth) + '.dds', valid), item)
    for offset, value, marker in ((28, 2, 'header geometry'), (28, 0, 'header geometry'),
                                  (128, 99, 'Unsupported DDS'), (128, 80, 'Unsupported DDS'),
                                  (128, 83, 'Unsupported DDS'), (16, 5, 'header geometry'),
                                  (140, 2, 'Unsupported DDS'), (16, 8, 'dimensions/payload'),
                                  (8, 0x1007, 'flags/caps'), (112, 0x200, 'flags/caps'),
                                  (32, 1, 'flags/caps'), (80, 0, 'flags/caps'), (20, 32, 'dimensions/payload'),
                                  (24, 2, 'flags/caps'), (8, 0x881007, 'flags/caps'),
                                  (112, 0x200000, 'flags/caps'), (132, 4, 'Unsupported DDS')):
        corrupt = bytearray(dds())
        struct.pack_into('<I', corrupt, offset, value)
        wrong = put(stage, 'dds-negative-' + str(offset) + '.dds', corrupt)
        refused(lambda: t.check_dds(wrong, item), marker)
    results.append('DDS2D unused depth0/1 accepted; depth2/DEPTHflag/volume caps/3D plus mip/format/array negatives: PASS')

    review = put(stage, 'review.md', ('Result: **PASS**\nSource commit: `' + 'a' * 40 + '`\n'
        'Plan SHA-256: `' + 'b' * 64 + '`\nOperations SHA-256: `' + plan['operationsSHA256'] + '`\n').encode())
    t.check_review(review, 'a' * 40, 'b' * 64, plan['operationsSHA256'])
    refused(lambda: t.check_review(review, 'c' * 40, 'b' * 64, plan['operationsSHA256']), 'exact Source commit')
    review.write_text(review.read_text() + 'Result: **PASS**\n')
    refused(lambda: t.check_review(review, 'a' * 40, 'b' * 64, plan['operationsSHA256']), 'exact Result')
    results.append('independent review binds exact commit/plan/owned digest and rejects duplicates: PASS')

    outside = out / 'junction-outside'
    outside.mkdir()
    junction = game / 'fixture-junction'
    p = subprocess.run(['cmd', '/c', 'mklink', '/J', str(junction), str(outside)], capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError('Could not create retained junction fixture: ' + p.stdout + p.stderr)
    refused(lambda: t.secure(game, 'fixture-junction/file'), 'Symlink/reparse ancestry')
    results.append('actual Windows directory-junction ancestry refused: PASS')

    for cut in range(1, 9):
        game, stage, base, rows, original, plan, mapping = next_fixture()
        guard = Guard()
        backup = game / 'BepInEx/plugins_archive/fixture'
        t.prepare_backup(game, backup, rows, guard)
        t.install_files(game, stage, backup, rows, guard)
        calls = []

        def rollback_boundary(row):
            calls.append(row['target'])
            if len(calls) == cut:
                raise RuntimeError('Fixture interrupted rollback')

        refused(lambda: t.restore_files(game, backup, rows, guard, rollback_boundary), 'interrupted rollback')
        stack = t.read(base / 'executable-stack.json')
        t.check_rollback_state(game, base, original, stack, rows)
        t.restore_files(game, backup, rows, guard)
        assert t.inventory(game) == original
    results.append('interrupted rollback resumes only exact known before/after state: PASS')

    game, stage, base, rows, original, plan, mapping = next_fixture()
    expected_bytes = sum((game / r['target']).stat().st_size for r in rows if r['before'] is not None)
    expected_bytes += sum((stage / 'bundle' / r['source']).stat().st_size for r in rows if r['after'] is not None)
    replacements = [r for r in rows if r['kind'] == 'replace']
    expected_bytes += sum((stage / 'bundle' / r['source']).stat().st_size for r in replacements)
    expected_bytes += max((game / r['target']).stat().st_size for r in replacements)
    usage = type('Usage', (), {'free': expected_bytes + t.RESERVE_BYTES - 1})()
    with patch.object(t.shutil, 'disk_usage', return_value=usage):
        refused(lambda: t.install_disk_projection(game, stage, rows), 'Insufficient space')
    usage.free += 1
    with patch.object(t.shutil, 'disk_usage', return_value=usage):
        assert t.install_disk_projection(game, stage, rows)['requiredBytes'] == expected_bytes
    env = t.candidate_environment(stage, rows)
    assert t.candidate_environment(stage, rows) == env
    extra = put(env, 'Unreviewed.dll', b'not in plan')
    refused(lambda: t.candidate_environment(stage, rows), 'undeclared/missing')
    extra.rename(stage / 'preserved-extra-candidate.dll')
    dll = next(r for r in rows if r['target'].endswith('.dll'))
    (env / Path(dll['target']).name).write_bytes(b'changed candidate')
    refused(lambda: t.candidate_environment(stage, rows), 'no refresh')
    results.append('disk peak/reserve and repeatable exact candidate ABI environment controls: PASS')

    item = copy.deepcopy(mapping['files'][0])
    item['role'] = 'mask'
    gates = {'alphaAbsError': 8, 'redGreenFrameDetail': 'unchanged fixture threshold'}
    settings = {'encoder': 'nondeployable fixture', 'quality': 'same fixed value'}
    controls = {
        'failedControl': {'schema': 'troop_dds_mask_codec_control/1', 'passed': False,
                          'source': item['source'], 'format': 'BC3_UNORM', 'sourceSHA256': item['oldSHA256'],
                          'gateSettings': gates, 'gateSettingsSHA256': t.digest(gates)},
        'successfulControl': {'schema': 'troop_dds_mask_codec_control/1', 'passed': True,
                              'source': item['source'], 'format': 'BC7_UNORM', 'sourceSHA256': item['oldSHA256'],
                              'gateSettings': gates, 'gateSettingsSHA256': t.digest(gates),
                              'settings': settings, 'candidateSHA256': item['newSHA256']}}
    item['codecException'] = {'reason': 'Fixture BC3 detail failure with unchanged gates', 'settings': settings}
    for name, receipt in controls.items():
        path = 'evidence/' + name + '.json'
        t.write(stage / path, receipt)
        item['codecException'][name] = {'source': path, 'sha256': t.sha(stage / path)}
    t.check_mask_exception(stage, item)
    bad = copy.deepcopy(item)
    del bad['codecException']
    refused(lambda: t.check_mask_exception(stage, bad), 'reason/settings')
    bad = copy.deepcopy(item)
    bad['codecException']['successfulControl']['sha256'] = '0' * 64
    refused(lambda: t.check_mask_exception(stage, bad), 'receipt hash differs')
    for field, wrong in (('gateSettings', {'alphaAbsError': 99}), ('candidateSHA256', '0' * 64),
                         ('sourceSHA256', '0' * 64), ('passed', False), ('settings', {'quality': 'changed'})):
        changed = copy.deepcopy(controls['successfulControl'])
        changed[field] = wrong
        path = 'evidence/changed-' + field + '.json'
        t.write(stage / path, changed)
        bad = copy.deepcopy(item)
        bad['codecException']['successfulControl'] = {'source': path, 'sha256': t.sha(stage / path)}
        refused(lambda: t.check_mask_exception(stage, bad), 'BC7')
    results.append('BC7 mask exception binds failed BC3/success BC7 source, exact gates, settings and bytes: PASS')

    game, stage, base, rows, original, plan, mapping = next_fixture()
    census_path = stage / 'src' / t.REL / 'design/ASSET_CENSUS.json'
    census = t.read(census_path)
    census['assets'][0]['role'] = 'mask'
    t.write(census_path, census)
    mapping['files'][0]['role'] = 'mask'
    mapping['files'][0]['format'] = 'BC1_UNORM'
    t.write(stage / 'mapping.json', mapping)
    plan['conversionMapping']['sha256'] = t.sha(stage / 'mapping.json')
    refused(lambda: t.check_assets(stage, plan, base), 'cannot discard captured fractional alpha')
    census['assets'][0]['role'] = 'color'
    census['assets'].append({'path': 'BepInEx/plugins/ByzantinePreview/units/Unexpected/page0.png'})
    t.write(census_path, census)
    refused(lambda: t.check_assets(stage, plan, base), 'complete scope')
    results.append('fractional-alpha BC1 and missing committed asset-scope negative controls: PASS')

    game, stage, base, rows, original, plan, mapping = next_fixture()
    t.write(stage / 'plan.json', plan)
    put(stage, 'review.md', b'Fixture only')
    lock_calls = []
    lock = types.SimpleNamespace(
        acquire=lambda *args: lock_calls.append('acquired') or 'fixture-token',
        release=lambda game, token: lock_calls.append('released-' + token) or True)
    original_secure = t.secure
    def setup_failure(root, relative):
        if Path(root) == stage and relative.startswith('gates/'):
            raise RuntimeError('Injected post-acquisition setup failure')
        return original_secure(root, relative)
    argv = ['transaction.py', 'verify', '--repo', str(stage), '--game', str(game),
            '--plan', str(stage / 'plan.json'), '--baseline', str(base), '--review', str(stage / 'review.md')]
    with patch.object(sys, 'argv', argv), patch.dict(sys.modules, {'install_lock': lock, 'install_abi_migration': Guard()}), \
            patch.object(t, 'check_assets', return_value=(original, t.read(base / 'executable-stack.json'))), \
            patch.object(t, 'check_review'), patch.object(t, 'check_source'), patch.object(t, 'secure', setup_failure):
        refused(t.main, 'post-acquisition setup failure')
    assert lock_calls == ['acquired', 'released-fixture-token']
    results.append('post-acquisition setup failure releases its lock with no live operations: PASS')

    game, stage, base, rows, original, plan, mapping = next_fixture()
    weakened = copy.deepcopy(mapping)
    weakened['gateSettings']['limits']['fixtureOnly'] = 100
    weakened['gateSettingsSHA256'] = t.digest(weakened['gateSettings'])
    weakened['quality']['limits'] = weakened['gateSettings']['limits']
    t.write(stage / 'weakened-mapping.json', weakened)
    bad = copy.deepcopy(plan)
    bad['conversionMapping'] = {'source': 'weakened-mapping.json', 'sha256': t.sha(stage / 'weakened-mapping.json')}
    refused(lambda: t.check_assets(stage, bad, base), 'thresholds differ from committed gate source')
    art = t.read(base / 'art-inventory.json')
    registry = t.read(stage / 'src' / t.REL / 'design/MANIFEST_REGISTRY_AUDIT.json')
    private_table = 'BepInEx/plugins/ByzantineBorderRiderActions/art/private/frames.tsv'
    table = put(base / 'art', private_table,
                b'slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu\n0\t0\t0\t0\t0\t4\t4\t0\t0\t1\n')
    art[private_table] = {'sha256': t.sha(table)}
    refused(lambda: t.check_conversion_reports(stage, plan, mapping, registry, base, art), 'complete committed frame/companion scope')
    results.append('weakened receipt thresholds and omitted nonmanifest captured frame-bank coverage refused: PASS')

    game, stage, base, rows, original, plan, mapping = next_fixture()
    by_target = {r['target']: r for r in rows}
    art = t.read(base / 'art-inventory.json')
    loader = t.read(stage / plan['evidence']['loader']['source'])
    binding = loader['corpus']
    receipt = t.read(stage / binding['source'])
    t.check_corpus_evidence(stage, plan, binding, by_target, base, art)
    entries = t.read(stage / loader['entrypoints']['source'])
    entries['source_and_module_identities_stable'] = False
    t.write(stage / 'evidence/entrypoints/unstable.json', entries)
    refused(lambda: t.check_entrypoint_evidence(stage, plan,
            {'source': 'evidence/entrypoints/unstable.json', 'sha256': t.sha(stage / 'evidence/entrypoints/unstable.json')}, by_target),
            'Combined actual five-provider entrypoint receipt required')
    def changed_corpus(value):
        t.write(stage / 'evidence/corpus/changed.json', value)
        return {'source': 'evidence/corpus/changed.json', 'sha256': t.sha(stage / 'evidence/corpus/changed.json')}
    bad = copy.deepcopy(receipt)
    bad['source_and_module_identities_stable'] = False
    refused(lambda: t.check_corpus_evidence(stage, plan, changed_corpus(bad), by_target, base, art), 'exact-candidate metadata corpus')
    bad = copy.deepcopy(receipt)
    bad['runs'].pop()
    refused(lambda: t.check_corpus_evidence(stage, plan, changed_corpus(bad), by_target, base, art), 'three warm-requested')
    bad = copy.deepcopy(receipt)
    bad['asset_inputs']['candidate'][mapping['files'][0]['target']]['sha256'] = '0' * 64
    refused(lambda: t.check_corpus_evidence(stage, plan, changed_corpus(bad), by_target, base, art), 'actual file hash differs')
    bad = copy.deepcopy(receipt)
    report_path = stage / 'evidence/corpus' / bad['runs'][0]['report']
    detailed = t.read(report_path)
    detailed['coverage'][0]['changedAliasCount'] = 1
    t.write(stage / 'evidence/corpus/changed-detail.json', detailed)
    bad['runs'][0]['report'] = 'changed-detail.json'
    bad['runs'][0]['report_sha256'] = t.sha(stage / 'evidence/corpus/changed-detail.json')
    refused(lambda: t.check_corpus_evidence(stage, plan, changed_corpus(bad), by_target, base, art), 'metadata counts, aliases or call order differ')
    detailed['coverage'] = t.read(report_path)['coverage']
    detailed['trace_totals']['hashed_bytes'] += 1
    t.write(stage / 'evidence/corpus/changed-detail.json', detailed)
    bad['runs'][0]['trace_totals'] = detailed['trace_totals']
    bad['runs'][0]['report_sha256'] = t.sha(stage / 'evidence/corpus/changed-detail.json')
    refused(lambda: t.check_corpus_evidence(stage, plan, changed_corpus(bad), by_target, base, art), 'per-path file/hash accounting')
    results.append('complete metadata corpus sample, real-byte identity, aliases and repeated accounting negative controls: PASS')

    game, stage, base, rows, original, plan, mapping = next_fixture()
    art = t.read(base / 'art-inventory.json')
    mask_row = plan['evidence']['maskChannels']
    supplemental = t.read(stage / mask_row['source'])
    t.check_mask_channels(stage, plan, mapping, base, art)
    def changed_mask(value):
        bad = copy.deepcopy(plan)
        t.write(stage / 'evidence/mask-channels/changed.json', value)
        bad['evidence']['maskChannels'] = {'source': 'evidence/mask-channels/changed.json',
                                         'sha256': t.sha(stage / 'evidence/mask-channels/changed.json')}
        return bad
    bad = copy.deepcopy(supplemental)
    bad['bindings']['rawFrames']['sha256'] = '0' * 64
    refused(lambda: t.check_mask_channels(stage, changed_mask(bad), mapping, base, art), 'inputs differ')
    bad = copy.deepcopy(supplemental)
    bad['thresholds']['visibleWeightedBlueAlpha']['mae'] = 255
    refused(lambda: t.check_mask_channels(stage, changed_mask(bad), mapping, base, art), 'limits differ')
    bad = copy.deepcopy(supplemental)
    bad['coverage']['expectedIdentitySHA256'] = '0' * 64
    refused(lambda: t.check_mask_channels(stage, changed_mask(bad), mapping, base, art), 'coverage differs')
    bad = copy.deepcopy(supplemental)
    bad['actualShaderExecuted'] = True
    refused(lambda: t.check_mask_channels(stage, changed_mask(bad), mapping, base, art), 'exact offline boundary')
    failure = put(stage, 'evidence/mask-channels/failures.jsonl', b'Unreviewed supplemental failure\n')
    bad = copy.deepcopy(supplemental)
    bad['failureEvidence']['sha256'] = t.sha(failure)
    refused(lambda: t.check_mask_channels(stage, changed_mask(bad), mapping, base, art), 'failure evidence is nonempty')
    results.append('supplemental mask-channel raw/source pins, strict thresholds, full identities and failure evidence controls: PASS')

    game, stage, base, rows, original, plan, mapping = next_fixture()
    t.write(stage / 'plan.json', plan)
    refused(lambda: t.canonical_absolute('relative-root'), 'Explicit absolute')
    args = ['transaction.py', 'verify', '--repo', str(stage), '--game', str(game.parent / 'wrong-game'),
            '--plan', str(stage / 'plan.json'), '--baseline', str(base), '--review', str(stage / 'review.md')]
    with patch.object(sys, 'argv', args):
        refused(t.main, 'game differs from captured canonical installation')
    results.append('absolute roots and exact captured game path refused before lock or live operation: PASS')

    import build_plan as builder
    game, stage, base, rows, original, plan, mapping = next_fixture()
    case = game.parent
    conversion, transform, private_repo = case / 'conversion', case / 'transform', case / 'committed-fixture-repo'
    conversion.mkdir()
    transform.mkdir()
    private_repo.mkdir()
    def pin(path):
        return {'path': str(path), 'sha256': t.sha(path)}
    for item in mapping['files'] + mapping['metadata']:
        source = stage / 'bundle' / item['target']
        put(conversion / 'art', item['target'], source.read_bytes())
    put(conversion, 'mapping.json', (stage / 'mapping.json').read_bytes())
    reports = {}
    for name, row in plan['conversionReports'].items():
        reports[name] = pin(put(conversion, name, (stage / row['source']).read_bytes()))
    release = t.read(stage / 'evidence/transform.json')
    for provider in release['providers']:
        target = provider['target']
        name = Path(target).stem
        recipe = {'afterVersion': 'fixture-new'}
        t.write(transform / (name + '.recipe.json'), recipe)
        provider['recipeSHA256'] = t.sha(transform / (name + '.recipe.json'))
        scope = t.read(stage / ('evidence/' + name + '-scope.json'))
        scope['recipeSHA256'] = provider['recipeSHA256']
        t.write(transform / name / 'scope.json', scope)
        provider['scopeSHA256'] = t.sha(transform / name / 'scope.json')
        put(transform / name / 'candidate', name + '.dll', (stage / 'bundle' / target).read_bytes())
    t.write(transform / 'receipt.json', release)
    for source in (stage / 'src').rglob('*'):
        if source.is_file():
            put(private_repo, source.relative_to(stage / 'src').as_posix(), source.read_bytes())
    for name in ('capture.py', 'transaction.py', 'build_plan.py'):
        put(private_repo, t.REL + '/release/' + name, Path(__file__).with_name(name).read_bytes())
    for relative in t.EXTRA:
        if not (private_repo / relative).exists():
            put(private_repo, relative, b'Nondeployable shared tool fixture')
    def git(*args):
        return subprocess.check_output(['git', '-C', str(private_repo), *args], stderr=subprocess.STDOUT)
    git('init')
    git('config', 'core.autocrlf', 'false')
    git('add', '--', '.')
    git('-c', 'user.name=DDS Fixture', '-c', 'user.email=fixture@example.invalid', 'commit', '-m', 'Nondeployable isolated DDS plan fixture')
    commit = git('rev-parse', 'HEAD').decode().strip()
    inputs = {'schema': 'troop_dds_release_inputs/1', 'sourceCommit': commit, 'baseline': str(base),
              'baselineIndexSHA256': t.sha(base / 'index.json'), 'conversionRoot': str(conversion),
              'transformRoot': str(transform), 'conversion': pin(conversion / 'mapping.json'),
              'transform': pin(transform / 'receipt.json'), 'adapter': pin(stage / 'evidence/adapter.json'),
              'measurement': pin(stage / 'evidence/measurement.json'), 'conversionReports': reports,
              'entrypoints': pin(stage / 'evidence/entrypoints/receipt.json'), 'corpus': pin(stage / 'evidence/corpus/receipt.json'),
              'maskChannels': pin(stage / 'evidence/mask-channels/receipt.json')}
    t.write(case / 'inputs.json', inputs)
    candidate = builder.prepare(private_repo, case / 'inputs.json', case / 'copy-stage')
    t.check_assets(case / 'copy-stage', candidate, base)
    assert t.read(case / 'copy-stage/build-state.json')['state'] == 'COMPLETE'
    refused(lambda: builder.prepare(private_repo, case / 'inputs.json', case / 'copy-stage'), 'fresh private stage')
    inputs['immutableConversionArtifactRoot'] = str(conversion)
    t.write(case / 'link-inputs.json', inputs)
    refused(lambda: builder.prepare(private_repo, case / 'link-inputs.json', case / 'rejected-link-stage', True), 'read-only immutable')
    assert not (case / 'rejected-link-stage').exists()
    dds_path = conversion / 'art' / mapping['files'][0]['target']
    dds_path.chmod(stat.S_IREAD)
    linked = builder.prepare(private_repo, case / 'link-inputs.json', case / 'linked-stage', True)
    assert dds_path.samefile(case / 'linked-stage/bundle' / mapping['files'][0]['target'])
    t.check_assets(case / 'linked-stage', linked, base)
    assert all((stage / 'bundle' / r['source']).is_file() for r in rows if r['after'] is not None)
    assert t.inventory(game) == original
    results.append('committed exact plan builder copies and read-only NTFS hardlinks in isolated git/artifact fixtures: PASS')

    # Actual Git archive endings, rather than a rewritten export approximation.
    put(private_repo, '.gitattributes', b'* text eol=crlf\n')
    git('add', '--', '.gitattributes')
    git('-c', 'user.name=DDS Fixture', '-c', 'user.email=fixture@example.invalid', 'commit', '-m', 'Nondeployable CRLF archive fixture')
    crlf_commit = git('rev-parse', 'HEAD').decode().strip()
    exports = builder.git_export(private_repo, crlf_commit, t.required_source_paths(private_repo, crlf_commit))
    census_source = t.REL + '/design/ASSET_CENSUS.json'
    blob = builder.git_blob(private_repo, crlf_commit, census_source)
    assert exports[census_source] != blob and exports[census_source].replace(b'\r\n', b'\n') == blob.replace(b'\r\n', b'\n')
    inputs['sourceCommit'] = crlf_commit
    t.write(case / 'crlf-old-receipt-inputs.json', inputs)
    refused(lambda: builder.prepare(private_repo, case / 'crlf-old-receipt-inputs.json', case / 'crlf-rejected-old-receipt'),
            'Supplemental mask-channel inputs differ')
    mask = t.read(stage / 'evidence/mask-channels/receipt.json')
    mask['bindings']['committedCensus']['sha256'] = t.hashlib.sha256(exports[census_source]).hexdigest()
    t.write(stage / 'evidence/mask-channels/crlf-receipt.json', mask)
    inputs['maskChannels'] = pin(stage / 'evidence/mask-channels/crlf-receipt.json')
    t.write(case / 'crlf-inputs.json', inputs)
    crlf = builder.prepare(private_repo, case / 'crlf-inputs.json', case / 'crlf-stage')
    assert crlf['sourceBindings'][census_source] == {'blobSHA256': t.hashlib.sha256(blob).hexdigest(),
                                                   'exportSHA256': t.hashlib.sha256(exports[census_source]).hexdigest()}
    exported_guard = case / 'crlf-stage/src' / t.REL / 'release/transaction.py'
    guard_spec = importlib.util.spec_from_file_location('crlf_exported_guard', exported_guard)
    guard_module = importlib.util.module_from_spec(guard_spec)
    guard_spec.loader.exec_module(guard_module)
    guard_module.check_source(private_repo, case / 'crlf-stage', crlf)
    assert t.inventory(game) == original
    # A substituted archive differs semantically from the Git blob and refuses.
    put(private_repo, t.REL + '/release/substitution.py', b'SUBSTITUTION = "$Format:%H$"\n')
    put(private_repo, '.gitattributes', b'* text eol=crlf\n**/substitution.py export-subst\n')
    git('add', '--', '.gitattributes', t.REL + '/release/substitution.py')
    git('-c', 'user.name=DDS Fixture', '-c', 'user.email=fixture@example.invalid', 'commit', '-m', 'Nondeployable archive substitution RED fixture')
    inputs['sourceCommit'] = git('rev-parse', 'HEAD').decode().strip()
    t.write(case / 'substitution-inputs.json', inputs)
    refused(lambda: builder.prepare(private_repo, case / 'substitution-inputs.json', case / 'substitution-rejected'),
            'substituted committed source beyond CRLF/LF')
    assert not (case / 'substitution-rejected').exists()
    results.append('actual LF/CRLF Git archives preserve separate source hashes and strict receipt identity; export-subst refused: PASS')

    for fault in ('none', 'after-abi', 'game-reopened-after-write', 'backup-only'):
        game, stage, base, rows, original, plan, mapping = next_fixture()
        t.write(stage / 'plan.json', plan)
        review = ('Result: **PASS**\nSource commit: `' + plan['sourceCommit'] + '`\nPlan SHA-256: `'
                  + t.sha(stage / 'plan.json') + '`\nOperations SHA-256: `' + plan['operationsSHA256'] + '`\n')
        put(stage, 'review.md', review.encode())
        receipt_path = game.parent / 'private-install.json'
        guard = Guard()
        lock_calls, gate_calls, journals = [], [], []
        lock = types.SimpleNamespace(
            acquire=lambda *args: lock_calls.append('acquired') or 'fixture-token',
            release=lambda game, token: lock_calls.append('released') or True,
            journal=lambda game, row: journals.append(row))
        def gate(command, log):
            command = list(map(str, command))
            gate_calls.append(log.name)
            if command[0] == 'pwsh':
                path = Path(command[command.index('-OutputPath') + 1])
                t.write(path, {'current': True, 'passed': True,
                        'installedSha256': original['BepInEx/plugins/000shcdese/SHCDESE.dll']})
            if log.name == 'abi-after.log' and fault in ('after-abi', 'game-reopened-after-write'):
                if fault == 'game-reopened-after-write':
                    guard.running = True
                raise RuntimeError('Injected post-write fixture ABI failure')
            return types.SimpleNamespace(stdout='PASS: fixture ABI boundary only\n', returncode=0)
        args = ['transaction.py', 'install', '--repo', str(stage), '--game', str(game), '--plan', str(stage / 'plan.json'),
                '--baseline', str(base), '--review', str(stage / 'review.md'), '--receipt', str(receipt_path)]
        real_backup = t.prepare_backup
        def failed_backup(*params):
            real_backup(*params)
            raise RuntimeError('Injected backup-only fixture failure')
        backup_action = failed_backup if fault == 'backup-only' else real_backup
        with patch.dict(sys.modules, {'install_lock': lock, 'install_abi_migration': guard}), \
                patch.object(t, 'check_source'), patch.object(t, 'run', gate), patch.object(t, 'prepare_backup', backup_action):
            with patch.object(sys, 'argv', args):
                if fault == 'none':
                    t.main()
                    assert t.read(receipt_path)['state'] == 'INSTALLED'
                    t.check_owned(game, rows, after=True)
                else:
                    refused(t.main, 'Injected')
                    if fault == 'game-reopened-after-write':
                        assert t.read(receipt_path)['state'] == 'BACKED_UP'
                        t.check_owned(game, rows, after=True)
                    else:
                        assert t.inventory(game) == original
                        assert 'abi-restored.log' in gate_calls
            guard.running = False
            if fault != 'backup-only':
                args[1] = 'rollback'
                with patch.object(sys, 'argv', args):
                    t.main()
                assert t.inventory(game) == original
                assert 'rollback-abi-after.log' in gate_calls
        assert len([c for c in lock_calls if c == 'acquired']) == len([c for c in lock_calls if c == 'released'])
        if fault != 'none':
            assert any(j['action'] == 'failure' for j in journals)
    results.append('actual CLI install/intent/rollback/failure journals with explicit source/process/ABI/lock stubs: PASS')
    report = {'schema': 'troop_dds_transaction_tests/1', 'result': 'PASS', 'fixtureCases': number,
              'groups': results, 'boundaries': ['Process states are stubs', 'No real shared lock/currency/ABI invoked',
              'No loader/render/GPU or compression quality tested', 'Fixture DDS payload is nondeployable',
              'Only retained fake game directories under requested private test output are modified'],
              'realGameWrites': False, 'inputs': test_source_inputs}
    if any(t.sha(Path(__file__).with_name(name)) != fingerprint for name, fingerprint in test_source_inputs.items()):
        raise RuntimeError('Release source changed during fixture tests')
    t.write(out / 'tests.json', report)
    print('\n'.join(results))
    print('PASS: actual file primitives; declared process/ABI/quality boundaries; no real game writes')


if __name__ == '__main__':
    main()
