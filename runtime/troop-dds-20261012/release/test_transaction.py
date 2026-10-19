"""Actual DDS transaction file primitives in retained disposable fixtures.

Game/process callbacks are explicit stubs. No real lock/currency/native ABI,
renderer, compression quality or live installation is claimed by these tests.
"""
import argparse
import copy
import contextlib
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
import zipfile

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


FIXTURE_MEASUREMENT_SCHEMA = 'troop_dds_fixture_measurement_boundary/1'


def fixture_measurement_document(proof, mapping, mapping_sha, measurement, measurement_sha,
                                 baseline_art, candidate):
    """Validate genuine tiny-file joins; do not simulate a measured worker run."""
    expected = [{'source': row['source'], 'target': row['target'], 'original': row['oldSHA256'],
                 'candidate': row['newSHA256']} for row in mapping['files']]
    if (proof.get('schema') != FIXTURE_MEASUREMENT_SCHEMA or proof.get('fixtureOnly') is not True
            or proof.get('realMeasurementAccepted') is not False
            or proof.get('mappingSHA256') != mapping_sha
            or proof.get('measurementSHA256') != measurement_sha
            or proof.get('files') != expected or measurement['totals']['files'] != len(expected)):
        raise RuntimeError('Explicit nondeployable fixture measurement boundary differs')
    for row in expected:
        if (t.file_hash(baseline_art, row['source']) != row['original']
                or t.file_hash(candidate, row['target']) != row['candidate']):
            raise RuntimeError('Actual fixture measurement file/hash identity differs')


def fixture_same_host_measurement(stage, plan, mapping, measurement, art):
    """Named test-only boundary replacing the actual worker/companion consumer."""
    row = plan['evidence']['measurementProof']
    path = t.secure(stage, row['source'])
    if path.stat().st_size != row['bytes']:
        raise RuntimeError('Fixture measurement proof length differs')
    proof = t.bound_receipt(stage, row)
    # The immutable baseline art argument is not available at this seam. The
    # original PNG bytes were already checked by real check_assets; the named
    # proof retains those same identities and candidate bytes are checked here.
    expected = [{'source': item['source'], 'target': item['target'], 'original': item['oldSHA256'],
                 'candidate': item['newSHA256']} for item in mapping['files']]
    if (proof.get('schema') != FIXTURE_MEASUREMENT_SCHEMA or proof.get('fixtureOnly') is not True
            or proof.get('realMeasurementAccepted') is not False or proof.get('files') != expected
            or proof.get('mappingSHA256') != t.sha(t.secure(stage, plan['conversionMapping']['source']))
            or proof.get('measurementSHA256') != t.sha(t.secure(stage, plan['evidence']['measurement']['source']))
            or measurement['totals']['files'] != len(expected)
            or any(art[item['source']]['sha256'] != item['oldSHA256'] for item in mapping['files'])
            or any(t.file_hash(stage / 'bundle', item['target']) != item['newSHA256'] for item in mapping['files'])):
        raise RuntimeError('Actual fixture-only measurement correspondence differs')


def fixture_measurement_artifacts(inputs, game, output):
    """Copy a plainly synthetic boundary receipt, never five fabricated runs."""
    row = inputs['measurementProof']
    path = Path(row['path'])
    if t.sha(path) != row['sha256'] or path.stat().st_size != row['bytes']:
        raise RuntimeError('Fixture measurement companion byte binding differs')
    mapping_path, measurement_path = Path(inputs['conversion']['path']), Path(inputs['measurement']['path'])
    fixture_measurement_document(t.read(path), t.read(mapping_path), t.sha(mapping_path),
        t.read(measurement_path), t.sha(measurement_path), Path(inputs['baseline']) / 'art',
        Path(inputs['conversionRoot']) / 'art')
    binding = {'source': 'evidence/measurement/proof.json', 'sha256': row['sha256'], 'bytes': row['bytes']}
    return binding, [(path, binding['source'], binding['sha256'], False)]


def fixture_coverage_sources(destination):
    """Use exact committed coverage blobs in the isolated Git export fixture."""
    repository = next((parent for parent in Path(__file__).resolve().parents
                       if (parent / '.git').exists()), None)
    if repository is None:
        raise RuntimeError('Explicit enclosing committed source repository unavailable for fixture metadata')
    def git(*args):
        return subprocess.check_output(['git', '-C', str(repository), *args])
    commit = git('rev-parse', 'HEAD').decode().strip()
    coverage = git('ls-tree', '-r', '--name-only', commit, '--', 'tools/art_coverage').decode().splitlines()
    required = set(t.COVERAGE_FILES) | set(coverage) | {t.REL + '/release/dds_coverage.py'}
    for relative in sorted(required):
        raw = git('show', commit + ':' + relative)
        if relative == t.COVERAGE_MANIFEST:
            assert t.hashlib.sha256(raw.replace(b'\r\n', b'\n')).hexdigest() == t.COVERAGE_MANIFEST_SHA
        put(destination, relative, raw)
    return {'sourceCommit': commit, 'files': sorted(required), 'actualArtApproval': False}


class FixtureCoverageLifecycle:
    """Named fake-art lifecycle; actual tiny-file/hash/lock order stays real."""
    def __init__(self, repo, stage, planfile, baseline, review, lock_calls):
        self.stage, self.planfile, self.baseline = map(Path, (stage, planfile, baseline))
        self.plan_sha = t.sha(self.planfile)
        self.plan = t.read(self.planfile)
        self.protected, self.stack = t.check_assets(self.stage, self.plan, self.baseline)
        self.lock_calls, self.phases, self.closed = lock_calls, [], False

    def revalidate(self):
        if self.closed or t.sha(self.planfile) != self.plan_sha:
            raise RuntimeError('Fixture coverage lifecycle plan changed or closed')
        assert t.check_assets(self.stage, self.plan, self.baseline) == (self.protected, self.stack)

    def check(self, game, phase, output, expect=None):
        self.revalidate()
        if phase not in ('candidate', 'under-lock', 'installed'):
            raise RuntimeError('Unknown fixture coverage phase')
        if phase == 'candidate':
            assert self.phases == [] and self.lock_calls == []
        else:
            assert self.lock_calls and self.lock_calls[-1] == 'acquired'
        if phase == 'installed':
            assert self.phases == ['candidate', 'under-lock'] and expect['phase'] == 'under-lock'
            expected = dict(self.protected)
            for row in self.plan['operations']:
                if row['after'] is None:
                    expected.pop(row['target'], None)
                else:
                    expected[row['target']] = row['after']
            assert t.inventory(game) == expected
            t.check_owned(game, self.plan['operations'], after=True)
        else:
            assert t.inventory(game) == self.protected
            t.check_owned(game, self.plan['operations'])
        self.phases.append(phase)
        return {'schema': 'troop_dds_fixture_coverage_boundary/1', 'phase': phase,
                'actualArtApproval': False, 'actualNativeOrRenderAcceptance': False,
                'operationsSHA256': t.digest(self.plan['operations'])}

    def summary(self, *observations):
        assert all(row['schema'] == 'troop_dds_fixture_coverage_boundary/1' for row in observations)
        return {'schema': 'troop_dds_fixture_coverage_boundary/1', 'phases': [row['phase'] for row in observations],
                'actualArtApproval': False, 'actualNativeOrRenderAcceptance': False}

    def close(self):
        self.closed = True  # Python fixture lifecycle only; no fabricated native handles.


