"""Portable, independently replayed cache of the 49 closed RootB colour pages.

This adapter never resumes the producer or accepts its interrupted whole run.
``prepare --spec SPEC --out NEW_ROOT`` requires a Root-bound JSON object with
``schema=troop_dds_colour_cache_prepare/1``, ``sourceRoot`` (the historical
conversion directory), ``baseline``, ``maximumAdditionalBytes`` and ``refs``.
The refs are exact
``{path,sha256,bytes}`` objects named recipe, checkpoint, ledger, before,
artInventory, sourceExport, oldGo, retirement, supervisorResult and ownerExit.
No historical path is followed when a prepared cache is verified in a stage.
"""
import sys
sys.dont_write_bytecode = True
import argparse
import ast
import copy
import contextlib
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
from types import ModuleType, SimpleNamespace
import zipfile

_BOOTSTRAP_TRANSACTION = None
if 't' not in globals():
    # Conversion isolation has no release directory on sys.path. Capture only
    # the explicit adjacent host and retain its loaded raw identity for _index.
    _host_path = Path(__file__).with_name('transaction.py')
    _host_raw = _host_path.read_bytes()
    _host_sha = hashlib.sha256(_host_raw).hexdigest()
    _host_name = '_dds_colour_cache_transaction_' + _host_sha
    t = ModuleType(_host_name)
    t.__file__ = str(_host_path)
    sys.modules[_host_name] = t
    try:
        exec(compile(_host_raw, str(_host_path), 'exec'), t.__dict__)
    except BaseException:
        sys.modules.pop(_host_name, None)
        raise
    _BOOTSTRAP_TRANSACTION = (_host_sha, len(_host_raw))

SCHEMA = 'troop_dds_colour_cache/1'
PREFIX = 'evidence/codec/colour-cache'
INDEX_SOURCE = PREFIX + '/index.json'
HELPER_SOURCE = 'runtime/troop-dds-20261012/release/colour_cache.py'
CONSUMER_SOURCES = {'guard': 'corpus_native_guard.py',
    'prefixParser': 'continuation/prefix_ledger.py',
    'portableInputs': 'continuation_portable_capsule.py', 'transaction': 'transaction.py'}
SOURCE_COMMIT = '8a89e198d9655acf0fa86229eeca3593592445f6'
RECIPE_SHA256 = 'a74b04eeeeb60b26bc195804c83521e16c9bb0d26aca537a78cba7496883c8f2'
CHECKPOINT_SHA256 = '182d62288bbf581752a7cd53f9aea1194cf200b297b7ee2745f32f3e5712f2e0'
ART_INVENTORY_SHA256 = 'db218990e56aa27fd0bb60ad507f37de436e1dbd595fcb08289ba006e8f2a194'
CUTOFF_BYTES = 4515516
CUTOFF_SHA256 = '638fcbc11499f9e1d73bcc7dcfe0e78354d3edcaa4aa7d140a5296e7577a1f65'
SOURCE_BINDINGS = {
    'block_codec.py': '895009f4af7698e00c1b283ed222c5f821a8f6a905ba8bf1901a73d2ad424a50',
    'block_select.py': 'a5e10d369e4dba04e3a91acb3b4ed737f8c6744e42ea9df6707bf1fdeed4f568',
    'corpus_engine.py': '73847264c301c995605995691eb90abcf88b6cbb728005a9e23184ed2c33cd2e',
    'corpus_producer.py': '9210a9be6ab4523d677125b49d1e96ad0b44f63ce5d8b70a32bb9ae2c0dd8137',
    'corpus_repair.py': 'b96e49d20efded9a3beaffec643f8c3db8427d62d0841d40a103a310c7af8cfe',
    'corpus_resource.py': '53573c3ccb1a38110ac5ee5cea43e94b057eca9fb2b8986489c5fe6139a95443',
    'pipeline.py': 'c1b223ba1a96ef3e7250795987875200d0dc26fc34a85507718e7d18ff89cb71',
    'quality.py': '325b16559ba9a57d33f0f078b1391afbe42e03c28a5742ee888d3def029fa492'}
CLOSED_PINS = {
    'oldGo': 'aa805bae269c29d1c69afe88539d9681cda22d4133a42b44225bbdd0fc57ee0f',
    'retirement': 'b121c0bb5765d8faef3f520fef25128b0b80a852d2eddaa7b41fc7af7a230f85',
    'supervisorResult': 'e1a1d10fb704dc8c9c8f4bf72a87ee3d089314138055ba8cc71c57115805d765',
    'ownerExit': '85164933033a5f20d32cb5f8b4467f7b43bef17d3cf5b70c44a5bed4922e6e0a'}
REF_NAMES = frozenset({'recipe', 'checkpoint', 'ledger', 'before', 'artInventory',
    'sourceExport', 'oldGo', 'retirement', 'supervisorResult', 'ownerExit'})


def require(value, message):
    if not value:
        raise RuntimeError('Colour cache: ' + message)


def _module(path, **injected):
    """Capture the adjacent committed helper, with no unqualified module lookup."""
    path = Path(path)
    pin = t.codec_stamp(path)
    module = ModuleType('_colour_cache_' + path.stem)
    module.__dict__.update(__file__=str(path), **injected)
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == pin[0], 'consumer source changed before capture')
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    t.codec_stamp(path, pin[0], pin[1])
    return module


def _function(path, name, namespace):
    """Capture one pure helper; importing the producer would mutate thread env."""
    path = Path(path)
    tree = ast.parse(path.read_bytes(), filename=str(path))
    nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name]
    require(len(nodes) == 1 and not nodes[0].decorator_list, 'unique undecorated pure helper required')
    selected = ast.Module(body=nodes, type_ignores=[])
    scope = dict(namespace)
    exec(compile(selected, str(path), 'exec'), scope)
    return scope[name]


def _guard():
    return _module(Path(__file__).with_name('corpus_native_guard.py'), t=t)


def _fixed(recipe):
    require(recipe.get('schema') == 'troop_dds_corpus_repair_recipe/3'
        and recipe.get('sourceCommit') == SOURCE_COMMIT
        and recipe.get('sourceBindings') == SOURCE_BINDINGS
        and recipe.get('resourceMode') == 'allocated_batch_stored_traces'
        and type(recipe.get('fitBatchLimit')) is int and recipe['fitBatchLimit'] == 512,
        'historical recipe/source/batch authority differs')