def fixture_coverage_factory(lock_calls):
    return types.SimpleNamespace(create=lambda repo, stage, planfile, baseline, review:
        FixtureCoverageLifecycle(repo, stage, planfile, baseline, review, lock_calls))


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
    # Exercise the actual complete loader membership gate with real tiny-file
    # hashes. These explicitly synthetic source files are never compiled.
    for path in sorted(t.loader_source_paths()):
        target = stage / 'src' / path
        if not target.exists():
            data = (Path(t.__file__).read_bytes() if path == t.REL + '/release/transaction.py'
                    else b'Nondeployable complete loader input fixture')
            put(stage / 'src', path, data)
        bindings[path] = {'blobSHA256': t.sha(target), 'exportSHA256': t.sha(target)}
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
        'sourceHashes': {path: bindings[path]['exportSHA256'] for path in sorted(t.loader_source_paths())},
        'providers': providers})
    adapter = evidence_file('evidence/adapter.json', {
        'schema': 'troop_dds_loader_checks/1', 'passed': True, 'actual_helper_source_compiled': True,
        'exact_se_reference_compile': True, 'source_adapter_fixture': True, 'installed_transform_coverage': False,
        'stack': {'se_sha256': protected[se]},
        'inputs': {path[len(t.REL + '/loader/'):]: row['exportSHA256'] for path, row in bindings.items()
                   if path.startswith(t.REL + '/loader/')},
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
    measurement_proof = evidence_file('evidence/measurement/proof.json', {
        'schema': FIXTURE_MEASUREMENT_SCHEMA, 'fixtureOnly': True, 'realMeasurementAccepted': False,
        'mappingSHA256': t.sha(stage / 'mapping.json'), 'measurementSHA256': measurement['sha256'],
        'files': [{'source': row['source'], 'target': row['target'], 'original': row['oldSHA256'],
                   'candidate': row['newSHA256']} for row in mapping['files']]})
    measurement_proof['bytes'] = (stage / measurement_proof['source']).stat().st_size
    evidence = {'conversion': {'source': 'mapping.json', 'sha256': t.sha(stage / 'mapping.json')},
                'loader': loader, 'measurement': measurement, 'measurementProof': measurement_proof}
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


def codec_provenance_checks(out):
    """Synthetic compressed bytes only; no encoder/decoder/quality acceptance."""
    root = out / 'codec-primitives'
    stage, base = root / 'stage', root / 'baseline'
    game = root / 'nondeployable-game'; game.mkdir(parents=True)
    sys.modules['transaction'] = t
    builder_spec = importlib.util.spec_from_file_location('codec_archive_builder', Path(__file__).with_name('build_plan.py'))
    builder = importlib.util.module_from_spec(builder_spec); builder_spec.loader.exec_module(builder)
    evidence = 'evidence/codec/fixture/'
    png_source = 'BepInEx/plugins/ByzantineUnits/units/Vanguard/body_skirmisher/page0_m.png'
    source = put(base / 'art', png_source, png())
    pair = put(base / 'art', png_source.replace('_m.png', '.png'), png())
    t.write(base / 'index.json', {'complete': True, 'fixtureOnly': True})
    header = bytearray(dds()[:148])
    struct.pack_into('<I', header, 16, 12)
    struct.pack_into('<I', header, 20, 48)
    header = bytes(header)
    item = {'source': png_source, 'target': png_source[:-4] + '.dds', 'oldSHA256': t.sha(source),
            'logicalWidth': 12, 'logicalHeight': 4, 'width': 12, 'height': 4,
            'format': 'BC7_UNORM', 'role': 'mask', 'payloadBytes': 48}
    gates = {'fixtureOnly': 'No real compression quality checked'}
    inputs, paths, dependency_inputs, dependency_artifacts = {}, {}, {}, {}
    def bind(name, path, basis='proof-evidence', **extra):
        anchor = {'proof-evidence': stage, 'source-export': stage / 'src', 'baseline-art': base / 'art', 'baseline-index': base}[basis]
        paths[name] = path
        inputs[name] = {'basis': basis, 'source': path.relative_to(anchor).as_posix(),
                        'sha256': t.sha(path), 'bytes': path.stat().st_size, **extra}
    def retain_dependencies(role, inventory):
        correspondence = {}
        for original, value in inventory['files'].items():
            fingerprint = value if isinstance(value, str) else value['sha256']
            if fingerprint not in dependency_artifacts:
                name = 'dependency' + str(len(dependency_artifacts))
                data = Path(original).read_bytes()
                path = put(stage, evidence + 'dependencies/' + name + '.bin', data)
                assert t.sha(path) == fingerprint
                bind(name, path); dependency_artifacts[fingerprint] = name
            correspondence[original] = dependency_artifacts[fingerprint]
        dependency_inputs[role] = correspondence
    bind('original', source, 'baseline-art')
    bind('pairedOriginal', pair, 'baseline-art')
    bind('baselineIndex', base / 'index.json', 'baseline-index')
    for name, filename in [('selector', 'block_select.py'), ('quality', 'quality.py'),
                           ('producer', 'block_repair.py'), ('codec', 'block_codec.py')]:
        data = b'# nondeployable source identity fixture\n'
        if name == 'producer':
            data += ('SOURCE = ' + repr(png_source) + '\nSOURCE_SHA = ' + repr(t.sha(source)) + '\n').encode()
        bind(name, put(stage / 'src', t.REL + '/conversion/' + filename, data), 'source-export')
    bind('archiveWriter', put(stage / 'src', t.REL + '/release/build_plan.py', Path(builder.__file__).read_bytes()), 'source-export')
    encoder_path = Path(__file__).parent.parent / 'conversion/encoder-pin.json'
    bind('encoderPin', put(stage / 'src', t.REL + '/conversion/encoder-pin.json', encoder_path.read_bytes()), 'source-export')
    encoder_sha = t.read(encoder_path)['sha256']
    recipe = stage / (evidence + 'recipe.json')
    t.write(recipe, {'fixtureOnly': True}); bind('recipe', recipe)
    candidates, actual, recipe_encodes = [], [], []
    for n in range(6):
        data = header + bytes([n]) * 48
        raw = put(stage, evidence + 'official-' + str(n) + '.dds', data)
        archive_path = stage / (evidence + 'official-' + str(n) + '.zip')
        archive_receipt = stage / (evidence + 'official-' + str(n) + '-archive.json')
        archived = builder.archive_codec_dds(raw, archive_path, archive_receipt, item, game,
                                             'deflated' if n % 2 == 0 else 'stored')
        bind('archiveReceipt' + str(n), archive_receipt)
        retain_dependencies('archiveReceipt' + str(n), archived['dependenciesBefore'])
        descriptor = archived['output'].copy()
        descriptor.update(archiveWriter='archiveWriter', archiveReceipt='archiveReceipt' + str(n))
        descriptor.pop('sha256'); descriptor.pop('bytes')
        bind('official' + str(n), archive_path, **descriptor)
        control = stage / (evidence + 'control-' + str(n) + '.json')
        settings = {'format': 'BC7_UNORM', 'mipLevels': 1, 'forceDx10': True, 'vflip': True,
                    'ignoreSrgb': True, 'separateAlpha': False, 'premultiply': False, 'backend': 'gpu',
                    'adapterIndex': 0, 'compressionBackend': 'gpu', 'alphaModeFromEncoder': 1,
                    'headerNormalized': False, 'uniformBcWeights': False, 'singleProc': True,
                    'blockCompressionFlags': 'x', 'extraBC7Modes': [0, 2], 'alphaWeight': n + 1}
        bindings = {'encoder': encoder_sha, 'sourceMask': item['oldSHA256'], 'sourceColour': t.sha(pair),
                    'frozenQuality': inputs['quality']['sha256'], 'preparedInput': 'd' * 64}
        t.write(control, {'schema': 'troop_dds_mask_codec_control/1', 'source': item['source'],
            'sourceSHA256': item['oldSHA256'], 'format': 'BC7_UNORM', 'candidateSHA256': t.sha(raw),
            'settings': settings, 'gateSettings': gates, 'gateSettingsSHA256': t.digest(gates), 'bindings': bindings})
        bind('control' + str(n), control)
        candidates.append({'id': 'fixture-' + str(n), 'dds': 'official' + str(n), 'control': 'control' + str(n)})
        actual.append({'id': 'fixture-' + str(n), 'sha256': t.sha(raw),
                       'control': {'source': control.name, 'sha256': t.sha(control)}, 'settings': settings})
        recipe_encodes.append({'id': 'fixture-' + str(n), 'sha256': t.sha(raw), 'alphaWeight': n + 1,
                              'control': {'sha256': t.sha(control)}, 'bindingNames': {k: k for k in bindings}})
    t.write(recipe, {'fixtureOnly': True, 'encodes': recipe_encodes, 'colourSourceSHA256': t.sha(pair),
                     'preparedFileSHA256': 'd' * 64})
    bind('recipe', recipe)
    base_path = put(stage, evidence + 'selected-base.dds', header + bytes(16) + bytes([1]) * 16 + bytes(16))
    bind('base', base_path, **t.codec_raw_binding(base_path, item))
    choice = put(stage, evidence + 'choices.bin', bytes([0, 1, 0])); bind('choices', choice)
    synthetic_runtime = put(root, 'synthetic-runtime.bin', b'No decoder/runtime acceptance; fixture bytes only')
    dependencies = {'files': {str(synthetic_runtime): {'role': 'fixtureOnly', 'sha256': t.sha(synthetic_runtime)}}}
    dependencies['inventorySHA256'] = t.digest(dependencies['files'])
    retain_dependencies('selectionProof', dependencies)
    retain_dependencies('producerProof', dependencies)
    selection_proof = {'schema': 'troop_dds_mask_block_selection_proof/1', 'source': item['source'],
        'sourceSHA256': item['oldSHA256'], 'candidateSHA256': t.sha(base_path),
        'candidateHeaderSHA256': t.hashlib.sha256(header).hexdigest(), 'candidateEncodes': actual,
        'selectorSHA256': inputs['selector']['sha256'], 'frozenQualitySHA256': inputs['quality']['sha256'],
        'encoderSHA256': encoder_sha,
        'recipeSHA256': inputs['recipe']['sha256'], 'gateSettings': gates, 'gateSettingsSHA256': t.digest(gates),
        'chosenNativeIndicesSHA256': t.sha(choice), 'chosenCounts': {r['id']: bytes([0, 1, 0]).count(n) for n, r in enumerate(candidates)},
        'everySelectedBlockEqualsOfficialSameNativeOffset': True, 'everyDecodedPixelEqualsSelectedOfficialBlock': True,
        'everyBlockRawAlphaMaxAtMost64': True, 'passed': False, 'originalFailedFrames': 1,
        'supplementalFailedFrames': 0, 'maskRawAlphaPassed': True, 'baselineIndexSHA256': t.sha(base / 'index.json'),
        'dependencies': dependencies}
    selection_proof['inputs'] = {str(source): inputs['original']['sha256'], str(recipe): inputs['recipe']['sha256']}
    selection_path = stage / (evidence + 'selection-proof.json')
    t.write(selection_path, selection_proof); bind('selectionProof', selection_path)
    selection = {'proof': 'selectionProof', 'producerSource': 'selector', 'frozenQuality': 'quality',
                 'recipe': 'recipe', 'encoderPin': 'encoderPin', 'choiceMap': 'choices', 'candidates': candidates}
    payload = b'\x10' + bytes([17]) * 15
    patch = put(stage, evidence + 'patch.bin', payload + bytes([2]) * 16); bind('patches', patch)
    target = put(stage / 'bundle', item['target'], header + payload + bytes([2]) * 16 + bytes(16))
    item['newSHA256'] = t.sha(target)
    pair_target = put(stage / 'bundle', item['target'].replace('_m.dds', '.dds'), header + bytes(48))
    pair_copy = put(stage, evidence + 'paired-final.dds', pair_target.read_bytes())
    bind('pairedCandidate', pair_copy, **t.codec_raw_binding(pair_copy, item))
    original_table = put(base / 'art', item['source'].rsplit('/', 1)[0] + '/frames.tsv',
        b'slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu\n0\t0\t0\t0\t0\t4\t4\t0.5\t0.5\t100\n1\t0\t0\t4\t0\t4\t4\t0.5\t0.5\t100\n2\t0\t0\t8\t0\t4\t4\t0.5\t0.5\t100\n')
    bind('originalFrames', original_table, 'baseline-art')
    frame_rows = [{'passed': True, 'supplementalFailures': [], 'slot': n, 'alternate': 0, 'page': 0} for n in range(3)]
    report = put(stage, evidence + 'frames.jsonl', ''.join(json.dumps(r) + '\n' for r in frame_rows).encode())
    bind('frameReport', report)
    repair_recipe = put(stage, evidence + 'repair-recipe.json', b'{"fixtureOnly":true}')
    bind('producerRecipe', repair_recipe)
    replacements = [{'nativeByteOffset': 148, 'kind': 'owned', 'mode': 4, 'payloadHex': payload.hex(),
        'blockTopDown': {'x': 0, 'y': 0},
        'payloadSHA256': t.hashlib.sha256(payload).hexdigest(), 'oldPayloadSHA256': t.hashlib.sha256(bytes(16)).hexdigest(),
        'sourceNativePixelSHA256': 'a' * 64, 'pairedAlphaNativeSHA256': 'b' * 64},
        {'nativeByteOffset': 164, 'kind': 'official', 'officialId': 'fixture-2',
         'payloadHex': bytes([2]).hex() * 16, 'blockTopDown': {'x': 1, 'y': 0},
         'payloadSHA256': t.hashlib.sha256(bytes([2]) * 16).hexdigest(),
         'oldPayloadSHA256': t.hashlib.sha256(bytes([1]) * 16).hexdigest()}]
    proof = {'schema': 'troop_dds_owned_block_repair_proof/1', 'passed': True, 'nativePayloadProof': True,
        'DIAGNOSTIC_ONLY': False, 'role': 'mask', 'source': {'path': item['source'], 'sha256': item['oldSHA256'],
            'logicalWidth': item['logicalWidth'], 'logicalHeight': item['logicalHeight'], 'pixelSHA256': '1' * 64},
        'dimensions': {'physicalWidth': item['width'], 'physicalHeight': item['height']},
        'producerSHA256': inputs['producer']['sha256'], 'sourceInputsBeforeAfterStable': True,
        'baselineIndexSHA256': t.sha(base / 'index.json'), 'gateSettings': gates, 'gateSettingsSHA256': t.digest(gates),
        'codec': {'sha256': inputs['codec']['sha256'], 'originalFrozenSHA256': inputs['codec']['sha256']},
        'pairedColour': {'sha256': inputs['pairedOriginal']['sha256']},
        'base': {'sha256': t.sha(base_path), 'proofSHA256': t.sha(selection_path),
                 'headerSHA256': inputs['base']['headerSHA256']}, 'replacements': replacements,
        'candidate': {'sha256': item['newSHA256'], 'headerUnchanged': True, 'unlistedBlocksUnchanged': True, 'changedSetExactlyListed': True,
                      'decodedPixelSHA256': 'c' * 64}, 'dependenciesBefore': dependencies,
        'dependenciesAfter': dependencies,
        'gates': {'frameCount': 3, 'originalFailures': 0, 'supplementFailures': 0, 'maskRawAlphaPassed': True},
        'baseKind': 'official-selected', 'codecSHA256': inputs['codec']['sha256'],
        'selectorSHA256': inputs['selector']['sha256'], 'frozenQualitySHA256': inputs['quality']['sha256'],
        'sourceBindings': {'block_repair.py': inputs['producer']['sha256'], 'block_codec.py': inputs['codec']['sha256']},
        'inputBindingsUnchanged': True, 'recipeSHA256': t.sha(repair_recipe),
        'replacementPayload': {'sha256': t.sha(patch), 'length': patch.stat().st_size}, 'frameReport': {'sha256': t.sha(report)}}
    input_map = {'baselineIndex': 'baselineIndex', 'sourceMask': 'original', 'sourceColour': 'pairedOriginal', 'frames': 'originalFrames'}
    proof['namedInputs'] = {role: {'source': 'retained/' + role, 'sha256': inputs[name]['sha256'], 'container': 'raw'}
                            for role, name in input_map.items()}
    proof['bindingsBefore'] = {role: row['sha256'] for role, row in proof['namedInputs'].items()}
    proof['bindingsAfter'] = dict(proof['bindingsBefore'])
    proof_path = stage / (evidence + 'owned-proof.json'); t.write(proof_path, proof); bind('producerProof', proof_path)
    package = {'schema': 'troop_dds_codec_provenance/1', 'kind': 'owned-bc7-block-repair', 'source': item['source'],
        'sourceSHA256': item['oldSHA256'], 'role': 'mask', 'candidateSHA256': item['newSHA256'],
        'dimensions': {'logicalWidth': 12, 'logicalHeight': 4, 'physicalWidth': 12, 'physicalHeight': 4},
        'gateSettings': gates, 'gateSettingsSHA256': t.digest(gates), 'baselineIndexSHA256': t.sha(base / 'index.json'),
        'producerProof': 'producerProof', 'producerSource': 'producer', 'codecSource': 'codec',
        'producerInputs': input_map, 'producerRecipe': 'producerRecipe', 'frameReport': 'frameReport',
        'pairedCandidate': 'pairedCandidate', 'base': 'base', 'patches': 'patches', 'selection': selection, 'namedInputs': inputs,
        'dependencyInputs': dependency_inputs,
        'bindingInputs': {'selectionProof': {str(source): 'original', str(recipe): 'recipe'},
                          'producerProof': {role: name for role, name in input_map.items()}}}
    package_path = stage / (evidence + 'package.json')
    def repin(value, mapped=None):
        row = copy.deepcopy(item if mapped is None else mapped)
        t.write(package_path, value)
        row['codecException'] = {'kind': value['kind'], 'reason': 'Synthetic file mechanics only',
            'proof': {'source': package_path.relative_to(stage).as_posix(), 'sha256': t.sha(package_path), 'bytes': package_path.stat().st_size}}
        return row
    item = repin(package)
    t.check_codec_exception(stage, base, item, gates)
    saved_report = report.read_bytes()
    for rows, marker in ((frame_rows[:1], 'complete page frame count'), (list(reversed(frame_rows)), 'identities/order'),
                         ([frame_rows[0], frame_rows[0], frame_rows[2]], 'identities/order'),
                         ([{**frame_rows[0], 'page': 1}, *frame_rows[1:]], 'identities/order')):
        report.write_bytes(''.join(json.dumps(r) + '\n' for r in rows).encode())
        bind('frameReport', report)
        changed_proof = copy.deepcopy(proof); changed_proof['gates']['frameCount'] = len(rows)
        changed_proof['frameReport']['sha256'] = t.sha(report)
        t.write(proof_path, changed_proof); bind('producerProof', proof_path)
        refused(lambda: t.check_codec_exception(stage, base, repin(package), gates), marker)
    report.write_bytes(saved_report); bind('frameReport', report)
    t.write(proof_path, proof); bind('producerProof', proof_path); item = repin(package)
    saved_table = original_table.read_bytes()
    original_table.write_bytes(saved_table.replace(b'\t8\t0\t4\t4\t', b'\t9\t0\t4\t4\t'))
    refused(lambda: t.owned_mask_frame_identities(paths, inputs, package, item), 'exceeds source page')
    original_table.write_bytes(saved_table)
    target_binding = t.codec_raw_binding(target, item)
    for field, wrong, marker in [('nativeByteOffset', 149, 'offsets'), ('nativeByteOffset', 148, 'offsets'),
                                  ('oldPayloadSHA256', '0' * 64, 'payload identity')]:
        changed = copy.deepcopy(proof)
        changed['replacements'][1][field] = wrong
        refused(lambda: t.check_codec_replacements(paths, inputs, package, changed, target, target_binding, item), marker)
    changed = copy.deepcopy(proof); changed['replacements'][0]['mode'] = 3
    refused(lambda: t.check_codec_replacements(paths, inputs, package, changed, target, target_binding, item), 'mode/prefix')
    corrupted = put(stage, evidence + 'unlisted-change.dds', target.read_bytes()[:-1] + b'\x01')
    refused(lambda: t.check_codec_replacements(paths, inputs, package, proof, corrupted, t.codec_raw_binding(corrupted, item), item), 'unlisted')
    bad_header = bytearray(target.read_bytes()); struct.pack_into('<I', bad_header, 24, 1)
    corrupted = put(stage, evidence + 'header-change.dds', bad_header)
    refused(lambda: t.check_codec_replacements(paths, inputs, package, proof, corrupted, t.codec_raw_binding(corrupted, item), item), 'header')
    for field, value, marker in [('storage', 'tar', 'storage'), ('member', '../payload.dds', 'member'),
                                 ('crc32', 0, 'CRC'), ('ddsBytes', 181, 'length')]:
        descriptor = copy.deepcopy(inputs['official0']); descriptor[field] = value
        def consume():
            with t.codec_dds_stream(paths['official0'], descriptor, item):
                pass
        refused(consume, marker)
    repeat = stage / (evidence + 'official-repeat.zip')
    repeat_receipt = stage / (evidence + 'official-repeat-archive.json')
    repeated = builder.archive_codec_dds(stage / (evidence + 'official-0.dds'), repeat, repeat_receipt, item, game)
    assert repeated['output']['sha256'] == inputs['official0']['sha256']
    refused(lambda: builder.archive_codec_dds(stage / (evidence + 'official-0.dds'),
        game / 'forbidden.zip', game / 'forbidden.json', item, game), 'private output')
    assert not (game / 'forbidden.zip').exists()
    refused(lambda: builder.archive_codec_dds(stage / (evidence + 'official-0.dds'), repeat,
        repeat_receipt, item, game), 'private output')
    refused(lambda: builder.archive_codec_dds(stage / (evidence + 'official-0.dds'),
        stage / (evidence + 'forbidden-method.zip'), stage / (evidence + 'forbidden-method.json'),
        item, game, 'bzip2'), 'DEFLATED or STORED')
    changed = copy.deepcopy(inputs); changed['official0']['archiveReceipt'] = 'missing'
    refused(lambda: t.check_codec_archives(paths, changed, item, package), 'writer/receipt roles')
    changed = copy.deepcopy(inputs); changed['archiveWriter']['sha256'] = 'f' * 64
    refused(lambda: t.check_codec_archives(paths, changed, item, package), 'writer/receipt differs')
    changed = copy.deepcopy(package); changed['dependencyInputs']['producerProof'] = {}
    refused(lambda: t.check_codec_dependency_inputs(paths, inputs, changed, 'producerProof', dependencies), 'correspondence incomplete')
    changed = copy.deepcopy(inputs)
    dependency_name = next(iter(dependency_inputs['producerProof'].values()))
    changed[dependency_name]['sha256'] = 'f' * 64
    refused(lambda: t.check_codec_dependency_inputs(paths, changed, package, 'producerProof', dependencies), 'dependency bytes differ')
    # Corrupt a STORED member while preserving its central CRC. The stream must
    # reject real CRC failure even after the external archive binding is repinned.
    path = stage / (evidence + 'negative-crc.zip')
    data = bytearray(paths['official1'].read_bytes())
    with zipfile.ZipFile(paths['official1']) as archive:
        entry = archive.infolist()[0]
        offset = entry.header_offset + 30 + len(entry.filename.encode()) + len(entry.extra) + 148
    data[offset] ^= 1; path.write_bytes(data)
    descriptor = copy.deepcopy(inputs['official1']); descriptor.update(sha256=t.sha(path), bytes=path.stat().st_size)
    def consume_crc():
        with t.codec_dds_stream(path, descriptor, item):
            pass
    refused(consume_crc, 'stream/CRC invalid')
    # A source may have equal bytes but changed stat identity during a read.
    path = paths['official0']; original_stat = path.stat()
    def mutate_during_stream():
        with t.codec_dds_stream(path, inputs['official0'], item):
            t.os.utime(path, ns=(original_stat.st_atime_ns, original_stat.st_mtime_ns + 1000000))
    refused(mutate_during_stream, 'changed during streaming')
    for member_name, extra_member, mode, method in [('bad.dds', False, stat.S_IFREG, zipfile.ZIP_STORED),
        ('payload.dds', True, stat.S_IFREG, zipfile.ZIP_STORED), ('payload.dds', False, stat.S_IFLNK, zipfile.ZIP_STORED),
        ('payload.dds', False, stat.S_IFREG, zipfile.ZIP_BZIP2)]:
        name = f'negative-{len(list(root.rglob("negative-*")))}.zip'
        path = stage / (evidence + name)
        info = zipfile.ZipInfo(member_name); info.create_system = 3; info.external_attr = (mode | 0o444) << 16; info.compress_type = method
        data = header + bytes(48)
        with zipfile.ZipFile(path, 'x') as z:
            z.writestr(info, data)
            if extra_member:
                z.writestr('extra', b'x')
        descriptor = copy.deepcopy(inputs['official0']); descriptor.update(sha256=t.sha(path), bytes=path.stat().st_size)
        def consume():
            with t.codec_dds_stream(path, descriptor, item):
                pass
        refused(consume, 'Codec archive')
    for value in ('../escape', '/absolute', 'folder\\escape', 'folder/name:stream', 'folder/CON', 'folder/a.', 'folder//a'):
        refused(lambda: t.codec_relative(value), 'codec')
    changed = copy.deepcopy(package)
    changed['namedInputs']['conflictingAlias'] = {**inputs['official0'],
        'source': evidence + Path(inputs['official0']['source']).name.upper()}
    refused(lambda: t.codec_package(stage, repin(changed)), 'alias/case collision')
    changed = copy.deepcopy(package); changed['namedInputs']['equivalentAlias'] = inputs['official0'].copy()
    t.codec_package(stage, repin(changed))
    alias = stage / (evidence + 'reparse')
    subprocess.run(['cmd', '/c', 'mklink', '/J', str(alias), str(base)], check=True, capture_output=True)
    escaped = {**inputs['baselineIndex'], 'source': evidence + 'reparse/index.json', 'basis': 'proof-evidence'}
    refused(lambda: t.codec_ref(stage, escaped), 'Symlink/reparse')
    for role in ('colour', 'white-companion'):
        changed = copy.deepcopy(package); changed['role'] = role
        mapped = copy.deepcopy(item); mapped['role'] = role
        refused(lambda: t.check_codec_exception(stage, base, repin(changed, mapped), gates),
                'actual committed export' if role == 'colour' else 'owned repair proof')
    # Exercise the public asset loop too: formerly color rows bypassed mask-only checks.
    game2, stage2, base2, rows2, original2, plan2, mapping2 = fixture(root, 1)
    mapping2['files'][0]['codecException'] = {'kind': 'owned-bc7-block-repair', 'reason': 'Forged color row'}
    t.write(stage2 / 'mapping.json', mapping2)
    plan2['conversionMapping']['sha256'] = t.sha(stage2 / 'mapping.json')
    refused(lambda: t.check_assets(stage2, plan2, base2), 'reason/proof namespace')
    mapped = repin(package)
    duplicate = package_path.read_text(encoding='utf-8').replace('"kind":', '"schema":"duplicate","kind":', 1)
    package_path.write_text(duplicate, encoding='utf-8')
    mapped['codecException']['proof'].update(sha256=t.sha(package_path), bytes=package_path.stat().st_size)
    refused(lambda: t.codec_package(stage, mapped), 'Duplicate codec JSON')
    changed = copy.deepcopy(package); changed['namedInputs']['producer'] = copy.deepcopy(inputs['quality'])
    refused(lambda: t.check_codec_exception(stage, base, repin(changed), gates), 'actual committed export')
    mapped = copy.deepcopy(item); mapped['codecException']['kind'] = 'unrecognized'
    refused(lambda: t.check_codec_exception(stage, base, mapped, gates), 'Unknown codec')
    # The historical selected base remains failed; it cannot become a shipping selected row.
    changed = copy.deepcopy(package); changed.update(kind='official-bc7-block-selection', candidateSHA256=t.sha(base_path),
                                                     producerProof='selectionProof', producerSource='selector')
    mapped = copy.deepcopy(item); mapped['newSHA256'] = t.sha(base_path)
    backup = target.read_bytes(); target.write_bytes(base_path.read_bytes())
    refused(lambda: t.check_codec_exception(stage, base, repin(changed, mapped), gates), 'selection proof')
    target.write_bytes(backup)
    colour_codec_checks(stage, base, root, evidence, inputs, paths, bind, dependencies, dependency_inputs, gates, repin)


def colour_codec_checks(stage, base, root, evidence, inputs, paths, bind, dependencies, dependency_inputs, gates, repin):
    """Distinct colour schema and full/tiny/owned byte membership; no quality claim."""
    full = ('production-aw32', 'aw1-x', 'aw4-x', 'aw32-x')
    tiny = ('cpu-x', 'aw8-x', 'aw16-x', 'aw64-x')
    options = list(full + tiny) + ['owned21-mode5', 'owned21-mode4', 'tail-fit-mode4-selector0', 'tail-fit-mode4-selector1', 'tail-fit-mode5']
    colour_source = 'BepInEx/plugins/ByzantineUnits/units/Vanguard/shields/triangular/diagonal_gold/body_skirmisher/page0.png'
    colour_original = put(base / 'art', colour_source, paths['pairedOriginal'].read_bytes())
    bind('colourOriginal', colour_original, 'baseline-art')
    original = inputs['colourOriginal'].copy()
    item = {'source': original['source'], 'target': original['source'][:-4] + '.dds', 'role': 'colour',
            'format': 'BC7_UNORM', 'logicalWidth': 16, 'logicalHeight': 4, 'width': 16, 'height': 4,
            'payloadBytes': 64, 'oldSHA256': original['sha256']}
    header = bytearray(dds()[:148]); struct.pack_into('<I', header, 16, 16); struct.pack_into('<I', header, 20, 64); header = bytes(header)
    producer_data = ('# Nondeployable role-aware colour byte fixture\nSOURCE = ' + repr(item['source']) + '\nFULL_NAMES = ' + repr(full)
                     + '\nTINY_NAMES = ' + repr(tiny) + '\n').encode()
    producer = put(stage / 'src', t.REL + '/conversion/colour_repair.py', producer_data); bind('colourProducer', producer, 'source-export')
    colour_mask = put(base / 'art', colour_source.replace('.png', '_m.png'), paths['original'].read_bytes())
    bind('colourSourceMask', colour_mask, 'baseline-art')
    named = {'sourceColour': 'colourOriginal', 'sourceMask': 'colourSourceMask', 'quality': 'quality'}
    for n, kind in enumerate(full):
        name = 'colourFull' + str(n); path = put(stage, evidence + kind + '.dds', header + bytes([n]) * 64)
        bind(name, path, **t.codec_raw_binding(path, item)); named[kind + 'DDS'] = name
    tiny_header = bytearray(header); struct.pack_into('<I', tiny_header, 12, 32); struct.pack_into('<I', tiny_header, 16, 32)
    struct.pack_into('<I', tiny_header, 20, 1024); tiny_header = bytes(tiny_header)
    tiny_item = {**item, 'width': 32, 'height': 32, 'payloadBytes': 1024}
    for n, kind in enumerate(tiny):
        name = 'colourTiny' + str(n); path = put(stage, evidence + kind + '.dds', tiny_header + bytes([7 + n]) * 1024)
        bind(name, path, **t.codec_raw_binding(path, tiny_item)); named[kind + 'DDS'] = name
    old_owned, new_owned = b'\x20' + bytes([20]) * 15, b'\x10' + bytes([30]) * 15
    target = put(stage / 'bundle', item['target'], header + bytes([1]) * 16 + bytes([7]) * 16 + old_owned + new_owned)
    item['newSHA256'] = t.sha(target)
    def document(role, value):
        name = 'colour' + role[0].upper() + role[1:]; path = stage / (evidence + name + '.json')
        t.write(path, value); bind(name, path); named[role] = name; return name
    grid_name = document('winningGrid', {'options': options, 'width': 4, 'height': 1, 'blockSize': 4,
                                       'sourceTopLeftBlockRows': True, 'choice': [[1, 4, 8, 10]]})
    blocks = []
    for left, kind, member in [(4, tiny[0], {'diagnosticTopLeft': [0, 0], 'inputSHA256': inputs[named[tiny[0] + 'DDS']]['ddsSHA256']}),
        (8, 'owned21-mode5', {'candidateIndex': 0, 'payloadHex': old_owned.hex(), 'payloadSHA256': t.hashlib.sha256(old_owned).hexdigest()}),
        (12, 'tail-fit-mode4-selector0', {'fitCandidateLineIndex': 0, 'candidateIndex': 0, 'payloadHex': new_owned.hex(),
                                         'payloadSHA256': t.hashlib.sha256(new_owned).hexdigest()})]:
        blocks.append({'sourceTopLeft': [left, 0], 'nativeBottomLeft': [left, 0], 'originalDDSByteOffset': 148 + left // 4 * 16,
            'sourcePixelsSHA256': 'a' * 64, 'proof': {'sourceKind': kind, **member}})
    special_name = document('winningSpecial', {'blocks': blocks})
    document('priorMode5', {'blocks': [{'sourceTopLeft': [8, 0], 'candidates': [{'payloadHex': old_owned.hex()}]}]})
    document('priorMode4', {'blocks': []})
    fit = put(stage, evidence + 'colour-fit.jsonl', (json.dumps({'original': {'sourceTopLeft': [12, 0]},
                                                  'candidates': [{'payloadHex': new_owned.hex()}]}) + '\n').encode())
    bind('colourFit', fit); named['fitCandidates'] = 'colourFit'
    parent = item['source'].rsplit('/', 1)[0] + '/'
    table = put(base / 'art', parent + 'frames.tsv', b'slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu\n0\t0\t0\t0\t0\t16\t4\t0.5\t0.5\t100\n')
    bind('colourOriginalFrames', table, 'baseline-art'); named['frames'] = 'colourOriginalFrames'
    manifest = put(base / 'art', parent + 'manifest.json', b'{}')
    t.write(manifest, {'frames': 1, 'normal': 1, 'alternate': 0, 'framesSha256': t.sha(table), 'pages': [
        {'name': 'page0.png', 'mask': 'page0_m.png', 'width': 16, 'height': 4,
         'sha256': item['oldSHA256'], 'maskSha256': inputs['colourSourceMask']['sha256']}]})
    bind('colourOriginalManifest', manifest, 'baseline-art'); named['bankManifest'] = 'colourOriginalManifest'
    frame = put(stage, evidence + 'colour-frame.jsonl', b'{"failures":["mask:fixture"],"passed":false,"slot":0,"alternate":0,"page":0,"x":0,"y":0,"width":16,"height":4}\n')
    bind('colourFrames', frame); named['winningFrames'] = 'colourFrames'
    named_rows = {role: {'source': 'retained/' + role, 'sha256': inputs[name].get('ddsSHA256', inputs[name]['sha256']),
                         'container': 'raw'} for role, name in named.items()}
    source_bindings = {'colour_repair.py': {'source': 'retained/colour_repair.py', 'sha256': inputs['colourProducer']['sha256']},
                       'block_codec.py': {'source': 'retained/block_codec.py', 'sha256': inputs['codec']['sha256']}}
    dependency_map = {role: row['sha256'] for role, row in dependencies['files'].items()}
    recipe_name = document('colourRecipe', {'schema': 'troop_dds_colour_repair_recipe/1', 'namedInputs': named_rows,
                                          'role': 'colour', 'baseKind': 'official_gpu_wholepage', 'source': item['source'], 'sourceCommit': 'd' * 40,
                                          'originalArtBaselineIndexSHA256': t.sha(base / 'index.json'), 'originalCodecSHA256': inputs['codec']['sha256'],
                                          'virtualTopDownRgbaSHA256': 'b' * 64, 'gateSettingsSHA256': t.digest(gates),
                                          'dependencyInventorySHA256': t.digest(dependency_map),
                                          'sourceBindings': source_bindings})
    named.pop('colourRecipe')
    before = {role: {'sha256': row['sha256'], 'bytes': inputs[named[role]]['bytes'], 'mtimeNs': 0} for role, row in named_rows.items()}
    before_name = document('bindingsBefore', before); after_name = document('bindingsAfter', before)
    named.pop('bindingsBefore'); named.pop('bindingsAfter')
    selected = [{'sourceTopLeft': r['sourceTopLeft'], 'nativeBottomLeft': r['nativeBottomLeft'], 'offset': r['originalDDSByteOffset'],
        'sourcePixelsSHA256': r['sourcePixelsSHA256'], 'kind': r['proof']['sourceKind'],
        'payloadSHA256': t.hashlib.sha256(p).hexdigest()} for r, p in zip(blocks, (bytes([7]) * 16, old_owned, new_owned))]
    selected_name = document('selectedProvenance', {'role': 'colour', 'blocks': selected}); named.pop('selectedProvenance')
    changed_name = document('changedOffsets', {'headerBytes': 148, 'offsets': [148, 164, 180, 196]}); named.pop('changedOffsets')
    counts = dict.fromkeys(options, 0)
    for n in (1, 4, 8, 10): counts[options[n]] += 1
    proof = {'schema': 'troop_dds_colour_repair/1', 'role': 'colour', 'baseKind': 'official_gpu_wholepage',
        'source': item['source'], 'sourceSHA256': item['oldSHA256'], 'producerSHA256': inputs['colourProducer']['sha256'],
        'sourceCommit': 'd' * 40, 'portableInputsSchema': 'troop_dds_portable_inputs/3', 'encodes': 0,
        'codecSHA256': inputs['codec']['sha256'], 'originalCodecSHA256': inputs['codec']['sha256'],
        'gateSettingsSHA256': t.digest(gates), 'originalArtBaselineIndexSHA256': t.sha(base / 'index.json'),
        'target': 'page0.dds', 'targetSHA256': item['newSHA256'], 'headerSHA256': t.hashlib.sha256(header).hexdigest(),
        'validateOnly': False, 'validatedSourceProvenance': True, 'sourceInputsDependenciesUnchanged': True,
        'headerUnchanged': True, 'everyBlockExactReviewedMember': True, 'assembledPayloads': 1,
        'softwareCompressedPayloadProof': True, 'colourFrameMetricProof': True, 'combinedPairProof': False,
        'fullCorpusProof': False, 'releaseProof': False, 'installed': False, 'liveAcceptancePending': True,
        'sourcePixelChanges': 0, 'gateChanges': 0, 'namedInputs': named_rows, 'sourceBindings': source_bindings,
        'recipeSHA256': inputs[recipe_name]['sha256'], 'qualitySHA256': inputs['quality']['sha256'],
        'dependencyInventory': dependency_map, 'dependencyInventorySHA256': t.digest(dependency_map),
        'winningGridSHA256': inputs[grid_name]['sha256'], 'winningSpecialSHA256': inputs[special_name]['sha256'],
        'expectedTopDownRgbaSHA256': 'b' * 64, 'completeOriginalBankFrames': 1, 'selectedOriginalFrames': 1, 'chosenBlockCounts': counts,
        'changedNativeBlocks': 4, 'unchangedNativeBlocks': 0,
        'frameProof': {'colourFailedFrames': 0, 'colourFrameMetricProof': True, 'combinedPairProof': False,
                       'fullPagePillowDecode': True, 'topDownRgbaSHA256': 'b' * 64, 'frames': 1,
                       'fullVersusTiledDecodeParityStrips': 1,
                       'fixedMaskFailedFrames': 1, 'allGateFailedFrames': 1},
        'files': {filename: inputs[name]['sha256'] for filename, name in [('bindings-before.json', before_name),
            ('bindings-after.json', after_name), ('selected-block-provenance.json', selected_name),
            ('changed-native-offsets.json', changed_name), ('frame-metrics.jsonl', 'colourFrames')]}}
    proof['files']['page0.dds'] = item['newSHA256']
    proof_path = stage / (evidence + 'colour-proof.json'); t.write(proof_path, proof); bind('colourProof', proof_path)
    package = {'schema': 'troop_dds_codec_provenance/1', 'kind': 'owned-bc7-block-repair', 'source': item['source'],
        'sourceSHA256': item['oldSHA256'], 'role': 'colour', 'candidateSHA256': item['newSHA256'],
        'dimensions': {'logicalWidth': 16, 'logicalHeight': 4, 'physicalWidth': 16, 'physicalHeight': 4},
        'gateSettings': gates, 'gateSettingsSHA256': t.digest(gates), 'baselineIndexSHA256': t.sha(base / 'index.json'),
        'producerProof': 'colourProof', 'producerSource': 'colourProducer', 'codecSource': 'codec',
        'producerInputs': named, 'namedInputs': inputs, 'colour': {'recipe': recipe_name, 'bindingsBefore': before_name,
            'bindingsAfter': after_name, 'selectedProvenance': selected_name, 'changedOffsets': changed_name, 'frameReport': 'colourFrames'},
        'dependencyInputs': {**dependency_inputs, 'colourProof': dependency_inputs['producerProof']},
        'bindingInputs': {'colourProof': {role: name for role, name in named.items()}}}
    package['namedInputs'] = {**inputs, 'original': original}
    mapped = repin(package, item); t.check_codec_exception(stage, base, mapped, gates)
    for key, value in [('validateOnly', True), ('combinedPairProof', True), ('fullCorpusProof', True), ('softwareCompressedPayloadProof', False),
                       ('encodes', 1), ('portableInputsSchema', 'invented'), ('sourceCommit', '0' * 40)]:
        changed = copy.deepcopy(proof); changed[key] = value
        refused(lambda: t.check_colour_codec_proof(paths, inputs, package, changed, target, t.codec_raw_binding(target, item), item, gates),
                'role-aware colour proof')
    changed = copy.deepcopy(proof); changed['frameProof']['colourFailedFrames'] = 1
    refused(lambda: t.check_colour_codec_proof(paths, inputs, package, changed, target, t.codec_raw_binding(target, item), item, gates), 'role-aware colour proof')
    changed = copy.deepcopy(proof); changed['frameProof']['fullVersusTiledDecodeParityStrips'] = 0
    refused(lambda: t.check_colour_codec_proof(paths, inputs, package, changed, target, t.codec_raw_binding(target, item), item, gates), 'role-aware colour proof')
    changed = copy.deepcopy(proof); changed['frameProof']['fixedMaskFailedFrames'] = 0
    refused(lambda: t.check_colour_codec_proof(paths, inputs, package, changed, target, t.codec_raw_binding(target, item), item, gates), 'fixed-mask failure boundary')
    changed = copy.deepcopy(proof); changed['chosenBlockCounts']['cpu-x'] = 2
    refused(lambda: t.check_colour_codec_proof(paths, inputs, package, changed, target, t.codec_raw_binding(target, item), item, gates), 'changed native set/counts')
    wrong_role = {**item, 'role': 'white-companion'}
    refused(lambda: t.check_colour_codec_proof(paths, inputs, package, proof, target, t.codec_raw_binding(target, item), wrong_role, gates), 'role-aware colour proof')
    preserved_table = table.read_bytes()
    table.write_bytes(preserved_table.replace(b'\t16\t4\t', b'\t17\t4\t'))
    refused(lambda: t.check_colour_codec_proof(paths, inputs, package, proof, target, t.codec_raw_binding(target, item), item, gates), 'frame identities/bounds')
    table.write_bytes(preserved_table)
    table.write_bytes(preserved_table + preserved_table.splitlines(keepends=True)[1])
    refused(lambda: t.check_colour_codec_proof(paths, inputs, package, proof, target, t.codec_raw_binding(target, item), item, gates), 'frame identities/bounds')
    table.write_bytes(preserved_table)
    real_read = t.codec_read
    def mutated_special(path):
        value = real_read(path)
        if path == paths[special_name]:
            value['blocks'][0]['originalDDSByteOffset'] += 16
        return value
    with patch.object(t, 'codec_read', mutated_special):
        refused(lambda: t.check_colour_codec_proof(paths, inputs, package, proof, target, t.codec_raw_binding(target, item), item, gates), 'native orientation/offset')
    def missing_owned_member(path):
        value = real_read(path)
        if path == paths[special_name]:
            value['blocks'][1]['proof']['candidateIndex'] = 50
        return value
    with patch.object(t, 'codec_read', missing_owned_member):
        refused(lambda: t.check_colour_codec_proof(paths, inputs, package, proof, target, t.codec_raw_binding(target, item), item, gates), 'owned reviewed source member')
    wrong = put(stage, evidence + 'colour-wrong-membership.dds', target.read_bytes()[:-1] + b'\x01')
    refused(lambda: t.check_colour_codec_proof(paths, inputs, package, proof, wrong, t.codec_raw_binding(wrong, item), item, gates), 'exact reviewed member')


def installation_context_checks(out):
    """Consumer integration only; current-capture validator is a declared stub."""
    root = out / 'installation-context'; root.mkdir()
    game, stage, original, _, _, plan, _ = fixture(root, 1)
    current = root / 'explicit-current'; current.mkdir()
    protected = t.read(original / 'protected-inventory.json')
    protected['BepInEx/config/foreign.cfg'] = t.hashlib.sha256(b'Reviewed foreign update').hexdigest()
    stack = t.read(original / 'executable-stack.json')
    for relative in stack:
        put(current / 'stack', relative, (original / 'stack' / relative).read_bytes())
    log_rows = []
    for n in range(2):
        target = 'BepInEx/plugins/ByzantineIconBearer/fixture' + str(n) + '.log'
        log = put(current, 'runtime-log-evidence/' + target, b'Controlled UTF8 runtime evidence\n')
        log_rows.append({'target': target, 'copy': 'runtime-log-evidence/' + target, 'sha256': t.sha(log), 'bytes': log.stat().st_size})
    t.write(current / 'runtime-log-evidence.json', {'schema': 'troop_dds_runtime_log_evidence/1', 'records': log_rows})
    t.write(current / 'index.json', {'schema': 'troop_dds_installation_stack_baseline/1', 'complete': True,
        'originalArtBaselineIndexSHA256': plan['baselineIndexSHA256'], 'reviewedAuthorizationSHA256': 'a' * 64,
        'runtimeLogAdditions': 2, 'runtimeLogEvidenceSHA256': t.sha(current / 'runtime-log-evidence.json')})
    for name in ('capture-state.json', 'drift.json', 'reviewed-unowned-stack-delta.json',
                 'source-receipt.json', 'original-owned-identity.json'):
        t.write(current / name, {'fixtureOnly': True})
    put(current, 'journal.jsonl', b'Controlled current-context consumer fixture\n')
    t.write(current / 'protected-inventory.json', protected)
    t.write(current / 'executable-stack.json', stack)
    helper_data = b'''# Controlled validator boundary; real collector has a separate exact-source suite.
import hashlib, json
from pathlib import Path
def validate_context(original,current,expected):
    value=json.loads((current/'index.json').read_text())
    stack=json.loads((current/'executable-stack.json').read_text())
    for name,fingerprint in stack.items():
        if hashlib.sha256((current/'stack'/name).read_bytes()).hexdigest()!=fingerprint:
            raise RuntimeError('Controlled current copy differs')
    return current/'stack',stack,{'installationStackBaselineIndexSHA256':expected,
        'installationStackBaselineSchema':value['schema'],
        'originalArtBaselineIndexSHA256':value['originalArtBaselineIndexSHA256']}
'''
    helper = put(stage / 'src', t.REL + '/release/capture_stack.py', helper_data)
    plan['sourceBindings'][t.REL + '/release/capture_stack.py'] = {
        'blobSHA256': t.sha(helper), 'exportSHA256': t.sha(helper)}
    context = {'schema': 'troop_dds_installation_stack_baseline/1', 'indexSHA256': t.sha(current / 'index.json'),
               'originalArtBaselineIndexSHA256': plan['baselineIndexSHA256'], 'reviewedAuthorizationSHA256': 'a' * 64}
    plan['installationStackBaseline'] = context
    loader = t.bound_receipt(stage, plan['evidence']['loader'])
    transform = t.bound_receipt(stage, loader['transform'])
    transform['sourceHashes'][t.REL + '/release/capture_stack.py'] = t.sha(helper)
    transform['installationStackBaseline'] = {'path': str(current), 'indexSHA256': context['indexSHA256'],
                                             'schema': context['schema']}
    transform['originalArtBaseline'] = {'path': str(original), 'indexSHA256': plan['baselineIndexSHA256'],
                                      'schema': 'troop_dds_baseline/1'}
    transform_path = t.secure(stage, loader['transform']['source']); t.write(transform_path, transform)
    loader['transform']['sha256'] = t.sha(transform_path); loader['installationStackBaseline'] = context
    loader_path = t.secure(stage, plan['evidence']['loader']['source']); t.write(loader_path, loader)
    plan['evidence']['loader']['sha256'] = t.sha(loader_path)
    old_context = t.installation_context(stage, {k: v for k, v in plan.items() if k != 'installationStackBaseline'}, original)
    assert old_context[0] == original and old_context[1] != protected
    selected = t.installation_context(stage, plan, original, current, context['indexSHA256'])
    assert selected == (current, protected, stack)
    # A separate hash/read could execute substituted bytes while disk before/end
    # remained pinned. Same-length bytes ensure the SHA, not length, refuses them.
    import builtins
    probe = '_troop_dds_unreviewed_helper_probe'
    assert not hasattr(builtins, probe)
    first_line, remainder = helper_data.split(b'\n', 1)
    injected_line = ('import builtins; builtins.' + probe + '=True').encode()
    assert len(injected_line) <= len(first_line)
    substituted = injected_line.ljust(len(first_line)) + b'\n' + remainder
    assert len(substituted) == len(helper_data)
    real_read_bytes = Path.read_bytes
    def intercepted_bytes(path):
        return substituted if path == helper else real_read_bytes(path)
    with patch.object(Path, 'read_bytes', intercepted_bytes):
        refused(lambda: t.installation_context(stage, plan, original, current, context['indexSHA256']), 'committed plan export')
    assert not hasattr(builtins, probe)
    reads = []
    def second_read_substitution(path):
        if path == helper:
            reads.append(path)
            return helper_data if len(reads) == 1 else substituted
        return real_read_bytes(path)
    with patch.object(Path, 'read_bytes', second_read_substitution):
        assert t.installation_context(stage, plan, original, current, context['indexSHA256']) == selected
    assert len(reads) == 1 and not hasattr(builtins, probe)
    t.check_assets(stage, plan, original)  # art and conversion keep the original context
    refused(lambda: t.installation_context(stage, plan, original), 'Explicit installation stack')
    refused(lambda: t.installation_context(stage, plan, original, current, '0' * 64), 'Explicit installation stack')
    plain = {k: v for k, v in plan.items() if k != 'installationStackBaseline'}
    refused(lambda: t.installation_context(stage, plain, original, current, context['indexSHA256']), 'Unplanned')
    changed = copy.deepcopy(plan); changed['installationStackBaseline']['schema'] = 'troop_dds_baseline/1'
    refused(lambda: t.installation_context(stage, changed, original, current, context['indexSHA256']), 'index/schema/context')
    put(stage / 'src', t.REL + '/release/capture_stack.py', helper_data + b'\n# mutation')
    refused(lambda: t.installation_context(stage, plan, original, current, context['indexSHA256']), 'committed plan export')
    helper.write_bytes(helper_data)
    first = next(iter(stack)); saved = (current / 'stack' / first).read_bytes()
    (current / 'stack' / first).write_bytes(b'Wrong current copy')
    refused(lambda: t.installation_context(stage, plan, original, current, context['indexSHA256']), 'current copy differs')
    (current / 'stack' / first).write_bytes(saved)
    changed = copy.deepcopy(plan); changed['installationStackBaseline']['reviewedAuthorizationSHA256'] = 'f' * 64
    refused(lambda: t.installation_context(stage, changed, original, current, context['indexSHA256']), 'exact binding/source')
    log_path = current / log_rows[0]['copy']; original_log = log_path.read_bytes()
    log_path.write_bytes(b'Changed log')
    refused(lambda: t.installation_context(stage, plan, original, current, context['indexSHA256']), 'Codec bound file length differs before hashing')
    log_path.write_bytes(b'X' * len(original_log))
    refused(lambda: t.installation_context(stage, plan, original, current, context['indexSHA256']), 'Codec exact byte capture differs')
    log_path.write_bytes(original_log)
    mutated_log = helper_data.replace(b"    value=json.loads", ("    (current/'" + log_rows[0]['copy'] + "').write_bytes(b'changed')\n    value=json.loads").encode())
    helper.write_bytes(mutated_log)
    changed = copy.deepcopy(plan); changed['sourceBindings'][t.REL + '/release/capture_stack.py']['exportSHA256'] = t.sha(helper)
    refused(lambda: t.installation_context(stage, changed, original, current, context['indexSHA256']), 'exact binding/source')
    # Schema3 consumer pins exactly three additional copied byte artifacts.
    # The authorization/one-byte semantics remain the actual collector's suite;
    # this declared validator stub proves consumer snapshot/dispatch mechanics.
    helper.write_bytes(helper_data)
    log_path.write_bytes(original_log)
    put(current, 'journal.jsonl', b'Controlled current-context consumer fixture\n')
    generated = {'schema': 'troop_dds_generated_protected_evidence/1', 'configChanges': [], 'runtimeLogReplacements': []}
    for category, target, size in [('configChanges', 'BepInEx/config/LandscapeAnimals.cfg', 452),
                                    ('runtimeLogReplacements', 'BepInEx/plugins/ByzantineNaval/ByzantineNaval.log', 3920)]:
        after_name = 'generated-protected-evidence/after/' + target
        after_path = put(current, after_name, b'A' * size)
        row = {'target': target, 'bytes': size, 'afterCopy': after_name, 'afterSHA256': t.sha(after_path), 'beforeSHA256': 'd' * 64}
        if category == 'configChanges':
            row['beforeCopy'] = 'generated-protected-evidence/before/' + target
            before_path = put(current, row['beforeCopy'], b'B' * size)
            row['beforeSHA256'] = t.sha(before_path)
        else:
            row['originalBytesRetained'] = False
        generated[category].append(row)
    generated_path = current / 'generated-protected-evidence.json'; t.write(generated_path, generated)
    value = t.read(current / 'index.json'); value.update(generatedConfigChanges=1, existingRuntimeLogReplacements=1,
        generatedProtectedCopyBytes=4824, generatedProtectedEvidenceSHA256=t.sha(generated_path))
    t.write(current / 'index.json', value)
    context['indexSHA256'] = t.sha(current / 'index.json')
    transform['installationStackBaseline']['indexSHA256'] = context['indexSHA256']
    t.write(transform_path, transform); loader['transform']['sha256'] = t.sha(transform_path)
    t.write(loader_path, loader); plan['evidence']['loader']['sha256'] = t.sha(loader_path)
    assert t.installation_context(stage, plan, original, current, context['indexSHA256']) == selected
    def repin_generated(document):
        t.write(generated_path, document)
        value['generatedProtectedEvidenceSHA256'] = t.sha(generated_path); t.write(current / 'index.json', value)
        context['indexSHA256'] = t.sha(current / 'index.json')
        transform['installationStackBaseline']['indexSHA256'] = context['indexSHA256']
        t.write(transform_path, transform); loader['transform']['sha256'] = t.sha(transform_path)
        t.write(loader_path, loader); plan['evidence']['loader']['sha256'] = t.sha(loader_path)
    for key in ('beforeCopy', 'afterCopy'):
        changed_generated = copy.deepcopy(generated); changed_generated['configChanges'][0][key] = '../escape'
        repin_generated(changed_generated)
        refused(lambda: t.installation_context(stage, plan, original, current, context['indexSHA256']), 'codec relative path')
    changed_generated = copy.deepcopy(generated); changed_generated['runtimeLogReplacements'][0]['originalBytesRetained'] = True
    repin_generated(changed_generated)
    refused(lambda: t.installation_context(stage, plan, original, current, context['indexSHA256']), 'cannot be claimed')
    repin_generated(generated)
    generated_copy = current / generated['configChanges'][0]['beforeCopy']; saved_generated = generated_copy.read_bytes()
    generated_copy.write_bytes(b'Wrong original bytes')
    refused(lambda: t.installation_context(stage, plan, original, current, context['indexSHA256']), 'Codec bound file length differs before hashing')
    generated_copy.write_bytes(b'X' * len(saved_generated))
    refused(lambda: t.installation_context(stage, plan, original, current, context['indexSHA256']), 'Codec exact byte capture differs')
    generated_copy.write_bytes(saved_generated)
    mutation = ("    (current/'" + generated['runtimeLogReplacements'][0]['afterCopy'] + "').write_bytes(b'changed')\n    value=json.loads").encode()
    helper.write_bytes(helper_data.replace(b'    value=json.loads', mutation))
    changed = copy.deepcopy(plan); changed['sourceBindings'][t.REL + '/release/capture_stack.py']['exportSHA256'] = t.sha(helper)
    refused(lambda: t.installation_context(stage, changed, original, current, context['indexSHA256']), 'exact binding/source')
    (current / generated['runtimeLogReplacements'][0]['afterCopy']).write_bytes(b'A' * 3920)
    log_path.write_bytes(original_log)
    # Alter a bound companion from inside the helper; before/end detection must refuse.
    mutated = helper_data.replace(b"    value=json.loads", b"    (current/'journal.jsonl').write_bytes(b'changed')\n    value=json.loads")
    helper.write_bytes(mutated)
    changed = copy.deepcopy(plan); changed['sourceBindings'][t.REL + '/release/capture_stack.py']['exportSHA256'] = t.sha(helper)
    refused(lambda: t.installation_context(stage, changed, original, current, context['indexSHA256']), 'exact binding/source')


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
    policy_fields = ('maskPolicy', 'maskPolicySource', 'maskShaderProof')
    canonical = any(name in mapping for name in policy_fields)
    policy, binding = None, None
    if canonical:
        if not all(name in mapping for name in policy_fields) or not args.mask_shader_proof:
            raise RuntimeError('Canonical mask census requires complete policy and --mask-shader-proof')
        policy_path = t.canonical_absolute(candidate.parent.parent / 'conversion' / 'mask_policy.py')
        proof_path = t.canonical_absolute(args.mask_shader_proof)
        if any(out.is_relative_to(p) or p.is_relative_to(out) for p in (policy_path, proof_path)):
            raise RuntimeError('Fresh census output overlaps canonical policy/shader inputs')
        sources.update({str(p): t.sha(p) for p in (policy_path, proof_path)})
        policy = actual_reader(policy_path, 'committed_census_mask_policy')
        binding = policy.shader_policy(proof_path)
        if binding != {'policy': mapping['maskPolicy'], 'policySource': mapping['maskPolicySource'],
                       'shaderProof': mapping['maskShaderProof']}:
            raise RuntimeError('Census mask policy/shader differs from actual committed export and exact proof')
        policy.require_policy(binding)
    records, combinations = [], {}
    for row in rows:
        path = t.secure(art, row['target'])
        before = path.stat()
        with path.open('rb') as stream:
            header = stream.read(148)
        if len(header) != 148:
            raise RuntimeError('Truncated canonical header')
        qualified_mask = canonical and row['role'] == 'mask'
        if qualified_mask:
            policy.require_encoding(row, binding)
        elif row.get('maskEncoding') is not None:
            raise RuntimeError('Census mask encoding requires the qualified canonical mask policy')
        error = None
        try:
            old.check_dds(path, row)
        except RuntimeError as failure:
            error = str(failure)
        alpha = struct.unpack_from('<I', header, 144)[0]
        expected_error = ('Unsupported DDS format/dimension/array' if qualified_mask and alpha == 3 else None)
        if not canonical:
            expected_error = 'DDS compressed 2D flags/caps/reserved data invalid'
        if error != expected_error:
            raise RuntimeError('Original reader census control differs: ' + str(error))
        if qualified_mask:
            new.check_dds(path, row, canonical_mask=True)
        else:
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
            'mappedPayloadFileSHA256NotRecomputed': row['newSHA256'], 'originalRED': error,
            'originalPASS': error is None, 'canonicalMaskQualified': qualified_mask,
            'alphaMode': alpha, 'correctedGREEN': True})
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
        'originalREDCount': sum(r['originalRED'] is not None for r in records),
        'originalPASSCount': sum(r['originalPASS'] for r in records),
        'correctedGREENCount': 983, 'inputSources': sources,
        'controlMode': 'canonical-mask-opaque3' if canonical else 'legacy-unused-depth',
        'canonicalMaskPolicy': binding,
        'mapSHA256Before': args.map_sha, 'mapSHA256After': t.sha(mapping_path),
        'mapAndFileStatStable': True, 'headerBytesBeforeAfterStable': True,
        'mappingComplete': mapping.get('complete'), 'combinations': combinations, 'records': records,
        'boundaries': ['Actual old and corrected release readers; no rewritten validator',
            'Only148-byte headers and file stats read; mapped full DDS payload SHA256 values are not independently recomputed',
            'No loader, Pfim, Unity, GPU, native ABI or game execution; no canonical artifact mutation'], 'realGameWrites': False}
    t.write(out / 'header-census.json', report)
    print('PASS:983 canonical headers; originalPASS=' + str(report['originalPASSCount'])
          + ', originalRED=' + str(report['originalREDCount']) + ', correctedGREEN=983; header/stat-only boundary')



def adapter_portable_path_checks(args):
    """Focused real loader consumer branch, actual text sources/receipt; no art/native calls."""
    names = ('adapter_receipt', 'adapter_receipt_sha', 'adapter_source_export',
             'adapter_source_export_receipt', 'adapter_source_export_receipt_sha', 'original_reader')
    if any(not getattr(args, name) for name in names):
        raise RuntimeError('Focused adapter paths require exact actual receipt/export/original-reader arguments')
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    receipt_path = Path(args.adapter_receipt).resolve(strict=True)
    export_path = Path(args.adapter_source_export_receipt).resolve(strict=True)
    export_root = Path(args.adapter_source_export).resolve(strict=True)
    original_path = Path(args.original_reader).resolve(strict=True)
    assert t.sha(receipt_path) == args.adapter_receipt_sha
    assert t.sha(export_path) == args.adapter_source_export_receipt_sha
    actual_bytes = receipt_path.read_bytes()
    actual = json.loads(actual_bytes)
    export = t.read(export_path)
    assert export['schema'] == 'troop_dds_committed_source_export/1'
    prefix = t.REL + '/loader/'
    sources = {key: value for key, value in export['sourceBindings'].items() if key.startswith(prefix)}
    assert len(sources) == len(actual['inputs']) == 33
    # Include the two old mistaken positional targets to make the original failure exact.
    extra = ('runtime/startup-art-20261012/DeferredArt.cs', 'runtime/startup-hash-20261012/FastHash.cs',
             'tools/art_coverage/evidence/ByzantineUnits-178aedb3.decompiled.excerpt.cs',
             'docs/issues/vanguard-legacy-art-20261012/EVIDENCE.md')
    sources.update({key: export['sourceBindings'][key] for key in extra})
    input_paths = {str(export_root / key): value for key, value in sources.items()}
    input_paths.update({str(receipt_path): args.adapter_receipt_sha,
                        str(export_path): args.adapter_source_export_receipt_sha,
                        str(original_path): t.sha(original_path), str(Path(t.__file__).resolve()): t.sha(Path(t.__file__)),
                        str(Path(__file__).resolve()): t.sha(Path(__file__))})
    before = {path: (Path(path).stat().st_size, Path(path).stat().st_mtime_ns, t.sha(Path(path))) for path in input_paths}
    assert all(row[2] == input_paths[path] for path, row in before.items())
    stage = out / 'stage'
    for key, fingerprint in sources.items():
        copy_path = put(stage / 'src', key, (export_root / key).read_bytes())
        assert t.sha(copy_path) == fingerprint
    original_spec = importlib.util.spec_from_file_location('adapter_paths_original_transaction', original_path)
    original = importlib.util.module_from_spec(original_spec)
    original_spec.loader.exec_module(original)
    target = 'BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll'
    row = {'target': target, 'before': '1' * 64, 'after': '2' * 64, 'version': 'adapter-path-fixture'}
    plan = {'sourceCommit': export['sourceCommit'], 'baselineIndexSHA256': 'a' * 64,
            'conversionMapping': {'sha256': 'b' * 64}, 'operationsSHA256': 'c' * 64,
            'sourceBindings': {key: {'exportSHA256': value, 'blobSHA256': value} for key, value in sources.items()},
            'evidence': {}}
    def evidence(name, value):
        path = 'evidence/' + name + '.json'
        t.write(stage / path, value)
        return {'source': path, 'sha256': t.sha(stage / path)}
    scope = evidence('scope', {'schema': 'troop_dds_transform_scope/1', 'result': 'PASS',
        'beforeSHA256': row['before'], 'afterSHA256': row['after'], 'helperSHA256': 'd' * 64,
        'recipeSHA256': 'e' * 64, 'AssetContractSHA256': plan['conversionMapping']['sha256'],
        'AfterVersion': row['version'], 'originalTokensLayoutsApiMetadataResourcesReferencesPreserved': True,
        'originalStaticInitializersAndNativeHooksPreserved': True, 'exactInjectedAndReusedSourceVerified': True})
    required = {key for key in sources if key.startswith(prefix) and Path(key).parent.as_posix() == prefix[:-1]
                and Path(key).suffix == '.cs'}
    required.add('runtime/startup-hash-20261012/FastHash.cs')
    transform = evidence('transform', {'schema': 'troop_dds_transform_release/1', 'mode': 'build', 'deployable': True,
        'baselineIndexSHA256': plan['baselineIndexSHA256'], 'assetContractSHA256': plan['conversionMapping']['sha256'],
        'sourceHashes': {key: sources[key] for key in required}, 'providers': [{'target': target,
          'beforeSHA256': row['before'], 'afterSHA256': row['after'], 'scopeSHA256': scope['sha256'],
          'helperSHA256': 'd' * 64, 'recipeSHA256': 'e' * 64}]})
    aggregate = {'schema': 'troop_dds_loader_release_evidence/1', 'sourceCommit': plan['sourceCommit'],
        'baselineIndexSHA256': plan['baselineIndexSHA256'], 'conversionMappingSHA256': plan['conversionMapping']['sha256'],
        'operationsSHA256': plan['operationsSHA256'], 'liveAcceptance': 'PENDING', 'nativeGameExecution': False,
        'transform': transform, 'scopes': [dict(scope, target=target)], 'entrypoints': {}, 'corpus': {},
        'claims': {'exactTransformScopes': True, 'loaderAdapterChecks': True,
                   'productionFiveProviderEntryPoints': True, 'completeMetadataCorpus': True}}
    checks = []
    def exercise(consumer, label, value, refusal=None):
        # The immutable actual receipt is copied byte-for-byte; mutations are separately named fixture metadata.
        adapter_path = put(stage, 'evidence/' + label + '-adapter.json',
                           value if isinstance(value, bytes) else (json.dumps(value, sort_keys=True) + '\n').encode())
        local = copy.deepcopy(aggregate)
        local['adapter'] = {'source': adapter_path.relative_to(stage).as_posix(), 'sha256': t.sha(adapter_path)}
        plan['evidence']['loader'] = evidence(label + '-aggregate', local)
        with patch.object(consumer, 'check_entrypoint_evidence') as entry, patch.object(consumer, 'check_corpus_evidence') as corpus:
            action = lambda: consumer.check_loader_evidence(stage, plan, {target: row},
                         {'BepInEx/plugins/000shcdese/SHCDESE.dll': actual['stack']['se_sha256']}, out / 'unused-baseline', {})
            if refusal:
                refused(action, refusal)
                entry.assert_not_called(); corpus.assert_not_called()
            else:
                action()
                entry.assert_called_once(); corpus.assert_called_once()
        checks.append({'name': label, 'expected': 'REFUSE' if refusal else 'ACCEPT', 'passed': True})
    slash = copy.deepcopy(actual)
    slash['inputs'] = {key.replace('\\', '/'): value for key, value in actual['inputs'].items()}
    exercise(original, 'original-actual-windows-33', actual_bytes, 'Complete loader adapter input hash set differs')
    exercise(original, 'original-canonical-33-positional-bug', slash, 'External loader fixture source differs')
    exercise(t, 'candidate-actual-windows-33', actual_bytes)
    exercise(t, 'candidate-canonical-33', slash)
    key = next(key for key in actual['inputs'] if '\\' in key)
    bad = copy.deepcopy(actual); bad['inputs'][key.replace('\\', '/')] = bad['inputs'][key]
    exercise(t, 'candidate-slash-collision', bad, 'normalization collision')
    bad = copy.deepcopy(actual); bad['inputs'][key.swapcase()] = bad['inputs'].pop(key)
    exercise(t, 'candidate-case-change', bad, 'Complete loader adapter input hash set differs')
    bad = copy.deepcopy(actual); bad['inputs'].pop(key)
    exercise(t, 'candidate-missing-key', bad, 'Complete loader adapter input hash set differs')
    bad = copy.deepcopy(actual); bad['inputs']['../' + key] = bad['inputs'].pop(key)
    exercise(t, 'candidate-traversal-key', bad, 'Complete loader adapter input hash set differs')
    bad = copy.deepcopy(actual); bad['inputs'][key] = '0' * 64
    exercise(t, 'candidate-source-bad-hash', bad, 'Loader adapter source differs')
    for field in ('deferred_art_source_sha256', 'fast_hash_source_sha256'):
        bad = copy.deepcopy(actual); bad[field] = '0' * 64
        exercise(t, 'candidate-' + field + '-bad-hash', bad, 'External loader fixture source differs')
    after = {path: (Path(path).stat().st_size, Path(path).stat().st_mtime_ns, t.sha(Path(path))) for path in input_paths}
    assert before == after and receipt_path.read_bytes() == actual_bytes
    t.write(out / 'adapter-path-tests.json', {'schema': 'troop_dds_adapter_portable_consumer_checks/1',
        'result': 'PASS', 'checks': checks, 'sourceInputCount': len(sources), 'inputsBefore': before, 'inputsAfter': after,
        'rawActualReceiptSHA256': args.adapter_receipt_sha, 'rawActualReceiptUnchanged': True,
        'realConsumerBranch': 'check_loader_evidence', 'algorithmMirroredByFixture': False,
        'downstreamStubs': ['check_entrypoint_evidence', 'check_corpus_evidence'],
        'boundary': 'Real complete adapter consumer branch and actual source hashes; metadata-only surrounding loader evidence is synthetic. No native/full-release/ABI/game acceptance.',
        'artPayloadReads': 0, 'nativePayloadReads': 0, 'compilerOrNativeChildProcesses': 0, 'realGameWrites': False})
    print('PASS:11 focused real adapter-consumer cases; actual Windows33 receipt/source hashes; no art/native/game')