def _rows(checkpoint):
    require(checkpoint.get('schema') == 'troop_dds_conversion/1'
        and checkpoint.get('complete') is False, 'historical checkpoint was relabeled')
    rows = [r for r in checkpoint['files'] if r.get('corpusRepair') is not None]
    require(len(rows) == 49 and len({r['oldSHA256'] for r in rows}) == 49
        and all(r['role'] == 'colour' and r['format'] == 'BC7_UNORM'
            and r['dds']['alphaMode'] == 1 for r in rows), 'exact 49 colour selection required')
    return {r['oldSHA256']: r for r in rows}


def _identity(row):
    return {k: row[k] for k in ('source', 'target', 'oldSHA256', 'role',
        'logicalWidth', 'logicalHeight', 'width', 'height')}


def _join(index, source_rows, markers=False):
    require(type(source_rows) is list, 'source rows must be an actual mapping list')
    grouped = {}
    for row in source_rows:
        grouped.setdefault(row['oldSHA256'], []).append(row)
    for sha, entry in index['entries'].items():
        rows = grouped.get(sha, [])
        require(len(rows) == 1 and _identity(rows[0]) == _identity(entry['row']),
            'current source/alias/layout differs from historical colour')
        if markers:
            require(rows[0].get('colourCache') == {'sourceSHA256': sha,
                'proofSHA256': entry['proofSHA256']}
                and 'corpusRepair' not in rows[0] and 'codecException' not in rows[0]
                and rows[0]['newSHA256'] == entry['candidate']['sha256']
                and rows[0]['format'] == 'BC7_UNORM' and rows[0]['dds']['alphaMode'] == 1,
                'new colour row changed candidate or relabeled producer proof')
    if markers:
        require({r['oldSHA256'] for r in source_rows if r.get('colourCache') is not None}
            == set(index['entries']), 'cache mapping membership incomplete/extra')


def _index(root, binding):
    require(set(binding) == {'source', 'sha256', 'bytes'} and binding['source'] == INDEX_SOURCE,
        'fixed portable index binding required')
    value = t.codec_read(t.codec_ref(Path(root), binding))
    require(value.get('schema') == SCHEMA and value.get('historicalWholeRunAccepted') is False
        and value.get('historicalPrefixAccepted') is False
        and value.get('authority') == {'sourceCommit': SOURCE_COMMIT,
            'recipeSHA256': RECIPE_SHA256, 'sourceBindings': SOURCE_BINDINGS,
            'checkpointSHA256': CHECKPOINT_SHA256, 'cutoffBytes': CUTOFF_BYTES,
            'cutoffSHA256': CUTOFF_SHA256, 'maximumBatchRecords': 512}
        and len(value.get('entries', {})) == 49, 'cache fixed authority/count differs')
    helper = value['helperSource']
    require(helper['source'] == HELPER_SOURCE
        and t.codec_stamp(Path(__file__), helper['sha256'], helper['bytes']), 'cache helper bytes differ')
    require(set(value['consumerSources']) == set(CONSUMER_SOURCES), 'consumer source membership differs')
    for name, relative in CONSUMER_SOURCES.items():
        row = value['consumerSources'][name]
        require(row['source'] == t.REL + '/release/' + relative, 'consumer source namespace differs')
        t.codec_stamp(Path(__file__).parent / relative, row['sha256'], row['bytes'])
    if _BOOTSTRAP_TRANSACTION is not None:
        host = value['consumerSources']['transaction']
        require((host['sha256'], host['bytes']) == _BOOTSTRAP_TRANSACTION,
            'executed bootstrap transaction bytes differ from pinned consumer')
    source_copies = value['sourceExportCopies']
    require(set(source_copies) == {name for name, row in value['namedInputs'].items()
        if row['basis'] == 'source-export'}, 'historical source-export storage membership differs')
    for name, stored in source_copies.items():
        row = value['namedInputs'][name]
        require(stored == {'source': PREFIX + '/source-export/' + row['sha256'] + '-' + str(row['bytes']) + '.bin',
            'sha256': row['sha256'], 'bytes': row['bytes']}, 'historical source-export storage identity differs')
        t.codec_ref(Path(root), stored)
    for sha, entry in value['entries'].items():
        row = entry['row']
        require(entry['sourceSHA256'] == row['oldSHA256'] == sha
            and entry['proofSHA256'] == row['corpusRepair']['proofSHA256']
            and entry['candidate'] == {'source': PREFIX + '/candidates/' + sha + '.dds',
                'sha256': row['newSHA256'], 'bytes': 148 + row['payloadBytes']}
            and row['role'] == 'colour' and row['format'] == 'BC7_UNORM'
            and row['dds']['alphaMode'] == 1,
            'cache entry/candidate/historical proof identity differs')
    require(REF_NAMES <= set(value['refs']), 'cache control references incomplete')
    fixed = {'recipe': RECIPE_SHA256, 'checkpoint': CHECKPOINT_SHA256,
        'artInventory': ART_INVENTORY_SHA256, **CLOSED_PINS}
    for name, pin in fixed.items():
        row = value['namedInputs'][value['refs'][name]]
        require(row['basis'] == 'proof-evidence' and row['sha256'] == pin,
            'fixed historical control reference differs')
        t.codec_ref(Path(root), row)
    checkpoint = t.codec_read(t.codec_ref(Path(root),
        value['namedInputs'][value['refs']['checkpoint']]))
    selected = _rows(checkpoint)
    require(set(selected) == set(value['entries'])
        and all(value['entries'][sha]['row'] == row for sha, row in selected.items()),
        'cache entries differ from raw historical checkpoint')
    return value


def _paths(root, baseline, inputs, source_root=None, source_copies=None):
    roots = {'proof-evidence': Path(root), 'baseline-art': Path(baseline) / 'art',
        'baseline-index': Path(baseline),
        'source-export': Path(source_root) if source_root else Path(root) / 'src'}
    result = {}
    for name, row in inputs.items():
        bound = (source_copies or {}).get(name)
        try:
            result[name] = t.codec_ref(Path(root), bound) if bound is not None else t.codec_ref(roots[row['basis']], row)
        except RuntimeError as error:
            raise RuntimeError('Colour cache input ' + name + ' basis=' + row['basis']
                + ' source=' + row['source'] + ' expectedSHA=' + row['sha256']
                + ' expectedBytes=' + str(row['bytes']) + ' resolvedPath='
                + str(Path(root) / bound['source'] if bound is not None else roots[row['basis']] / row['source'])
                + ': ' + str(error)) from error
    return result