def proof_composition_checks(output, original_reader=None):
    """Real admission/dispatch and tiny-file guards; proof readers are named stubs."""
    out = Path(output).resolve()
    out.mkdir(parents=True, exist_ok=False)
    game, stage, base, rows, protected, plan, mapping = fixture(out, 1)
    cache_item = mapping['files'][0]
    cache_item['role'] = 'colour'
    cache_item['colourCache'] = {'sourceSHA256': cache_item['oldSHA256'], 'proofSHA256': 'c' * 64}
    native_item = copy.deepcopy(cache_item)
    native_item.pop('colourCache')
    native_item.update(source=cache_item['source'].replace('page0.png', 'page1.png'),
                       target=cache_item['target'].replace('page0.dds', 'page1.dds'), role='white-companion')
    # These bytes exercise hashes/headers, never compression or image fidelity.
    native_png = png() + b'Nondeployable native composition fixture'
    put(game, native_item['source'], native_png)
    put(base / 'art', native_item['source'], native_png)
    put(stage / 'bundle', native_item['target'], dds()[:-1] + b'\1')
    native_item.update(oldSHA256=t.sha(base / 'art' / native_item['source']),
                       newSHA256=t.sha(stage / 'bundle' / native_item['target']))
    native_item['corpusRepair'] = {'proof': 'jobs/' + native_item['oldSHA256'] + '/receipt.json',
        'proofSHA256': 'd' * 64, 'sourceSHA256': native_item['oldSHA256']}
    mapping['files'].append(native_item)
    art = t.read(base / 'art-inventory.json')
    art[native_item['source']] = {'sha256': native_item['oldSHA256'], 'bytes': len(native_png), 'width': 4, 'height': 4}
    t.write(base / 'art-inventory.json', art)
    protected[native_item['source']] = native_item['oldSHA256']
    t.write(base / 'protected-inventory.json', protected)
    index = t.read(base / 'index.json')
    index.update(artInventorySHA256=t.sha(base / 'art-inventory.json'),
                 protectedInventorySHA256=t.sha(base / 'protected-inventory.json'))
    t.write(base / 'index.json', index)
    plan['baselineIndexSHA256'] = t.sha(base / 'index.json')
    census = t.read(stage / 'src' / t.REL / 'design/ASSET_CENSUS.json')
    census.update(baselineIndexSha256=plan['baselineIndexSHA256'], assets=[
        {'path': item['source'], 'role': item['role'], 'sha256': item['oldSHA256'], 'fractionalAlphaPixels': 1}
        for item in mapping['files']])
    t.write(stage / 'src' / t.REL / 'design/ASSET_CENSUS.json', census)
    registry = t.read(stage / 'src' / t.REL / 'design/MANIFEST_REGISTRY_AUDIT.json')
    registry['baselineIndexSha256'] = plan['baselineIndexSHA256']
    t.write(stage / 'src' / t.REL / 'design/MANIFEST_REGISTRY_AUDIT.json', registry)
    for field, relative in (('colourCache', 'evidence/codec/cache/index.json'),
                            ('corpusNative', 'evidence/codec/native/index.json')):
        path = put(stage, relative, ('Named nondeployable ' + field + ' reader boundary').encode())
        plan['evidence'][field] = {'source': relative, 'sha256': t.sha(path), 'bytes': path.stat().st_size}
    mapping['colourCache'] = plan['evidence']['colourCache']
    t.write(stage / 'mapping.json', mapping)
    plan['conversionMapping']['sha256'] = t.sha(stage / 'mapping.json')
    plan['evidence']['conversion'] = copy.deepcopy(plan['conversionMapping'])
    rows += [{'kind': 'archive', 'target': native_item['source'], 'before': native_item['oldSHA256'], 'after': None, 'source': None},
             {'kind': 'add', 'target': native_item['target'], 'before': None, 'after': native_item['newSHA256'], 'source': native_item['target']}]
    plan['operations'] = sorted(rows, key=lambda row: row['target'])
    plan['operationsSHA256'] = t.digest(plan['operations'])
    for name in ('colour_cache.py', 'corpus_native_guard.py'):
        relative = t.REL + '/release/' + name
        path = put(stage / 'src', relative, b'Named proof-reader stub; never executed')
        plan['sourceBindings'][relative] = {'blobSHA256': t.sha(path), 'exportSHA256': t.sha(path)}
    measurement = t.read(stage / plan['evidence']['measurement']['source'])
    measurement['totals'].update(baseline_index_sha256=plan['baselineIndexSHA256'],
        mapping_sha256=plan['conversionMapping']['sha256'], files=2,
        source_png_disk_bytes=sum(art[item['source']]['bytes'] for item in mapping['files']),
        candidate_dds_disk_bytes=328, compressed_base_level_bytes_if_all_mapped_pages_loaded=32)
    t.write(stage / plan['evidence']['measurement']['source'], measurement)
    plan['evidence']['measurement']['sha256'] = t.sha(stage / plan['evidence']['measurement']['source'])
    proof = t.read(stage / plan['evidence']['measurementProof']['source'])
    proof.update(mappingSHA256=plan['conversionMapping']['sha256'],
        measurementSHA256=plan['evidence']['measurement']['sha256'], files=[
            {'source': item['source'], 'target': item['target'], 'original': item['oldSHA256'], 'candidate': item['newSHA256']}
            for item in mapping['files']])
    t.write(stage / plan['evidence']['measurementProof']['source'], proof)
    plan['evidence']['measurementProof'].update(sha256=t.sha(stage / plan['evidence']['measurementProof']['source']),
        bytes=(stage / plan['evidence']['measurementProof']['source']).stat().st_size)
    calls, checks, reader_entries, metadata_calls = [], [], [], []
    failure = None

    class CacheBoundary:
        def verify(self, actual_stage, actual_base, actual_mapping, binding):
            calls.append('cache.verify')
            assert (actual_stage, actual_base, actual_mapping, binding) == (stage, base, mapping, plan['evidence']['colourCache'])
            if failure == 'cache.verify': raise RuntimeError('Named cache reader failure')
            return {cache_item['oldSHA256']: {'fixtureOnly': True}}

        def collect(self, actual_stage, binding, actual_mapping):
            calls.append('cache.collect')
            assert (actual_stage, binding, actual_mapping) == (stage, plan['evidence']['colourCache'], mapping)
            return {binding['source']: {'path': stage / binding['source'], 'sha256': binding['sha256']}}

    class NativeBoundary:
        def aggregate(self, actual_stage, binding, actual_mapping, mapping_sha):
            calls.append('native.aggregate')
            assert (actual_stage, binding, actual_mapping, mapping_sha) == (stage, plan['evidence']['corpusNative'], mapping, plan['conversionMapping']['sha256'])
            if failure == 'native.aggregate': raise RuntimeError('Named native aggregate failure')
            return {native_item['oldSHA256']: {'item': native_item, 'binding': binding}}, {binding['source']}

        def verify_package(self, actual_stage, actual_base, item, gates, binding):
            calls.append('native.verify_package')
            assert (actual_stage, actual_base, item, gates, binding) == (stage, base, native_item, mapping['gateSettings'], plan['evidence']['corpusNative'])
            if failure == 'native.verify_package': raise RuntimeError('Named native package failure')
            return {'fixtureOnly': True}

    @contextlib.contextmanager
    def cache_reader(path, expected):
        reader_entries.append('cache')
        assert expected == t.sha(path)
        yield CacheBoundary()

    @contextlib.contextmanager
    def native_reader(path, expected):
        reader_entries.append('native')
        assert expected == t.sha(path)
        yield NativeBoundary()

    def exercise(module, actual_plan=plan, metadata_failure=None):
        def receipt_boundary(name):
            def verify(*args):
                metadata_calls.append(name)
                if metadata_failure == name:
                    raise RuntimeError('Named metadata failure: ' + name)
                if (metadata_failure == 'late_check_conversion_reports' and name == 'check_conversion_reports'
                        and metadata_calls.count(name) == 2):
                    raise RuntimeError('Named second conversion-report failure')
            return verify

        def measurement_boundary(*args):
            metadata_calls.append('check_same_host_measurement')
            if metadata_failure == 'check_same_host_measurement':
                raise RuntimeError('Named metadata failure: check_same_host_measurement')
            return fixture_same_host_measurement(*args)

        with contextlib.ExitStack() as boundaries:
            boundaries.enter_context(patch.object(module, 'colour_cache_reader', cache_reader))
            boundaries.enter_context(patch.object(module, 'corpus_native_reader', native_reader))
            # Orthogonal receipt suites stay in the full transaction tests.
            for name in ('check_conversion_reports', 'check_mask_channels', 'check_loader_evidence'):
                boundaries.enter_context(patch.object(module, name, receipt_boundary(name)))
            boundaries.enter_context(patch.object(module, 'check_same_host_measurement', measurement_boundary))
            return module.check_assets(stage, actual_plan, base)

    if original_reader:
        original_path = Path(original_reader).resolve(strict=True)
        original_sha = t.sha(original_path)
        original_spec = importlib.util.spec_from_file_location('proof_composition_original', original_path)
        original = importlib.util.module_from_spec(original_spec)
        original_spec.loader.exec_module(original)
        refused(lambda: exercise(original), 'Direct colour cache cannot inherit old corpus/continuation acceptance')
        assert calls == [] and t.sha(original_path) == original_sha
        checks.append('Actual old check_assets rejects disjoint cache/native before either reader: expected RED')
    exercise(t)
    assert calls == ['cache.verify', 'cache.collect', 'native.aggregate', 'native.verify_package']
    checks.append('Actual check_assets invokes both independent proof readers and only native row package dispatch: GREEN')
    assert reader_entries == ['cache', 'native']
    assert metadata_calls == ['check_conversion_reports', 'check_conversion_reports',
                              'check_mask_channels', 'check_loader_evidence', 'check_same_host_measurement']
    checks.append('Conversion reports checked both before proof readers and at original late metadata gate')
    for name in ('check_conversion_reports', 'check_mask_channels', 'check_loader_evidence', 'check_same_host_measurement'):
        calls.clear(); reader_entries.clear(); metadata_calls.clear()
        refused(lambda: exercise(t, metadata_failure=name), 'Named metadata failure: ' + name)
        if name == 'check_conversion_reports':
            assert calls == [] and reader_entries == [] and metadata_calls == [name]
            checks.append('Early conversion-report failure precedes both proof reader entries')
        else:
            assert calls == ['cache.verify', 'cache.collect', 'native.aggregate', 'native.verify_package']
            assert reader_entries == ['cache', 'native'] and metadata_calls.count('check_conversion_reports') == 2
            checks.append('Original late metadata failure follows proof readers: ' + name)
    calls.clear(); reader_entries.clear(); metadata_calls.clear()
    refused(lambda: exercise(t, metadata_failure='late_check_conversion_reports'), 'Named second conversion-report failure')
    assert calls == ['cache.verify', 'cache.collect', 'native.aggregate', 'native.verify_package']
    assert reader_entries == ['cache', 'native'] and metadata_calls == ['check_conversion_reports', 'check_conversion_reports']
    checks.append('Second conversion-report refusal propagates after one proof-reader pass; no successful return')
    calls.clear(); reader_entries.clear(); metadata_calls.clear()
    bad = copy.deepcopy(plan); bad['evidence'].pop('corpusNative')
    refused(lambda: exercise(t, bad), 'explicit release index before cache replay')
    assert calls == []
    checks.append('Missing native index refused before either proof reader executes')
    for key in ('source', 'target', 'oldSHA256'):
        bad = copy.deepcopy(mapping)
        bad['files'][1][key] = bad['files'][0][key].swapcase()
        refused(lambda: t.check_proof_composition(bad, plan['evidence']['corpusNative'], None, mapping['colourCache']), 'overlap in ' + key)
        checks.append('Case-insensitive cross-partition ' + key + ' overlap refused')
    for row_number, key in ((0, 'corpusRepair'), (1, 'colourCache')):
        for value in (None, {'fixtureOnly': True}):
            bad = copy.deepcopy(mapping); bad['files'][row_number][key] = value
            refused(lambda: t.check_proof_composition(bad, plan['evidence']['corpusNative'], None, mapping['colourCache']), 'both colour-cache and native-repair')
            checks.append('Dual proof key ' + key + ' including null refused')
    for row_number in (0, 1):
        for value in (None, {'fixtureOnly': True}):
            bad = copy.deepcopy(mapping); bad['files'][row_number]['codecException'] = value
            refused(lambda: t.check_proof_composition(bad, plan['evidence']['corpusNative'], None, mapping['colourCache']), 'second codec proof class')
            checks.append('Cache/native row codec proof key including null refused')
    native_only = {'files': [copy.deepcopy(native_item)]}
    cache_only = {'files': [copy.deepcopy(cache_item)], 'colourCache': mapping['colourCache']}
    for actual_mapping, native_binding, cache_binding in ((mapping, plan['evidence']['corpusNative'], mapping['colourCache']),
            (cache_only, None, mapping['colourCache']), (native_only, plan['evidence']['corpusNative'], None)):
        refused(lambda: t.check_proof_composition(actual_mapping, native_binding, {'fixtureOnly': True}, cache_binding), 'mutually exclusive')
        checks.append('Continuation combination refused')
    t.check_proof_composition(cache_only, None, None, mapping['colourCache'])
    t.check_proof_composition(native_only, plan['evidence']['corpusNative'], None, None)
    t.check_proof_composition(native_only, None, {'fixtureOnly': True}, None)
    checks.append('Existing cache-only, ordinary-native-only and typed-continuation-only partitions retained')
    refused(lambda: t.check_proof_composition(cache_only, plan['evidence']['corpusNative'], None, mapping['colourCache']),
            'requires native-repair rows before cache replay')
    checks.append('Unexpected native index without repaired rows refused before replay')
    for bad_binding in (None, dict(plan['evidence']['colourCache'], sha256='f' * 64)):
        bad = copy.deepcopy(plan)
        if bad_binding is None: bad['evidence'].pop('colourCache')
        else: bad['evidence']['colourCache'] = bad_binding
        refused(lambda: exercise(t, bad), 'exact independently replayed index binding')
        checks.append('Missing or mismatched exact cache index refused')
    for name, marker in (('colour_cache.py', 'exact committed adapter source'), ('corpus_native_guard.py', 'committed generic consumer source')):
        bad = copy.deepcopy(plan); bad['sourceBindings'].pop(t.REL + '/release/' + name)
        refused(lambda: exercise(t, bad), marker)
        checks.append('Missing committed proof-reader source refused: ' + name)
    for failure, marker in (('cache.verify', 'Named cache reader failure'),
                            ('native.aggregate', 'Named native aggregate failure'),
                            ('native.verify_package', 'Named native package failure')):
        refused(lambda: exercise(t), marker)
        checks.append('Independent reader failure propagates: ' + failure)
    failure = None
    put(stage, 'evidence/codec/undeclared.bin', b'Nondeployable extra proof file')
    refused(lambda: exercise(t), 'Codec evidence contains undeclared/missing files')
    checks.append('Real codec evidence union rejects undeclared file')
    report = {'schema': 'troop_dds_transaction_tests/1', 'result': 'PASS', 'fixtureCases': 1,
        'groups': checks, 'inputs': {name: t.sha(Path(__file__).with_name(name)) for name in
            ('transaction.py', 'build_plan.py', 'test_transaction.py')},
        'boundaries': ['Cache/native proof readers and orthogonal receipt consumers are explicitly named stubs',
            'Actual partition, per-row dispatch, mapping/operations, tiny-file hashes, DDS headers and codec-file membership run',
            'No real cache49/native4 proof, compression quality, worker, game, native or installation acceptance'],
        'realMeasurementAccepted': False, 'realArtApproval': False, 'nativeOrRenderAccepted': False, 'realGameWrites': False}
    t.write(out / 'tests.json', report)
    return report


def captured_pair_registry_checks(stage, base, plan, mapping):
    """Real captured pair subset; remaining tiny scope is explicitly fixture-only.

    Original registry f0f6b150/21408 has111 rows. This verbatim first row and
    quality JSONL record are frozen test data, not a new release-quality proof.
    No original PNG/DDS is copied, opened or decoded by these focused cases.
    """
    heraldry = 'BepInEx/plugins/ByzantineTeamHeraldry/'
    fields = ['90c601273e7aa3c662b311fd1257dcd398953687318acce72cc6251a56c3db24', 'Hoplite__chi_rho__black__alert_private_white.png', '75870676549a7cd07b8c4c2e826dea54c50cd7c9c201dc0a41ad40c2625dea3a', '400', '172']
    normal = 'BepInEx/plugins/ByzantineTeamHeraldry/Hoplite__chi_rho__black__alert_private.png'
    white = heraldry + fields[1]
    normal_art, white_art = {'sha256': '90c601273e7aa3c662b311fd1257dcd398953687318acce72cc6251a56c3db24', 'bytes': 64672, 'width': 400, 'height': 172, 'bitDepth': 8, 'colorType': 6}, {'sha256': '75870676549a7cd07b8c4c2e826dea54c50cd7c9c201dc0a41ad40c2625dea3a', 'bytes': 63716, 'width': 400, 'height': 172, 'bitDepth': 8, 'colorType': 6}
    captured_report = zlib.decompress(bytes.fromhex(
        '78daed5ddb6edb48127d5f60ff81d0b357e9eeea6be66926338bd9a735e6b2fbb018081d89b689a1480d2525f606fef7ada6'
        '2c918a6e344d0ec4450508e048e9d35554f19c6eb14ff9cb282f92fb24f3e9b7e9e2c17f9fdcddc5459c4de3d1fb2fa3a59f'
        '2fd278397aafad65ec6634f7f8321be34f0be75e7e9afbc7f2a7e79bd12c9ee6b378f60a202638682d8ce34c2b6bb8394006'
        '5d42fbd92c5925398679eb93a263f0855f2ee3d9e8fdaa58c737a3cf0fc92afe7be1e701f23f5f463ea4b3378f61a29a062c'
        '33da09219c91c618f13289dd4d22a09c649a7f8a0b7f1f7f1fa72bff93c764364132c3ad96d681734e580eea66942ffc1feb'
        'f836798cd3e50f852f6343b4691afb62f3ea4f3ec157bffd88985a966fcefd6a555e8d8fa99ffebe17aed34abe842bc68c2b'
        'ed9cd520012cd897687915aedc845b5e85d33061acb28e3b2e411bbdc37163218c32000e2f8602570355d231ce0530a9ad51'
        'cfcfe1ade5efff4a96c9c734fe779cdc3fac42a25f46453cfb25f6f35f926cb5170070eb2ed6e07d11c7d987877cf1faa11f'
        'd375fcfa5187e5d160d84bf2b7799a4c9f7e9e3ec4738418ad8a3c5f4c66b3e524c3faf8144f56781926e13f4e8afb777cb4'
        '19f46b56c47ef6e1c1671956c2f789bfcff2e52a99fe334b9fb06037696ce3faed66b48c3fe11559aff2bbbbf2cefc70fb6b'
        '0817c3786351873fca08c1a47298101b0bd53522740ed87988b273c0ce43ec143050d97ae53ffba7aaf47e9ee60b841b6169'
        '45cb073f8b8b28fe631d382ebb8990f656f163597afc9b28cba32cfe1c65eb795c24539f460fbe9845f77e154779116dea3e'
        'f2d369bc58f9c0ef37a392196e7d1a23c17dd8ccfc219f2ff22512d47e2d171bfe386440810a50e5ec84c47c9c505a29d06a'
        '4b5d622c01198d492b81830b6f9c27c43a2a1f33270c6a8cb6815fa5862dac1c1b60e1d25921902c95daa344ebf05d0bd269'
        'fe5ca3a001a790173ebb1f7a124f719ae69f079ec4625d20f6e0ef8897d0079c431a182cfa3fb8b7cbc5d5a073a8ad53482d'
        '482d482d482d482d482dcea9059058905890589058905890585c140bda5a905a905a905a905a905a5c540b49624162416241'
        '624162416271512c686b416a416a416a416a416a71512d482c482c482c482c482c482cce8ac5f3fe09db70eafeb6c81f9f6a'
        'fa5159009436959300c01965316a2ead3eed24383856df0aa562d1b7e15444f6369c8a4bde7a750eec1a6d60f6efa8b761ed'
        '8afa2d30a5ada6aca8ede1f097028b3e798c7219dd15f93c9ae6f379822fceb627bf67c97291faa778f6b7699ee6eb225a94'
        '16896fa215d665749717f375eaa36419f92ccaefeed2248ba34528d79b28cb575b94ed19f4c778ba0e87d04737a33b9fa4eb'
        'a2b4f4fcf6b5e3e7ce4f93ec1e6fd3e79ba3761fadaa1b593265ad006595e24c0447cc267d5e9d9867e7fd3eda58ee54f0e0'
        '48d0ccf2cefd3e9c71cd771f9710c83dce2929046880eae3729807b20e43a63020e54bf44a8f41092741227ff0e0163aca43'
        'fb736850dc22d308a18c764c566e20693473802184c985dd5688ac3c30af310001c8b606a026430f0d404d461d31005d1e76'
        '8d06a026658e4a56fe61a836286656d68afea21fa8f309a06ffcbe13907de3f79d409ff87fbad3a88946f0131a6195a83247'
        'd6535a6b2e0c66625d6db9d7d0148a17cc22c54a708187b9ea432394addc9c8ce3125271631c377227e966acb806ad9db29a'
        '5bae659dbe4fa8420dd57229f1afd3988ae350898211d238fc9c81636edcbc5914747b51d0ad4441b713053d40516854d7fc'
        'd42dddc425dafd0cd0fb04bda7207b9fa0f7147a9de02ab5419cd00666abe5a014983c2e92b5e4d668b135dcba31c72dbcc0'
        'd7545385e0bcbc48b810b7aa74ee762e11001599e346c06894002d0c334a54648e511b291458a904df7dd1a0421f00cc5431'
        '173e6aa14ee8457d0a1d56090c5541027ed2b06dd720f01dc371d3a4c0b9f22a6d27710793b4910fc75acb4783a147e4a3c1'
        'a863f27171d8553615685cfa0cabfff5e2d1353ef40cdf73f8b267f89ec3ef11fe2a05031a08066883fb280746584c50087d'
        'd0a201c48506334c3ac31858630090a4bb6f3063b5dc7d278d2a6170cd2f9460cab91d8b975f38e10ec36d9bc0984b9b891a'
        '2aca0fee50c2d72aa07057a9dc7633292a066cbb7d10b275539926430ff9bfc9a823fc7f79d8b5f37f834a7e59ff59bc9f71'
        '3b8a032e927e6b50e803b38f40651f987d04da35e6303bcd88da3ec7726318ae9951853887ea7b7118233902b38ea39a4975'
        '910af7519d514a49a44119042f3c40d83ef5538e23c70a90e1c902a8af98f1dcf3d6eb8dfafcf189eb8dfbfc8989eb8dfbfc'
        '21896baeee33e722ae37eccb4721ae37f6b3a71fae35ec661d6088c589c589c589c589c5af98c581489c489c489c489c487c'
        'c0244e4b7162716271627162f101b3b8241227122712271227121f3089d3529c589c589c589c587cc02c4e244e244e244e24'
        '4e243e50127f55470e234d75f4da0a0b82098d7369616b367cb61ff8619f885630c77a72b4023ad694a315d0b1ae1c2dafd0'
        'c121f75638a7fa72b4023bd298a305ce103b73c8e34609cbb8ae9d3186b29105378eabb2a1c58b4364e7b9b6e77c127df8e7'
        '78ad6b8a443210c8059a71cbf4f600b4a8fa86a8d3aeea3a50b0d939612c805266e7aafe1aa7851142b2d6468826430f8d10'
        '4d461d31425c1e7685468826956a4f995fed65235ce7f8d0337ccfe1cb9ee17b0ebf47f8ab34c2a913fc2e6bbfcf3d744863'
        '0ed98f3b2b8c30553f911dc1cbf3463850c059b876e1126a1bfa3174ed8473b6626ac02bce5870b3082e75e558935a5be570'
        'c9a998b4162a37f3091f5c1dd322a4e28e59e970992a2a8b34a271167eafbbb0b806ad63b6f1c4edba78bcde13d760e8114f'
        '5c8351c73c7117875da31434286a77ea6e969bbb192b00eb183f6d382a06ddcf00bd4fd07b0ab2f7097a4fa1d709ae5218f4'
        '0987b474d59d8ffb72a642e64c1bee9c39d2924ffdc92b7fa12aca1660c1e2de0c429b4f556dcbec18293bbc2224beeaf4d6'
        '08a94f6e03eaa81a17ffd268547415b607b5cd9ed328f59ae1065086a9b7b0662c4de8326a7031a1cbbe7e6d9a656c3a94b6'
        '6a96d160e89166190d461d6b967171d8359aa59b14f5c9ee699b123f344b77020a7d60f611a8ec03b38f40bbc61ca4595a48'
        '57358e6022b446d5e0246a98a89a19c389b44f12e53e2c5e478d6b625c1a0b08dfef6e61d518ac639a853ec9521b63be224a'
        '157adf2923c585275383c9e1ec73aac16471f6a9d560b238fb0c6b4077c5e9275a8349e2e2f3adc16472ee69d740926864ce'
        '26d520d520d520d520d520d5a854034834483448344834483448341a8b066d35483548354835483548351aab8624d120d120'
        'd120d120d120d1682c1ab4d520d520d520d520d520d568ac1a241a241a241a241a241a241a8d44e335cd0338634e553e0583'
        'f9e0ec42391d306bbfb82dfc53301e9a2338fe55520767f63b413dd25aa013dc239d063ac13dd278a0a3ab7b682ee900f644'
        '5b824eb00fbb1474003bc4a605e619dfca700e9f62bcdfc58b7f643f3cbe5ba4ebfb245bbefbeee9bf3ec330e2e0b4f9312e'
        '7c3a2b9edefd982f522489c964fa904c8a877c32292b6032c16c8bd56451249ffc2a1e2f107fc7279d424f4ad07282e7bffe'
        'e57f3a2d7734'))
    assert len(captured_report) == 47646
    pair_path = 'evidence/conversion/captured-pair.jsonl'
    put(stage, pair_path, captured_report)
    assert t.sha(stage / pair_path) == '4a53cd7b41da107aec6bb44a41516c9d6fae65c006695e3c65d0fa44a8ca9bc9'
    decoded_report = json.loads(captured_report)
    assert (decoded_report['normal'], decoded_report['white']) == (normal, white)
    art = t.read(base / 'art-inventory.json')
    art.update({normal: normal_art, white: white_art})
    paired = copy.deepcopy(mapping)
    paired['files'].extend([
        dict(source=normal, role='colour', oldSHA256=fields[0],
             logicalWidth=normal_art['width'], logicalHeight=normal_art['height']),
        dict(source=white, role='white-companion', oldSHA256=fields[2],
             logicalWidth=white_art['width'], logicalHeight=white_art['height'])])
    paired['companionQuality']['pairCount'] = 1
    registry = t.read(stage / 'src' / t.REL / 'design/MANIFEST_REGISTRY_AUDIT.json')
    registry['heraldryRegistries'] = [{'path': heraldry + 'pairs.tsv', 'records': 1}]
    actual_plan = copy.deepcopy(plan)
    actual_plan['conversionReports']['paired-alpha-quality.jsonl'] = {
        'source': pair_path, 'sha256': t.sha(stage / pair_path)}
    summary = actual_plan['conversionReports']['companion-quality-summary.json']['source']
    t.write(stage / summary, paired['companionQuality'])
    actual_plan['conversionReports']['companion-quality-summary.json']['sha256'] = t.sha(stage / summary)
    results = []

    def exercise(values=None, *, mapped_white=None, captured_white=None,
                 mapped_normal=None, omit_white=False, duplicate=False, report=None):
        case_art, case_mapping = copy.deepcopy(art), copy.deepcopy(paired)
        case_plan = copy.deepcopy(actual_plan)
        if captured_white is not None:
            case_art[white].update(captured_white)
        if omit_white:
            del case_art[white]
        if mapped_white is not None:
            case_mapping['files'][-1].update(mapped_white)
        if mapped_normal is not None:
            case_mapping['files'][-2].update(mapped_normal)
        line = '\t'.join(fields if values is None else values) + '\n'
        path = put(base / 'art', heraldry + 'pairs.tsv', (line * (2 if duplicate else 1)).encode())
        case_art[heraldry + 'pairs.tsv'] = {'sha256': t.sha(path), 'bytes': path.stat().st_size}
        if report is not None:
            put(stage, pair_path, (json.dumps(report) + '\n').encode())
            case_plan['conversionReports']['paired-alpha-quality.jsonl']['sha256'] = t.sha(stage / pair_path)
        else:
            put(stage, pair_path, captured_report)
        return t.check_conversion_reports(stage, case_plan, case_mapping, registry, base, case_art)

    exercise()
    results.append('actual captured five-field row and eight-facing paired report accepted')

    def reject(label, values=None, marker='Captured paired-alpha', **changes):
        refused(lambda: exercise(values, **changes), marker)
        results.append(label)

    reject('dimensionless three-field row refused', fields[:3])
    reject('four-field row refused', fields[:4])
    reject('six-field row refused', fields + ['extra'])
    reject('unknown normal hash refused', ['0' * 64, *fields[1:]])
    reject('missing white name refused', [fields[0], 'missing.png', *fields[2:]])
    reject('unsafe white name refused', [fields[0], '../escape.png', *fields[2:]])
    reject('registry white hash substitution refused', [*fields[:2], '0' * 64, *fields[3:]])
    reject('captured white hash substitution refused', captured_white={'sha256': '0' * 64})
    reject('mapped white hash substitution refused', mapped_white={'oldSHA256': '0' * 64})
    reject('wrong white role refused', mapped_white={'role': 'colour'})
    reject('missing captured white refused', omit_white=True)
    reject('noninteger width refused', [*fields[:3], 'bad', fields[4]])
    reject('zero width refused', [*fields[:3], '0', fields[4]])
    reject('negative height refused', [*fields[:4], '-1'])
    reject('registry logical dimension substitution refused', [*fields[:3], str(int(fields[3]) + 1), fields[4]])
    reject('mapped white logical dimension substitution refused', mapped_white={'logicalWidth': int(fields[3]) + 1})
    reject('mapped normal logical dimension substitution refused', mapped_normal={'logicalHeight': int(fields[4]) + 1})
    reject('captured white dimension substitution refused', captured_white={'height': int(fields[4]) + 1})
    reject('duplicate captured pair identity refused', duplicate=True, marker='Duplicate captured heraldry quality identity')
    bad_report = copy.deepcopy(decoded_report)
    bad_report['whiteFrames'][0]['facing'] = bad_report['whiteFrames'][1]['facing']
    reject('existing eight-facing quality requirement retained', report=bad_report, marker='White companion quality must cover all eight original facings')
    return {'count': len(results), 'groups': results, 'realReleaseOrNativeQualityAccepted': False}