def _source_authority(g, evidence, proof, recipe):
    _fixed(recipe)
    require(evidence.inputs[evidence.generic['recipe']]['sha256'] == RECIPE_SHA256
        and proof.get('sourceCommit') == SOURCE_COMMIT
        and proof.get('recipeSHA256') == RECIPE_SHA256
        and proof.get('sourceBindings') == SOURCE_BINDINGS,
        'historical page lineage differs')
    names = evidence.generic['sources']
    require(set(names) == set(SOURCE_BINDINGS), 'historical source membership differs')
    for filename, pin in SOURCE_BINDINGS.items():
        row = evidence.inputs[names[filename]]
        require(row['basis'] == 'proof-evidence' and row['sha256'] == pin,
            'historical source was substituted by current export')
        evidence.named(names[filename], pin)
    evidence.named(evidence.generic['artInventory'], ART_INVENTORY_SHA256)
    export = evidence.read('sourceExport')
    require(export.get('schema') == 'troop_dds_committed_source_export/1'
        and export.get('sourceCommit') == SOURCE_COMMIT
        and all(export['sourceBindings'].get(t.REL + '/conversion/' + name) == pin
            for name, pin in SOURCE_BINDINGS.items()), 'historical raw export receipt differs')
    encoder_pin = evidence.inputs[evidence.generic['encoderPin']]
    require(encoder_pin['basis'] == 'source-export'
        and encoder_pin['source'] == t.REL + '/conversion/encoder-pin.json'
        and encoder_pin['sha256'] == export['sourceBindings'].get(encoder_pin['source']),
        'historical encoder pin differs from its original raw export')
    codec = evidence.named(names['block_codec.py'])
    require(proof['codecIdentity'] == {'rawSHA256': SOURCE_BINDINGS['block_codec.py'],
        'originalNormalizedLFSHA256': hashlib.sha256(codec.read_bytes().replace(b'\r\n', b'\n')).hexdigest()}
        and proof['codecIdentity']['originalNormalizedLFSHA256'] == g.CODEC_ORIGINAL,
        'historical codec raw/normalized identity differs')
    require(proof['gateSettingsSHA256'] == recipe['gateSettingsSHA256']
        == t.digest(proof['gateSettings']), 'historical quality settings changed')
    correspondence = evidence.generic['recipeInputs']
    require(set(correspondence) == set(recipe['namedInputs'])
        and correspondence['mapping'] == evidence.generic['initialMapping']
        and correspondence['cohorts'] == evidence.generic['cohorts'],
        'historical recipe input correspondence differs')
    for name, row in recipe['namedInputs'].items():
        evidence.named(correspondence[name], row['sha256'])
    baseline = evidence.inputs[correspondence['baselineIndex']]
    require(baseline['basis'] == 'baseline-index' and baseline['source'] == 'index.json'
        and baseline['sha256'] == evidence.package['baselineIndexSHA256'],
        'original baseline index differs')
    t.check_codec_dependency_inputs(evidence.paths, evidence.inputs, evidence.package,
        evidence.package['producerProof'], proof['dependencies'])
    require(recipe['dependencyInventorySHA256'] == proof['dependencies']['inventorySHA256']
        and {r['path']: r['sha256'] for r in recipe['dependencyFiles']}
            == {p: r['sha256'] for p, r in proof['dependencies']['files'].items()},
        'historical decoder dependency inventory differs')


def _resource(g, evidence, recipe, checkpoint, refs, page_proofs):
    initial = evidence.read('initialMapping')
    bounds, jobs, scopes = g.batch_phase_bounds(evidence, recipe, initial, final=None)
    producer = evidence.named(evidence.generic['sources']['corpus_producer.py'])
    t.codec_stamp(producer, SOURCE_BINDINGS['corpus_producer.py'])
    publication_bound = _function(producer, 'resource_phase_bounds', {
        'EVENT_ALLOWANCE': 8 * 1024 ** 2, 'FRAME_ROW_MAXIMUM_BYTES': 16384,
        'BATCH_RECIPE_SCHEMA': 'troop_dds_corpus_repair_recipe/3',
        'require': require, 'Path': Path, 'json': json, 'math': math})
    for sha, row in _rows(checkpoint).items():
        path = page_proofs[sha]
        t.codec_stamp(path, row['corpusRepair']['proofSHA256'])
        proof = t.codec_read(path)
        require(proof['role'] == 'colour' and proof['source']['sha256'] == sha
            and proof['aliases'] == jobs[sha]['aliases'], 'publication context differs')
        bounds[('page_publish', sha, None)] = publication_bound('page_publish',
            {'recipe': recipe}, jobs[sha], publication=proof['publicationSelection'])
    ledger = evidence.named(refs['ledger'])
    bindings = {'sourceCommit': SOURCE_COMMIT, 'recipeSHA256': RECIPE_SHA256,
        'sourceBindingsSHA256': g.resource_digest(SOURCE_BINDINGS),
        'fitterBindingSHA256': g.resource_digest(recipe['fitter'])}
    proxy = SimpleNamespace(**g.__dict__)
    proxy.batch_phase_context = lambda row, scope, mutable: g.batch_phase_context(
        row, scope, mutable, maximum_records=512)
    parser = _module(Path(__file__).parent / 'continuation' / 'prefix_ledger.py')
    resource = parser.batch_resource_prefix_ledger(proxy, ledger, recipe,
        bindings, bounds, scopes, cutoffBytes=CUTOFF_BYTES, cutoffSHA256=CUTOFF_SHA256)
    require(all(scope['role'] == 'colour' for scope in resource['scopes'].values()),
        'colour cache prefix contains a mask fitting scope')
    return resource