def admission_context_digest_checks(stage, base, rows, plan):
    """Tiny real loader/entrypoint consumers; current-stack authentication is a unit stub.

    The separate actual SourceM controls exercise the unmodified authentication
    helper and captured native files. These default-suite cases prove selection,
    refusal propagation and digest spelling without installing or loading code.
    """
    aggregate = t.bound_receipt(stage, plan['evidence']['loader'])
    transform = t.bound_receipt(stage, aggregate['transform'])
    adapter = t.bound_receipt(stage, aggregate['adapter'])
    stack = t.read(base / 'executable-stack.json')
    dll_rows = {r['target']: r for r in rows if Path(r['target']).suffix == '.dll'}
    se = 'BepInEx/plugins/000shcdese/SHCDESE.dll'
    selected = dict(stack, **{se: 'a' * 64})
    current_path = str(stage.parent / 'unit-current-stack')
    binding = {'indexSHA256': 'b' * 64, 'schema': 'troop_dds_installation_stack_baseline/1',
               'originalArtBaselineIndexSHA256': plan['baselineIndexSHA256'],
               'reviewedAuthorizationSHA256': 'c' * 64}
    cases = []

    def evidence(relative, value):
        t.write(stage / relative, value)
        return {'source': relative, 'sha256': t.sha(stage / relative)}

    def loader_case(label, current=True, wrong_se=False, missing_path=False,
                    wrong_index=False, wrong_authorization=False, refusal=None):
        local, release, ad, build = map(copy.deepcopy, (plan, aggregate, adapter, transform))
        if current:
            local['installationStackBaseline'] = copy.deepcopy(binding)
            if wrong_index:
                local['installationStackBaseline']['indexSHA256'] = '0' * 64
            if wrong_authorization:
                local['installationStackBaseline']['reviewedAuthorizationSHA256'] = '0' * 64
            release['installationStackBaseline'] = copy.deepcopy(local['installationStackBaseline'])
            build['originalArtBaseline'] = {'indexSHA256': local['baselineIndexSHA256']}
            build['installationStackBaseline'] = dict(local['installationStackBaseline'], path=current_path)
            if missing_path:
                del build['installationStackBaseline']['path']
            ad['stack']['se_sha256'] = stack[se] if wrong_se else selected[se]
        elif wrong_se:
            ad['stack']['se_sha256'] = selected[se]
        release['transform'] = evidence('evidence/admission-transform.json', build)
        release['adapter'] = evidence('evidence/admission-adapter.json', ad)
        local['evidence']['loader'] = evidence('evidence/admission-loader.json', release)

        def authenticated_context(actual_stage, actual_plan, original, selected_path, expected):
            if (actual_stage != stage or original != base or selected_path != current_path
                    or expected != binding['indexSHA256']
                    or actual_plan['installationStackBaseline'] != binding):
                raise RuntimeError('Unit current-stack authentication refused')
            return stage.parent / 'unit-current-stack', {}, selected

        with patch.object(t, 'installation_context', side_effect=authenticated_context) as context:
            action = lambda: t.check_loader_evidence(stage, local, {r['target']: r for r in rows}, stack, base, t.read(base / 'art-inventory.json'))
            if refusal:
                refused(action, refusal)
            else:
                action()
            if current:
                context.assert_called_once()
            else:
                context.assert_not_called()
        cases.append(label)

    loader_case('current-authenticated-selection')
    loader_case('current-old-SE-refused', wrong_se=True,
                refusal='Actual loader adapter checks/boundaries')
    loader_case('current-missing-path-refused', missing_path=True,
                refusal='Unit current-stack authentication refused')
    loader_case('current-wrong-index-refused', wrong_index=True,
                refusal='Unit current-stack authentication refused')
    loader_case('current-wrong-authorization-refused', wrong_authorization=True,
                refusal='Unit current-stack authentication refused')
    loader_case('legacy-original-stack-fallback', current=False)
    loader_case('legacy-unplanned-new-SE-refused', current=False, wrong_se=True,
                refusal='Actual loader adapter checks/boundaries')

    original_entries = t.bound_receipt(stage, aggregate['entrypoints'])
    run = original_entries['runs'][0]
    report_path = t.secure(stage, aggregate['entrypoints']['source']).parent / run['report']
    original_report = t.read(report_path)
    fingerprint = run['input_sha256']
    assert fingerprint.upper() != fingerprint
    for label, value, accepted in (
            ('uppercase', fingerprint.upper(), True), ('lowercase', fingerprint, True),
            ('wrong-digest', '0' * 64, False), ('nonhex', 'z' * 64, False),
            ('short', fingerprint[:-1], False), ('long', fingerprint + '0', False),
            ('null', None, False), ('integer', 7, False), ('boolean', False, False),
            ('object', {}, False), ('array', [], False)):
        report, entries = copy.deepcopy(original_report), copy.deepcopy(original_entries)
        report['inputSha256'] = value
        t.write(report_path, report)
        entries['runs'][0]['report_sha256'] = t.sha(report_path)
        entry_binding = evidence('evidence/entrypoints/admission-receipt.json', entries)
        action = lambda: t.check_entrypoint_evidence(stage, plan, entry_binding, dll_rows)
        if accepted:
            action()
        else:
            refused(action, 'Actual production entrypoint detailed fixture failed or boundary differs')
        cases.append('detail-SHA64-' + label)
    return {'cases': cases, 'count': len(cases),
            'boundary': 'Only unit installation_context is stubbed; synthetic tiny receipts are explicitly nondeployable.'}


def dds_coverage_bank_checks(root):
    """Real bank/header/frame readers; constructed context is NOT factory-issued."""
    root = Path(root).resolve(); root.mkdir(parents=True, exist_ok=False)
    coverage_path = Path(__file__).with_name('dds_coverage.py')
    gate_path = next(parent / 'tools/art_coverage/coverage_gate.py'
                    for parent in Path(__file__).resolve().parents
                    if (parent / 'tools/art_coverage/coverage_gate.py').is_file())
    def module(name, path):
        value = types.ModuleType(name); value.__file__ = str(path)
        exec(compile(path.read_bytes(), str(path), 'exec'), value.__dict__)
        return value
    coverage = module('_fixture_dds_bank_context', coverage_path)
    gate = module('_fixture_dds_bank_gate', gate_path)
    bank, rel = 'fixture-bank', 'body_fixture'
    page_root = coverage.ROOT + '/' + rel
    frames = (gate.FRAMES_HEADER + '\n0\t0\t0\t0\t0\t4\t4\t0\t0\t1\n'
              '0\t1\t0\t0\t0\t4\t4\t0\t0\t1\n').encode()
    normal, alternate = gate.parse_frames(frames.decode(), [(4, 4)], 0, bank)
    put(root, page_root + '/frames.tsv', frames)
    context = object.__new__(coverage.DdsCoverageContext)
    context.guard = t
    context._frames = {bank: {'sha256': t.hashlib.sha256(frames).hexdigest(),
                              'normal': normal, 'alt': alternate}}
    # Rows stand in for the factory's fully authenticated, pinned mapping only.
    # No issuer is forged; real gate admission below must reject this object.
    def configure(colour_alpha=0, mask_alpha=3):
        rows = {}; page = {'name': 'page0.dds', 'mask': 'page0_m.dds', 'width': 4, 'height': 4}
        for role, suffix, alpha, field, old in (
                ('colour', '', colour_alpha, 'sha256', '1'), ('mask', '_m', mask_alpha, 'maskSha256', '2')):
            payload = bytearray(dds()); struct.pack_into('<I', payload, 144, alpha)
            target = page_root + '/page0' + suffix + '.dds'
            path = put(root, target, payload); page[field] = t.sha(path)
            rows[target] = {'source': target[:-4] + '.png', 'target': target,
                'oldSHA256': old * 64, 'newSHA256': page[field], 'logicalWidth': 4, 'logicalHeight': 4,
                'width': 4, 'height': 4, 'format': 'BC7_UNORM', 'role': role, 'payloadBytes': 16}
        context.rows = rows
        t.write(root / page_root / 'manifest.json', {'schema': gate.ATLAS_SCHEMA, 'unit': 'Vanguard',
            'file': 'fixture', 'pages': [page], 'framesSha256': gate.sha_bytes(frames), 'normal': 1, 'alternate': 1})
        return gate.View(root, coverage.ROOT)
    def load(view):
        return context.load_bank(gate, view, gate.Hasher(), bank, rel, 'fixture', 'Vanguard', 0)
    cases = []
    def reject(action, marker, chain=False):
        try:
            action()
        except RuntimeError as error:
            assert marker in str(error), (marker, str(error))
            if chain:
                assert isinstance(error.__cause__, RuntimeError)
                assert 'Unsupported DDS' in str(error.__cause__)
            cases.append(marker); return
        raise AssertionError('Expected refusal: ' + marker)
    view = configure()
    result = load(view)  # Old adapter fails here because it drops the mask capability.
    assert result['normal'] == normal and result['alt'] == alternate
    assert len(result['pages']) == 1 and result['pages'][0]['frames'] == 2
    assert result['pages'][0]['sourceSHA256'] == '1' * 64
    assert result['pages'][0]['sourceMaskSHA256'] == '2' * 64
    cases.append('Actual load_bank projects opaque3 mask and exact original frames')
    mask_row = context.rows[page_root + '/page0_m.dds']
    reject(lambda: t.check_dds(root / page_root / 'page0_m.dds', mask_row), 'Unsupported DDS')
    for alpha in (2, 4, 5, 8):
        view = configure(mask_alpha=alpha)
        reject(lambda: load(view), f'DDS coverage bank {bank}, {rel}/page0_m.dds (mask):', chain=True)
    view = configure(colour_alpha=3)
    reject(lambda: load(view), f'DDS coverage bank {bank}, {rel}/page0.dds (colour):', chain=True)
    view = configure(); context.rows[page_root + '/page0_m.dds']['role'] = 'colour'
    reject(lambda: load(view), 'Native source color/mask/logical/physical geometry differs')
    view = configure()
    with (root / page_root / 'page0_m.dds').open('ab') as handle:
        handle.write(b'changed')
    reject(lambda: load(view), 'DDS bytes changed from accepted native proof')
    view = configure()
    with patch.dict(sys.modules, {'dds_coverage': coverage}):
        try:
            gate.load_bank(view, gate.Hasher(), bank, rel, 'fixture', 'Vanguard', 0, format_context=context)
        except gate.GateError as error:
            assert 'Unissued DDS transport format context' in str(error)
        else:
            raise AssertionError('Constructed context must never pass real gate admission')
    cases.append('Constructed context rejected by real issued-context gate')
    stage = root / 'factory-stage'; relative = t.REL + '/release/dds_coverage.py'
    own = put(stage / 'src', relative, coverage_path.read_bytes()); planfile = stage / 'plan.json'
    t.write(planfile, {'schema': 'troop_dds_install_plan/1', 'promotable': True,
        'sourceCommit': '0' * 40, 'operationsSHA256': '0' * 64,
        'sourceBindings': {relative: {'exportSHA256': t.sha(own)}}})
    review = put(stage, 'review.md', b'Named source/review boundary, not an accepted review')
    calls = []
    def failed_assets(*arguments):
        calls.append('check_assets'); raise RuntimeError('Named failed full asset qualification boundary')
    guard = types.SimpleNamespace(sha=t.sha, check_review=lambda *args: calls.append('check_review'),
        check_source=lambda *args: calls.append('check_source'), check_assets=failed_assets)
    with patch.object(coverage, '__file__', str(own)), patch.object(coverage, '_real_guard', return_value=guard), \
            patch.object(coverage, '_construct') as construct:
        reject(lambda: coverage.create(root, stage, planfile, root, review), 'Named failed full asset qualification boundary')
        construct.assert_not_called()
    assert calls == ['check_review', 'check_source', 'check_assets']
    return {'cases': cases, 'count': len(cases),
        'inputs': {str(path): t.sha(path) for path in (coverage_path, Path(t.__file__), gate_path)},
        'boundaries': ['Actual load_bank/check_dds/View/Hasher/JSON/frame parsers on tiny nondeployable DDS',
            'Constructed rows/frame context bypasses issuance; real gate rejects it',
            'Factory refusal uses named guard/source/review stubs; no real native/lease qualification',
            'No decode, artwork/quality/native/GPU/install acceptance or real game writes']}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--canonical-headers', action='store_true')
    ap.add_argument('--adapter-portable-paths', action='store_true')
    ap.add_argument('--proof-composition', action='store_true')
    ap.add_argument('--source-candidate-metadata', action='store_true')
    for name in ('adapter-receipt', 'adapter-receipt-sha', 'adapter-source-export',
                 'adapter-source-export-receipt', 'adapter-source-export-receipt-sha'):
        ap.add_argument('--' + name)
    for name in ('original-reader', 'candidate-reader', 'mapping', 'art', 'map-sha', 'mask-shader-proof'):
        ap.add_argument('--' + name)
    a = ap.parse_args()
    if a.source_candidate_metadata:
        helper_path = Path(__file__).with_name('test_source_candidate_metadata.py')
        focused_spec = importlib.util.spec_from_file_location('source_candidate_metadata_regression', helper_path)
        focused = importlib.util.module_from_spec(focused_spec)
        focused_spec.loader.exec_module(focused)
        report = focused.run(t, a.out)
        print('PASS: ' + str(report['count']) + ' focused candidate metadata controls; explicit authority/process boundaries')
        return
    if a.proof_composition:
        report = proof_composition_checks(a.out, a.original_reader)
        print('PASS: ' + str(len(report['groups'])) + ' focused disjoint-proof controls; named proof-reader boundaries')
        return
    if a.adapter_portable_paths:
        adapter_portable_path_checks(a)
        return
    if a.canonical_headers:
        canonical_header_census(a)
        return
    with contextlib.ExitStack() as boundaries:
        real_measurement = t.check_same_host_measurement
        boundaries.enter_context(patch.object(t, 'check_same_host_measurement', fixture_same_host_measurement))
        return transaction_fixture_checks(a, boundaries, real_measurement)