def _replay(g, evidence, proof, item, initial, mapping, resource, target):
    require(proof.get('schema') == g.BATCH_RESOURCE_SCHEMA and proof.get('producerScope') == 'generic_corpus'
        and proof.get('role') == 'colour' and proof.get('passed') is True
        and proof.get('DIAGNOSTIC_ONLY') is False and proof.get('nativePayloadProof') is True
        and proof.get('sourceInputsBeforeAfterStable') is True and proof.get('liveAcceptance') == 'PENDING',
        'closed colour proof is incomplete or relabeled')
    require(proof['candidate']['sha256'] == item['newSHA256']
        and proof['candidate']['format'] == item['format'] == 'BC7_UNORM'
        and all(proof['candidate'][k] is True for k in
            ('headerUnchanged', 'allBlocksExactlySelected', 'changedSetExactlyListed')),
        'historical candidate identity differs')
    recipe = evidence.read('recipe')
    _source_authority(g, evidence, proof, recipe)
    evidence.maximum_batch_records = 512
    evidence.resource_cache = resource
    lease = resource['leases'].get(proof['resourceLeaseId'])
    require(lease is not None and lease['settle'] is not None
        and (lease['admit']['phase'], lease['admit']['job'], lease['admit']['stage'])
            == ('page_publish', item['oldSHA256'], None), 'colour publication lease missing')
    g.alias_rows(proof, item, initial, mapping, evidence.read('cohorts'))
    require(proof['source']['path'] == proof['aliases'][0]['context']['source'], 'canonical alias differs')
    binding = g.check_build(evidence, proof, recipe)
    frame_count = g.check_frames(proof, item, evidence)
    _, grid = evidence.output(proof['nativeChoiceGrid']['source'], proof['nativeChoiceGrid']['sha256'], job=True)
    jobs = {'physical_dimensions': [item['width'], item['height']], 'aliases': proof['aliases']}
    seal = g.publication_selection_seal(grid.read_bytes(), proof['selectedOptions'], jobs)
    require(seal == proof['publicationSelection'], 'publication selection seal differs')
    require(proof['baseKind'] == 'official-selected', 'unknown colour base')
    result = g.replay_native(evidence, proof, target, item, binding)
    require(proof['candidate']['headerSHA256'] == t.codec_raw_binding(target, item)['headerSHA256'],
        'candidate native header differs')
    g.original_pixels(evidence, proof, target, item)
    evidence.close()
    return dict(result, frameVisits=frame_count, historicalWholeRunAccepted=False,
        historicalPrefixAccepted=False)


def _verify(root, baseline, index, mapping, *, source_root=None, markers=True, progress=None):
    g = _guard()
    _join(index, mapping['files'], markers)
    all_paths = _paths(root, baseline, index['namedInputs'], source_root, index['sourceExportCopies'])
    checkpoint = t.codec_read(all_paths[index['refs']['checkpoint']])
    require(t.codec_stamp(all_paths[index['refs']['checkpoint']], CHECKPOINT_SHA256), 'checkpoint raw pin differs')
    t.codec_stamp(all_paths[index['refs']['artInventory']], ART_INVENTORY_SHA256)
    selected = _rows(checkpoint)
    require(set(selected) == set(index['entries']) and all(index['entries'][sha]['row'] == row
        for sha, row in selected.items()), 'historical rows were rewritten')
    results, resource = {}, None
    for sha, entry in index['entries'].items():
        inputs = {name: index['namedInputs'][name] for name in entry['inputNames']}
        paths = {name: all_paths[name] for name in inputs}
        package = dict(entry['package'], namedInputs=inputs)
        evidence = g.Evidence(paths, inputs, package)
        proof = t.codec_read(evidence.named(package['producerProof'], entry['proofSHA256']))
        if markers:
            require(mapping.get('gateSettings') == proof['gateSettings']
                and mapping.get('gateSettingsSHA256') == proof['gateSettingsSHA256'],
                'current mapping colour gate settings differ from historical proof')
        recipe = evidence.read('recipe')
        if resource is None:
            page_proofs = {key: all_paths[value['package']['producerProof']]
                for key, value in index['entries'].items()}
            resource = _resource(g, evidence, recipe, checkpoint, index['refs'], page_proofs)
        target = t.codec_ref(Path(root), entry['candidate'])
        results[sha] = _replay(g, evidence, proof, entry['row'], evidence.read('initialMapping'),
            mapping, resource, target)
        if progress is not None:
            progress({'event': 'colour-cache-page-verified', 'completedPages': len(results),
                'totalPages': len(index['entries'])})
    return results


def _verify_stage(stage, baseline, mapping, binding):
    """Replay actual portable native witnesses; index PASS never substitutes."""
    index = _index(stage, binding)
    require(mapping.get('colourCache') == binding, 'mapping/index binding differs')
    result = _verify(Path(stage), Path(baseline), index, mapping)
    for sha, entry in index['entries'].items():
        row = next(r for r in mapping['files'] if r['oldSHA256'] == sha)
        t.codec_stamp(t.secure(Path(stage) / 'bundle', row['target']), entry['candidate']['sha256'],
            entry['candidate']['bytes'])
    return result


def verify(stage, baseline, mapping, binding):
    with (contextlib.nullcontext() if t._codec_closure is not None else t.codec_immutable_closure()):
        return _verify_stage(stage, baseline, mapping, binding)


def _collect(root, binding, mapping):
    """Return exact portable artifact bindings, hashing every copied raw input."""
    root = Path(root)
    index = _index(root, binding)
    _join(index, mapping['files'], markers=True)
    artifacts = {INDEX_SOURCE: {'path': t.codec_ref(root, binding), **binding}}
    rows = [r for r in index['namedInputs'].values() if r['basis'] == 'proof-evidence']
    rows += list(index['sourceExportCopies'].values())
    rows += [e['candidate'] for e in index['entries'].values()]
    for row in rows:
        require(row['source'].startswith(PREFIX + '/'), 'cache artifact escapes owned subtree')
        path = t.codec_ref(root, row)
        bound = {'path': path, 'source': row['source'], 'sha256': row['sha256'], 'bytes': row['bytes']}
        prior = artifacts.setdefault(row['source'], bound)
        require(prior == bound, 'portable artifact identity collision')
    return artifacts


def collect(root, binding, mapping):
    with (contextlib.nullcontext() if t._codec_closure is not None else t.codec_immutable_closure()):
        return _collect(root, binding, mapping)


def _load_cache(path, sourceRows):
    """Pipeline bootstrap; callers still decode and run their fresh full gates."""
    path = Path(path).resolve()
    require(path.as_posix().endswith('/' + INDEX_SOURCE), 'cache index must retain portable suffix')
    root = path.parents[3]
    pin = t.codec_stamp(path)
    binding = {'source': INDEX_SOURCE, 'sha256': pin[0], 'bytes': pin[1]}
    index = _index(root, binding)
    require(index.get('nativeReplay', {}).get('passed') is True, 'cache preparation did not finish native replay')
    _join(index, sourceRows)
    entries = {}
    for sha, entry in index['entries'].items():
        candidate = t.codec_ref(root, entry['candidate'])
        entries[sha] = {'candidatePath': candidate, 'candidateSHA256': entry['candidate']['sha256'],
            'sourceSHA256': sha, 'proofSHA256': entry['proofSHA256'], 'row': copy.deepcopy(entry['row'])}
    return {'binding': binding, 'entries': entries}


def load_cache(path, sourceRows):
    with (contextlib.nullcontext() if t._codec_closure is not None else t.codec_immutable_closure()):
        return _load_cache(path, sourceRows)


def _rename(value, names):
    if isinstance(value, dict):
        return {names.get(k, k): _rename(v, names) for k, v in value.items()}
    if isinstance(value, list):
        return [_rename(v, names) for v in value]
    return names.get(value, value) if isinstance(value, str) else value