def transaction_fixture_checks(a, boundaries, real_measurement):
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    test_source_inputs = {name: t.sha(Path(__file__).with_name(name)) for name in
              ('transaction.py', 'build_plan.py', 'dds_coverage.py', 'test_transaction.py')}
    results = []
    bank_projection = dds_coverage_bank_checks(out / 'dds-coverage-bank')
    results.append('Actual DDS coverage bank capability/header/frame regression: PASS ('
                   + str(bank_projection['count']) + ' controls; explicitly unissued fixture context)')
    number = 0
    composition = proof_composition_checks(out / 'proof-composition')
    results.append('Disjoint cache/native composition and overlap/continuation/failure controls: PASS ('
                   + str(len(composition['groups'])) + ' focused named-reader controls)')

    def next_fixture():
        nonlocal number
        number += 1
        return fixture(out, number)

    game, stage, base, rows, original, plan, mapping = next_fixture()
    admission = admission_context_digest_checks(stage, base, rows, plan)
    results.append('Adapter current-stack selection and strict CLR SHA64 spelling: PASS ('
                   + str(admission['count']) + ' controls; explicit unit authentication boundary)')

    game, stage, base, rows, original, plan, mapping = next_fixture()
    pairs = captured_pair_registry_checks(stage, base, plan, mapping)
    results.append('Canonical five-field captured pair provenance and logical dimensions: PASS ('
                   + str(pairs['count']) + ' focused metadata-only controls)')

    game, stage, base, rows, original, plan, mapping = next_fixture()
    measurement = t.read(stage / plan['evidence']['measurement']['source'])
    refused(lambda: real_measurement(stage, plan, mapping, measurement,
            t.read(base / 'art-inventory.json')), 'Same-host measurement:')
    t.check_assets(stage, plan, base)
    changed = t.read(stage / plan['evidence']['measurementProof']['source'])
    changed['realMeasurementAccepted'] = True
    t.write(stage / 'evidence/measurement/rejected-fixture.json', changed)
    bad = copy.deepcopy(plan)
    rejected = stage / 'evidence/measurement/rejected-fixture.json'
    bad['evidence']['measurementProof'] = {'source': rejected.relative_to(stage).as_posix(),
        'sha256': t.sha(rejected), 'bytes': rejected.stat().st_size}
    refused(lambda: t.check_assets(stage, bad, base), 'fixture-only measurement correspondence')
    results.append('Actual measurement gate refuses synthetic data; named boundary enforces real fixture hashes/counts and no measurement acceptance: PASS')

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
    opaque = bytearray(dds())
    struct.pack_into('<I', opaque, 144, 3)
    opaque_path = put(stage, 'dds-opaque-mask.dds', opaque)
    mask_item = dict(item, role='mask')
    refused(lambda: t.check_dds(opaque_path, mask_item), 'Unsupported DDS')
    refused(lambda: t.check_dds(opaque_path, item, canonical_mask=True), 'Unsupported DDS')
    t.check_dds(opaque_path, mask_item, canonical_mask=True)
    for alpha in (2, 4, 5, 8):
        invalid_alpha = bytearray(opaque)
        struct.pack_into('<I', invalid_alpha, 144, alpha)
        invalid_path = put(stage, 'dds-canonical-mask-alpha-' + str(alpha) + '.dds', invalid_alpha)
        refused(lambda: t.check_dds(invalid_path, mask_item, canonical_mask=True), 'Unsupported DDS')
    results.append('Opaque3 needs the validated canonical mask branch; colour/default/premultiplied/custom/reserved alpha refuse: PASS')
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
    codec_provenance_checks(out)
    results.append('Portable codec/ZIP, six-source same-offset base, exact owned patch replay and color/white bypass refusal: PASS (synthetic bytes only)')
    installation_context_checks(out)
    results.append('Explicit dual-baseline consumer/source/hash/current-copy/before-end controls: PASS (capture validator stub boundary)')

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
        if (Path(root) == stage and relative.startswith('gates/')
                and not relative.startswith('gates/coverage-candidate-')):
            raise RuntimeError('Injected post-acquisition setup failure')
        return original_secure(root, relative)
    argv = ['transaction.py', 'verify', '--repo', str(stage), '--game', str(game),
            '--plan', str(stage / 'plan.json'), '--baseline', str(base), '--review', str(stage / 'review.md')]
    with patch.object(sys, 'argv', argv), patch.dict(sys.modules, {'install_lock': lock, 'install_abi_migration': Guard()}), \
            patch.object(t, 'check_assets', return_value=(original, t.read(base / 'executable-stack.json'))), \
            patch.object(t, '_load_coverage_factory', return_value=fixture_coverage_factory(lock_calls)), \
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
    real_measurement_artifacts = builder.measurement_proof_artifacts
    boundaries.enter_context(patch.object(builder, 'measurement_proof_artifacts', fixture_measurement_artifacts))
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
    committed_coverage_sources = fixture_coverage_sources(private_repo)
    def git(*args):
        return subprocess.check_output(['git', '-C', str(private_repo), *args], stderr=subprocess.STDOUT)
    git('init')
    git('config', 'core.autocrlf', 'false')
    git('config', 'core.longpaths', 'true')
    git('add', '--', '.')
    git('-c', 'user.name=DDS Fixture', '-c', 'user.email=fixture@example.invalid', 'commit', '-m', 'Nondeployable isolated DDS plan fixture')
    commit = git('rev-parse', 'HEAD').decode().strip()
    inputs = {'schema': 'troop_dds_release_inputs/1', 'sourceCommit': commit, 'baseline': str(base),
              'baselineIndexSHA256': t.sha(base / 'index.json'), 'conversionRoot': str(conversion),
              'transformRoot': str(transform), 'conversion': pin(conversion / 'mapping.json'),
              'transform': pin(transform / 'receipt.json'), 'adapter': pin(stage / 'evidence/adapter.json'),
              'measurement': pin(stage / 'evidence/measurement.json'), 'conversionReports': reports,
              'measurementProof': dict(pin(stage / 'evidence/measurement/proof.json'),
                                       bytes=(stage / 'evidence/measurement/proof.json').stat().st_size),
              'entrypoints': pin(stage / 'evidence/entrypoints/receipt.json'), 'corpus': pin(stage / 'evidence/corpus/receipt.json'),
              'maskChannels': pin(stage / 'evidence/mask-channels/receipt.json')}
    t.write(case / 'inputs.json', inputs)
    refused(lambda: real_measurement_artifacts(inputs, game, case / 'unused-real-measurement-stage'),
            'Exact same-host actual measurement proof required')
    with patch.object(builder.t, 'check_proof_composition', side_effect=RuntimeError('Named builder composition admission boundary')):
        refused(lambda: builder.prepare(private_repo, case / 'inputs.json', case / 'rejected-composition-boundary'),
                'Named builder composition admission boundary')
    assert not (case / 'rejected-composition-boundary').exists()
    results.append('Actual committed plan builder calls shared composition admission before creating stage: PASS')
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
    # The real complete loader gate now binds generated design JSON as well.
    # Rebind this explicit fixture receipt to the actual CRLF export bytes.
    release['sourceHashes'] = {path: t.hashlib.sha256(exports[path]).hexdigest()
                               for path in sorted(t.loader_source_paths())}
    t.write(transform / 'receipt.json', release)
    inputs['transform'] = pin(transform / 'receipt.json')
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
                patch.object(t, '_load_coverage_factory', return_value=fixture_coverage_factory(lock_calls)), \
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
              'Same-host worker/companion gates use the explicitly named fixture measurement boundary',
              'Retained-art lifecycle uses the named fake-art adapter; tiny-file hashes and lock order are real',
              'Only retained fake game directories under requested private test output are modified'],
              'realMeasurementAccepted': False, 'realArtApproval': False, 'nativeOrRenderAccepted': False,
              'coverageSourceMetadata': committed_coverage_sources,
              'ddsCoverageBankRegression': bank_projection,
              'realGameWrites': False, 'inputs': test_source_inputs}
    if any(t.sha(Path(__file__).with_name(name)) != fingerprint for name, fingerprint in test_source_inputs.items()):
        raise RuntimeError('Release source changed during fixture tests')
    t.write(out / 'tests.json', report)
    print('\n'.join(results))
    print('PASS: actual file primitives; declared process/ABI/quality boundaries; no real game writes')


if __name__ == '__main__':
    main()