def _page_capsule(g, state, resource, proof, refs):
    """Small explicit input selection using the existing capsule conventions.

    Unlike the whole-corpus constructor, this retains only consumed page bytes.
    Original mapping/BEFORE/receipt JSON stays exact.  BEFORE is provenance only;
    no complete historical physical-input closure or AFTER is manufactured.
    """
    paths, inputs, by_path = {}, {}, {}
    def add(path, pin=None, basis='proof-evidence', source=None):
        path = Path(path).resolve()
        identity = t.codec_stamp(path, pin)
        key = str(path).casefold()
        if key in by_path:
            name = by_path[key]
            require(inputs[name]['sha256'] == identity[0], 'page input alias changed bytes')
            return name
        name = 'input' + str(len(paths)).zfill(6)
        paths[name] = path
        inputs[name] = {'basis': basis, 'source': source or PREFIX + '/raw/' + name,
            'sha256': identity[0], 'bytes': identity[1]}
        by_path[key] = name
        return name
    recipe = state['recipe']
    source_names = {name: add(path, SOURCE_BINDINGS[name])
        for name, path in state['source_paths'].items()}
    contexts = {path: add(state['baseline'] / 'art' / path, pin,
        basis='baseline-art', source=path) for path, pin in state['records'].items()}
    recipe_inputs = {name: add(path, recipe['namedInputs'][name]['sha256'])
        for name, path in state['named'].items()}
    inputs[recipe_inputs['baselineIndex']].update(basis='baseline-index', source='index.json')
    recipe_name = add(refs['recipe'], RECIPE_SHA256)
    build_path = Path(recipe['fitter']['buildReceipt'])
    build_name = add(build_path, recipe['fitter']['buildReceiptSHA256'])
    build = t.codec_read(build_path)
    fitter_paths = {recipe['fitter']['buildReceipt']: {'sha256': recipe['fitter']['buildReceiptSHA256']}}
    for category in ('sourceBefore', 'toolchainBefore', 'artifacts', 'capturedExplicitCompileProject'):
        require(not set(fitter_paths) & set(build[category]), 'fitter inventory collision')
        fitter_paths.update(build[category])
    fitter_inputs = {path: add(path, row['sha256']) for path, row in fitter_paths.items()}
    for path in build['sourceBefore']:
        inputs[fitter_inputs[path]].update(basis='source-export',
            source=t.REL + '/conversion/fast_bc7_fitter/' + Path(path).name)
    encoder_pin = add(state['sources'] / 'encoder-pin.json')
    inputs[encoder_pin].update(basis='source-export', source=t.REL + '/conversion/encoder-pin.json')
    encoder = add(recipe['encoder']['path'])
    outputs = {relative: add(state['output'] / relative, descriptor['sha256'])
        for relative, descriptor in resource['files'].items()}
    job_prefix = 'jobs/' + proof['source']['sha256']
    geometry = next(row for row in state['initial']['files'] if row['source'] == proof['source']['path'])
    dds_bytes = 148 + geometry['width'] * geometry['height']
    require(4 <= geometry['width'] <= 4096 and 4 <= geometry['height'] <= 4096,
        'official page dimensions exceed native cap')
    for option in proof['officialPool']:
        name = outputs[job_prefix + '/' + t.codec_relative(option['archive'])]
        require(option['container'] == 'zip' and option['member'] == 'payload.dds'
            and option['payload_bytes'] == dds_bytes and inputs[name]['bytes'] <= dds_bytes + 65536,
            'official ZIP bound differs before directory read')
        with zipfile.ZipFile(paths[name]) as archive:
            entry = archive.getinfo('payload.dds')
            require(len(archive.infolist()) == 1, 'official ZIP member count differs')
            inputs[name].update(storage='zip', member='payload.dds', crc32=entry.CRC,
                ddsSHA256=option['payload_sha256'], ddsBytes=option['payload_bytes'],
                headerSHA256=proof['candidate']['headerSHA256'])
    initial_options = {}
    for option in proof['selectedOptions']:
        if option['kind'] != 'bound_initial_official_candidate':
            continue
        relative = option['path'].replace('\\', '/')
        require(relative == recipe['candidateInput'].rstrip('/') + '/' + geometry['target'],
            'selected original candidate path differs')
        path = t.secure(state['root'], relative)
        name = add(path, option['sha256'])
        inputs[name].update(t.codec_raw_binding(path, geometry))
        initial_options[relative] = name
    dependencies = {path: add(path, row['sha256'])
        for path, row in proof['dependencies']['files'].items()}
    require(all(inputs[name]['basis'] == 'proof-evidence' for name in dependencies.values()),
        'runtime dependency collides with source role')
    proof_name = outputs[job_prefix + '/receipt.json']
    generic = {'sources': source_names, 'recipe': recipe_name, 'recipeInputs': recipe_inputs,
        'cohorts': recipe_inputs['cohorts'], 'initialMapping': recipe_inputs['mapping'],
        'before': add(refs['before']), 'artInventory': add(refs['artInventory']),
        'encoderPin': encoder_pin, 'encoder': encoder, 'buildReceipt': build_name,
        'fitterInputs': fitter_inputs, 'contexts': contexts, 'outputs': outputs,
        'initialOptions': initial_options, 'jobPrefix': job_prefix,
        'sourceExport': add(refs['sourceExport']),
        'outputRelativeRoot': state['output'].relative_to(state['root']).as_posix()}
    package = {'kind': g.KIND, 'generic': generic, 'producerProof': proof_name,
        'baselineIndexSHA256': recipe['namedInputs']['baselineIndex']['sha256'],
        'dependencyInputs': {proof_name: dependencies}, 'namedInputs': inputs}
    return paths, inputs, package


def _index_bytes(index):
    raw = (json.dumps(index, separators=(',', ':')) + '\n').encode('utf-8')
    require(len(raw) <= 64 * 1024 ** 2, 'portable cache index exceeds metadata cap')
    return raw


def _recovery_inventory(output, declarations, supplementary, directories):
    observed_files, observed_dirs = set(), set()
    for path in output.rglob('*'):
        path = t.canonical_absolute(path)
        relative = path.relative_to(output).as_posix()
        if path.is_dir():
            observed_dirs.add(relative)
        else:
            require(path.is_file(), 'failed cache contains a nonordinary path: ' + relative)
            observed_files.add(relative)
    require(set(declarations) - supplementary <= observed_files <= set(declarations)
        and observed_dirs <= directories, 'failed cache file/directory membership differs from rederived original declarations')
    for target in sorted(observed_files):
        row = declarations[target]
        try:
            t.codec_stamp(t.secure(output, target), row['sha256'], row['bytes'])
        except RuntimeError as error:
            raise RuntimeError('Failed cache reuse ' + target + ': ' + str(error)) from error
    return observed_files, observed_dirs


def _pending_index(output, baseline, index, checkpoint, reserve, progress=None):
    # Refuse already oversized metadata before the complete native replay.
    preflight_bytes = len(_index_bytes(index))
    if progress is not None:
        progress({'event': 'colour-cache-index-preflight', 'compactBytes': preflight_bytes,
            'maximumBytes': 64 * 1024 ** 2})
    results = _verify(output, baseline, index, checkpoint, source_root=Path(__file__).resolve().parents[3],
        markers=False, progress=progress)
    index['nativeReplay'] = {'passed': True, 'pageCount': len(results),
        'frameVisits': sum(row['frameVisits'] for row in results.values()),
        'historicalWholeRunAccepted': False, 'historicalPrefixAccepted': False}
    raw = _index_bytes(index)
    t.ensure_space(output, 65 * 1024 ** 2, 'colour cache pending index', reserve_bytes=reserve)
    path = t.secure(output, PREFIX + '/index.pending.json')
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    pin = t.codec_stamp(path)
    return path, {'source': INDEX_SOURCE, 'sha256': pin[0], 'bytes': pin[1]}


def _prepare(spec_path, output, reuse_failed_path=None, progress=None):
    """Return a pending index; publication waits for actual immutable closure."""
    t.codec_stamp(Path(spec_path))
    spec = t.codec_read(Path(spec_path))
    require(spec.get('schema') == 'troop_dds_colour_cache_prepare/1' and set(spec['refs']) == REF_NAMES,
        'complete Root-bound cache preparation spec required')
    budget = spec['maximumAdditionalBytes']
    require(type(budget) is int and 0 < budget <= 1024 ** 4, 'explicit bounded cache storage budget required')
    output = Path(output).resolve()
    require(output.parent.is_dir() and (not output.exists() if reuse_failed_path is None else output.is_dir()),
        'fresh cache output or explicitly qualified failed preparation required')
    recovery = None
    if reuse_failed_path is not None:
        t.codec_stamp(Path(reuse_failed_path))
        recovery = t.codec_read(Path(reuse_failed_path))
        require(recovery.get('schema') == 'troop_dds_colour_cache_failed_prepare_recovery/1'
            and recovery.get('approvedByRoot') is True, 'exact Root failed-preparation recovery required')
        require(set(recovery['refs']) == {'execution', 'stderr', 'helper', 'transaction', 'sourceExport', 'args', 'spec'},
            'complete original failed-preparation references required')
        recovered_refs = {}
        for name, row in recovery['refs'].items():
            require(set(row) == {'path', 'sha256', 'bytes'}, 'exact original failure raw reference required')
            path = Path(row['path']).resolve()
            t.codec_stamp(path, row['sha256'], row['bytes'])
            recovered_refs[name] = path
        failed = t.codec_read(recovered_refs['execution'])
        audit, popen = failed['handleAudit'], failed['popenClose']
        require(failed.get('schema') == 'root_direct_entry_contained_execution/1' and failed.get('passed') is False
            and type(failed.get('exitCode')) is int and failed['exitCode'] == 1
            and failed.get('ownedJobActiveZero') is True and failed.get('cleanupErrors') == []
            and failed.get('logErrors') == [] and failed.get('logsExceeded') is False
            and failed.get('declaredInputsStableBeforeAndAfter') is True
            and audit.get('passed') is True and audit.get('closureComplete') is True
            and audit.get('recordingFailed') is False and audit.get('errors') == []
            and audit['acquiredCount'] == audit['closedCount'] == audit['closeAttemptCount']
            and len(audit['rawCloseHandleResults']) == audit['acquiredCount']
            and all(type(v) is int and v == 1 for v in audit['rawCloseHandleResults'])
            and popen.get('passed') is True and type(popen.get('rawCloseHandleResult')) is int
            and popen['rawCloseHandleResult'] == 1, 'original failed execution did not close safely')
        old_export = t.codec_read(recovered_refs['sourceExport'])
        require(recovered_refs['helper'] == Path(old_export['export']).resolve() / HELPER_SOURCE
            and old_export['sourceBindings'][HELPER_SOURCE] == recovery['refs']['helper']['sha256']
            and recovered_refs['transaction'] == recovered_refs['helper'].with_name('transaction.py')
            and old_export['sourceBindings'][t.REL + '/release/transaction.py'] == recovery['refs']['transaction']['sha256']
            and failed['sourceCommit'] == old_export['sourceCommit'] and failed['entryRelative'] == HELPER_SOURCE,
            'original genuine failed helper/host export differs')
        require(recovered_refs['spec'] == Path(spec_path).resolve()
            and failed['sourceManifest'] == {key: recovery['refs']['sourceExport'][key] for key in ('path', 'sha256')}
            and failed['argsJSON'] == {key: recovery['refs']['args'][key] for key in ('path', 'sha256')},
            'original failed preparation binding differs')
        arguments = t.codec_read(recovered_refs['args'])
        require(len(arguments) == 5 and arguments[:2] == ['prepare', '--spec'] and arguments[3] == '--out'
            and Path(arguments[2]).resolve() == Path(spec_path).resolve()
            and Path(arguments[4]).resolve() == output, 'original failed preparation argv differs')
        require('Codec bound file length differs before hashing' in recovered_refs['stderr'].read_text(encoding='utf-8')
            and not (output / INDEX_SOURCE).exists()
            and not (output / (PREFIX + '/index.pending.json')).exists(), 'only the preserved pre-index portability failure is reusable')
    refs, captured = {}, {}
    for name, row in spec['refs'].items():
        require(set(row) == {'path', 'sha256', 'bytes'}, 'exact Root path/hash/bytes ref required')
        path = Path(row['path']).resolve()
        t.codec_stamp(path, row['sha256'], row['bytes'])
        if name in CLOSED_PINS:
            require(row['sha256'] == CLOSED_PINS[name], 'fixed closed retirement evidence differs')
        refs[name], captured[name] = path, row
    require(captured['recipe']['sha256'] == RECIPE_SHA256
        and captured['checkpoint']['sha256'] == CHECKPOINT_SHA256
        and captured['artInventory']['sha256'] == ART_INVENTORY_SHA256
        and refs['ledger'].parent == refs['checkpoint'].parent, 'historical recipe/checkpoint/location differs')
    recipe, checkpoint = t.codec_read(refs['recipe']), t.codec_read(refs['checkpoint'])
    _fixed(recipe)
    rows = _rows(checkpoint)
    retirement = t.codec_read(refs['retirement'])
    require(retirement.get('passed') is True and retirement.get('producerWrapperFinallyBypassed') is True
        and retirement.get('producerOrWrapperCleanupAccepted') is False
        and retirement.get('nativeOrWholeRunAccepted') is False,
        'closed retirement boundary differs')
    old_output, baseline = refs['checkpoint'].parent, Path(spec['baseline']).resolve()
    source_root, work = Path(spec['sourceRoot']).resolve(), Path(recipe['outputRoot']).resolve()
    for protected in (old_output, baseline, source_root, Path(__file__).parent.resolve()):
        require(not output.is_relative_to(protected) and not protected.is_relative_to(output),
            'cache output overlaps a protected historical or source directory')
    sources = {name: source_root / name for name in SOURCE_BINDINGS}
    for name, pin in SOURCE_BINDINGS.items():
        t.codec_stamp(sources[name], pin)
    named = {name: t.secure(work, row['source']) for name, row in recipe['namedInputs'].items()}
    for name, row in recipe['namedInputs'].items():
        t.codec_stamp(named[name], row['sha256'])
    initial = t.codec_read(named['mapping'])
    inventory = t.codec_read(refs['artInventory'])
    records = inventory.get('files', inventory)
    require(type(records) is dict, 'original art inventory map required')
    g = _guard()
    # Bounds need the complete original metadata, but never need all DDS bytes.
    planning_paths = {**sources, **named, 'artInventory': refs['artInventory']}
    class PlanningEvidence:
        generic = {'sources': {name: name for name in sources}}
        def read(self, role):
            return t.codec_read(planning_paths[role])
        def named(self, role):
            return planning_paths[role]
        def original(self, relative, pin):
            path = t.secure(baseline / 'art', relative)
            t.codec_stamp(path, pin)
            return path
    bounds, jobs, scopes = g.batch_phase_bounds(PlanningEvidence(), recipe, initial, final=None)
    publication_bound = _function(sources['corpus_producer.py'], 'resource_phase_bounds', {
        'EVENT_ALLOWANCE': 8 * 1024 ** 2, 'FRAME_ROW_MAXIMUM_BYTES': 16384,
        'BATCH_RECIPE_SCHEMA': 'troop_dds_corpus_repair_recipe/3',
        'require': require, 'Path': Path, 'json': json, 'math': math})
    proofs = {}
    for sha, row in rows.items():
        proof_path = t.secure(old_output, row['corpusRepair']['proof'])
        t.codec_stamp(proof_path, row['corpusRepair']['proofSHA256'])
        proof = t.codec_read(proof_path)
        proofs[sha] = proof
        bounds[('page_publish', sha, None)] = publication_bound('page_publish',
            {'recipe': recipe}, jobs[sha], publication=proof['publicationSelection'])
    proxy = SimpleNamespace(**g.__dict__)
    proxy.batch_phase_context = lambda row, scope, mutable: g.batch_phase_context(row, scope, mutable, maximum_records=512)
    parser = _module(Path(__file__).parent / 'continuation' / 'prefix_ledger.py')
    bindings = {'sourceCommit': SOURCE_COMMIT, 'recipeSHA256': RECIPE_SHA256,
        'sourceBindingsSHA256': g.resource_digest(SOURCE_BINDINGS),
        'fitterBindingSHA256': g.resource_digest(recipe['fitter'])}
    resource = parser.batch_resource_prefix_ledger(proxy, refs['ledger'], recipe,
        bindings, bounds, scopes, cutoffBytes=CUTOFF_BYTES, cutoffSHA256=CUTOFF_SHA256)
    portable = _module(Path(__file__).with_name('continuation_portable_capsule.py'))
    global_inputs, declarations, entries, source_copies = {}, {}, {}, {}
    supplementary = set()
    def add(path, pin=None, length=None):
        path = Path(path).resolve()
        identity = t.codec_stamp(path, pin, length)
        target = PREFIX + '/inputs/' + identity[0] + '-' + str(identity[1]) + '.bin'
        role = 'r' + t.digest({'basis': 'proof-evidence', 'source': target, 'sha256': identity[0], 'bytes': identity[1]})
        global_inputs[role] = {'basis': 'proof-evidence', 'source': target, 'sha256': identity[0], 'bytes': identity[1]}
        declarations[target] = {'path': path, **global_inputs[role]}
        return role
    ref_roles = {name: add(path, captured[name]['sha256'], captured[name]['bytes']) for name, path in refs.items()}
    ref_roles['preparationSpec'] = add(Path(spec_path))
    if recovery is not None:
        recovery_roles = {name: add(path, recovery['refs'][name]['sha256'], recovery['refs'][name]['bytes'])
            for name, path in recovered_refs.items()}
        recovery_roles['recoveryBinding'] = add(Path(reuse_failed_path))
        supplementary.update(global_inputs[name]['source'] for name in recovery_roles.values()
            if name != ref_roles['preparationSpec'])
    for sha, row in rows.items():
        proof = proofs[sha]
        needed = {row['source'], *(a['context']['frameContext']['table'] for a in proof['aliases'])}
        needed.update(path for path in records if path.endswith('/frames.tsv'))
        page_records = {path: records[path]['sha256'] for path in needed}
        job_prefix = 'jobs/' + sha + '/'
        leaves = {'receipt.json', proof['frameReport']['source'], proof['physicalEncoderInput']['source'],
            proof['nativeChoiceGrid']['source'], proof['ownedSelectedBlocks']['source']}
        leaves.update(option['archive'] for option in proof['officialPool'])
        outputs = {job_prefix + t.codec_relative(leaf) for leaf in leaves}
        for option in proof['selectedOptions']:
            if option['kind'] == 'owned_mode4_5':
                outputs.add(option['fitInputTrace']['input']['storage']['source'])
        selected_resource = dict(resource, files={path: resource['files'][path] for path in outputs})
        state = {'source_paths': sources, 'recipe': recipe, 'baseline': baseline,
            'records': page_records, 'named': named, 'recipe_path': refs['recipe'],
            'sources': source_root, 'root': work, 'initial': initial, 'output': old_output}
        raw_paths, raw_inputs, package = _page_capsule(g, state, selected_resource, proof, refs)
        inputs, copies = portable._portable_inputs(t, raw_paths, raw_inputs, 'colour-cache')
        rename = {name: 'r' + t.digest(descriptor) for name, descriptor in inputs.items()}
        for name, descriptor in inputs.items():
            role = rename[name]
            require(role not in global_inputs or global_inputs[role] == descriptor, 'input identity collision')
            global_inputs[role] = descriptor
            if descriptor['basis'] == 'source-export':
                stored = {'source': PREFIX + '/source-export/' + descriptor['sha256'] + '-' + str(descriptor['bytes']) + '.bin',
                    'sha256': descriptor['sha256'], 'bytes': descriptor['bytes']}
                require(role not in source_copies or source_copies[role] == stored, 'historical source storage collision')
                source_copies[role] = stored
                declaration = {'path': raw_paths[name], **stored}
                require(stored['source'] not in declarations or declarations[stored['source']] == declaration,
                    'historical source copy collision')
                declarations[stored['source']] = declaration
                supplementary.add(stored['source'])
        for declaration in copies:
            prior = declarations.setdefault(declaration['source'], declaration)
            require(prior == declaration, 'portable copy collision')
        package.pop('namedInputs')
        package.pop('sourceAuthority', None)
        package = _rename(package, rename)
        candidate = {'source': PREFIX + '/candidates/' + sha + '.dds', 'sha256': row['newSHA256'],
            'bytes': 148 + row['payloadBytes']}
        declarations[candidate['source']] = {'path': old_output / 'jobs' / sha / proof['candidate']['source'], **candidate}
        entries[sha] = {'row': copy.deepcopy(row), 'sourceSHA256': sha,
            'proofSHA256': row['corpusRepair']['proofSHA256'], 'candidate': candidate,
            'package': package, 'inputNames': sorted(set(rename.values()) | set(ref_roles.values()))}
    # One MiB rounding is conservative on both the C: and D: allocation units.
    # Directory slots and the maximum index size are reserved before writing.
    unit = 1024 ** 2
    directories = {PREFIX}
    for target in declarations:
        directories.update(parent.as_posix() for parent in Path(target).parents if parent != Path('.'))
    planned = sum(max(unit, ((row['bytes'] + unit - 1) // unit) * unit)
        for row in declarations.values()) + len(directories) * unit + 65 * unit
    reserve = max(20 * 1024 ** 3, recipe['diskPolicy']['reserveBytes'])
    require(planned <= budget, 'conservative allocated cache output exceeds explicit budget')
    if recovery is None:
        t.ensure_space(output.parent, planned, 'colour cache complete output', reserve_bytes=reserve)
        output.mkdir()
    else:
        observed_files, observed_dirs = _recovery_inventory(output, declarations, supplementary, directories)
        additional = sum(max(unit, ((declarations[target]['bytes'] + unit - 1) // unit) * unit)
            for target in set(declarations) - observed_files) + len(directories - observed_dirs) * unit + 65 * unit
        t.ensure_space(output, additional, 'colour cache recovery new sidecars/index only', reserve_bytes=reserve)
    for target, declaration in sorted(declarations.items()):
        source = Path(declaration['path'])
        t.codec_stamp(source, declaration['sha256'], declaration['bytes'])
        destination = t.secure(output, target)
        if recovery is not None and destination.exists():
            t.codec_stamp(destination, declaration['sha256'], declaration['bytes'])
            continue
        allocated = max(unit, ((declaration['bytes'] + unit - 1) // unit) * unit)
        t.ensure_space(output, allocated + unit, 'colour cache immutable copy', reserve_bytes=reserve)
        destination.parent.mkdir(parents=True, exist_ok=True)
        with source.open('rb') as src, destination.open('xb') as dst:
            shutil.copyfileobj(src, dst, 1024 * 1024)
        t.codec_stamp(destination, declaration['sha256'], declaration['bytes'])
    own = t.codec_stamp(Path(__file__))
    consumers = {}
    for name, relative in CONSUMER_SOURCES.items():
        pin = t.codec_stamp(Path(__file__).parent / relative)
        consumers[name] = {'source': t.REL + '/release/' + relative, 'sha256': pin[0], 'bytes': pin[1]}
    index = {'schema': SCHEMA, 'authority': {'sourceCommit': SOURCE_COMMIT,
        'recipeSHA256': RECIPE_SHA256, 'sourceBindings': SOURCE_BINDINGS,
        'checkpointSHA256': CHECKPOINT_SHA256, 'cutoffBytes': CUTOFF_BYTES,
        'cutoffSHA256': CUTOFF_SHA256, 'maximumBatchRecords': 512},
        'helperSource': {'source': HELPER_SOURCE, 'sha256': own[0], 'bytes': own[1]},
        'consumerSources': consumers,
        'historicalWholeRunAccepted': False, 'historicalPrefixAccepted': False,
        'refs': ref_roles, 'namedInputs': global_inputs, 'entries': entries, 'sourceExportCopies': source_copies,
        'diskBudget': {'maximumAdditionalBytes': budget, 'conservativeAllocatedBytes': planned,
            'allocationAccountingUnitBytes': unit, 'reserveBytes': reserve}}
    if recovery is not None:
        index['recoveredFailedPreparation'] = {'refs': recovery_roles, 'oldExecutionAcceptedAsSuccess': False,
            'existingPayloadsRehashed': len(observed_files), 'payloadCopiesRepeated': 0,
            'conservativeAdditionalAllocatedBytes': additional}
    return _pending_index(output, baseline, index, checkpoint, reserve, progress)


def prepare(spec_path, output, *, reuse_failed_path=None, progress=None):
    """Publish only after the real read-sharing closure has successfully closed."""
    require(t._codec_closure is None, 'prepare must own its publication closure')
    with t.codec_immutable_closure():
        pending, binding = _prepare(spec_path, output, reuse_failed_path, progress)
    target = t.secure(Path(output).resolve(), INDEX_SOURCE)
    require(not target.exists(), 'cache index publication would overwrite a file')
    pending.replace(target)
    t.codec_stamp(target, binding['sha256'], binding['bytes'])
    return binding


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    command = commands.add_parser('prepare')
    command.add_argument('--spec', required=True)
    command.add_argument('--out', required=True)
    command.add_argument('--reuse-failed-preparation')
    command.add_argument('--progress', action='store_true', help='Flush bounded JSONL preflight/page counts; no acceptance claim')
    args = parser.parse_args()
    progress = (lambda row: print(json.dumps(row, separators=(',', ':')), flush=True)) if args.progress else None
    print(json.dumps(prepare(args.spec, args.out, reuse_failed_path=args.reuse_failed_preparation,
        progress=progress), sort_keys=True))


if __name__ == '__main__':
    main()
