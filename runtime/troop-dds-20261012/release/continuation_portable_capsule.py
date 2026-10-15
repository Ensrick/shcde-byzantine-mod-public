"""SOURCE-ONLY proposed portable page metadata constructor.

The returned declarations have NOT copied/materialized files or passed a native,
quality, complete-corpus, release or installation gate. An existing artifact
copier must materialize every declaration and the separate common envelope;
the new continuation consumer must then verify their actual locked bytes.
This helper performs no filesystem reads/writes, imports, decoding or launches.
Original producer proof/receipt bytes and their private correspondence keys are
not changed. Ordinary /3 acceptance is neither implemented nor relaxed here.
"""
import copy
import hashlib
import re
from pathlib import Path


def _require(value, message):
    if not value:
        raise ValueError('Portable continuation capsule: ' + message)


def _hash(value):
    return isinstance(value, str) and re.fullmatch('[0-9a-f]{64}', value) is not None


def _source_path(value):
    _require(isinstance(value, (str, Path)), 'ordinary source path required')
    path = Path(value)
    _require(path.is_absolute() and '..' not in path.parts
             and 0 < len(str(path)) <= 32767, 'absolute lexical source path required')
    return path.as_posix()


def _portable_inputs(t, raw_paths, raw_inputs, target_prefix, forbidden_targets=()):
    """Pure normalization shared by page and common packages; no copying."""
    _require(type(raw_paths) is dict and type(raw_inputs) is dict
             and 0 < len(raw_paths) == len(raw_inputs) <= 100000
             and set(raw_paths) == set(raw_inputs), 'exact bounded raw role inventory required')
    t.codec_relative(target_prefix)
    _require(not target_prefix.startswith('evidence/codec/'),
             'target_prefix is the strict subtree beneath evidence/codec/')
    forbidden = set()
    for source in forbidden_targets:
        t.codec_relative(source)
        forbidden.add(source.casefold())
    portable_inputs, copies = {}, {}
    raw_identities, role_paths, portable_identities = {}, {}, {}
    for name, row in raw_inputs.items():
        _require(isinstance(name, str) and re.fullmatch('[A-Za-z][A-Za-z0-9_-]*', name),
                 'canonical input role required')
        _require(type(row) is dict and row.get('basis') in (
            'baseline-art', 'baseline-index', 'source-export', 'proof-evidence')
            and _hash(row.get('sha256')) and type(row.get('bytes')) is int
            and 0 <= row['bytes'] <= 1024 ** 4, 'exact immutable input descriptor required')
        t.codec_relative(row['source'])
        path = _source_path(raw_paths[name])
        path_key = path.casefold()
        raw_identity = (path, row['sha256'], row['bytes'])
        if path_key in raw_identities:
            _require(raw_identities[path_key] == raw_identity,
                     'raw source case/hash/length alias drift')
            _require(role_paths[path_key] == row, 'same raw path has conflicting role attributes')
        else:
            raw_identities[path_key], role_paths[path_key] = raw_identity, copy.deepcopy(row)
        portable = copy.deepcopy(row)
        if row['basis'] == 'proof-evidence':
            _require(row['source'].startswith('evidence/codec/'),
                     'raw proof role is outside proof namespace')
            # Always include private-path identity: the target must stay equal
            # across independent page/common subsets, not just role ordering.
            filename = row['sha256'] + '-' + str(row['bytes']) + '-' + hashlib.sha256(path.encode('utf-8')).hexdigest()
            target = 'evidence/codec/' + target_prefix + '/inputs/' + filename + '.bin'
            t.codec_relative(target)
            _require(target.casefold() not in forbidden, 'portable input collides with common envelope')
            portable['source'] = target
            declaration = {'path': path, 'source': target, 'sha256': row['sha256'], 'bytes': row['bytes']}
            if target in copies:
                _require(copies[target] == declaration,
                         'portable content/private-path target collision')
            else:
                copies[target] = declaration
        elif row['basis'] == 'baseline-index':
            _require(row['source'] == 'index.json', 'baseline-index source differs')
        destination_key = (portable['basis'], portable['source'].casefold())
        if destination_key in portable_identities:
            _require(portable_identities[destination_key] == portable,
                     'portable artifact case/attribute/hash/length collision')
        else:
            portable_identities[destination_key] = copy.deepcopy(portable)
        portable_inputs[name] = portable
    _require(len({name.casefold() for name in portable_inputs}) == len(portable_inputs),
             'portable input role case alias')
    return portable_inputs, [copies[key] for key in sorted(copies)]



_HISTORICAL_COMMIT = '69fdbcf9cc4c522486a9c3aca10edcd774117a95'
_HISTORICAL_RECIPE = 'eabb7d3a02edf7630438cddc0c4c88d4760c1a1c8e5d744f17efd8a31230f19e'
_HISTORICAL_SOURCES = {
    'block_codec.py': '895009f4af7698e00c1b283ed222c5f821a8f6a905ba8bf1901a73d2ad424a50',
    'block_select.py': 'a5e10d369e4dba04e3a91acb3b4ed737f8c6744e42ea9df6707bf1fdeed4f568',
    'corpus_engine.py': '92f4f28c94bddb25de728847bb56f222884b1f2dbabf6e5cb00ee71ae8105c43',
    'corpus_producer.py': '7493baea943b8ac8eac18dbc62822a7d53a616255065c234e8c855055b849c07',
    'corpus_repair.py': 'b96e49d20efded9a3beaffec643f8c3db8427d62d0841d40a103a310c7af8cfe',
    'corpus_resource.py': '4c94b4614e1f5dede38b23ad633a89c6d26b5957328d5319294adbdc4e260764',
    'pipeline.py': 'c1b223ba1a96ef3e7250795987875200d0dc26fc34a85507718e7d18ff89cb71',
    'quality.py': '325b16559ba9a57d33f0f078b1391afbe42e03c28a5742ee888d3def029fa492'}
_SUCCESSOR_SOURCES = frozenset({'corpus_engine.py', 'corpus_producer.py', 'corpus_resource.py'})
_FRESH_COMMIT = '5eb143c79c7dc86dc61fe1a6829447ecdd30d315'  # HOLD: genuine conditional512 commit is not yet admitted.
_FRESH_SOURCES = {**_HISTORICAL_SOURCES,
    'corpus_engine.py': '5be6db6e91ef679154e10289dcb0b2ef6c34feda4ccf32cb21822e170827cccb',
    'corpus_producer.py': '324bbe2b9b174154950078ea5177f3453a422200ca1ca6ca28cd6312c8897313',
    'corpus_resource.py': '53573c3ccb1a38110ac5ee5cea43e94b057eca9fb2b8986489c5fe6139a95443'}


def _source_authority(t, raw_paths, raw_inputs, raw_package, expected, field):
    """Validate caller-selected authority declarations; do not choose or read one.

    The trusted caller derives expected from independently admitted manifest
    membership. Equality here does not validate the actual export receipt body;
    the separate locked-byte continuation reader owns that semantic check.
    """
    _require(type(expected) is dict and set(expected) == {
        'origin', 'sourceCommit', 'recipeSHA256', 'sourceBindings', 'sourceExport'},
        'exact independently selected source authority required')
    origin, bindings, export = expected['origin'], expected['sourceBindings'], expected['sourceExport']
    _require(type(origin) is str and origin in ('historical', 'fresh')
             and type(expected['sourceCommit']) is str
             and re.fullmatch('[0-9a-f]{40}', expected['sourceCommit']) is not None
             and expected['sourceCommit'] != '0' * 40
             and _hash(expected['recipeSHA256'])
             and expected['recipeSHA256'] != '0' * 64,
             'non-null exact authority identity required')
    _require(type(bindings) is dict and set(bindings) == set(_HISTORICAL_SOURCES)
             and all(_hash(value) and value != '0' * 64 for value in bindings.values()),
             'exact eight-source authority map required')
    if origin == 'historical':
        _require(expected['sourceCommit'] == _HISTORICAL_COMMIT
                 and expected['recipeSHA256'] == _HISTORICAL_RECIPE
                 and bindings == _HISTORICAL_SOURCES,
                 'historical source69 authority differs')
    else:
        _require(expected['sourceCommit'] == _FRESH_COMMIT
                 and expected['recipeSHA256'] != _HISTORICAL_RECIPE
                 and bindings == _FRESH_SOURCES,
                 'fresh authority differs from exact reviewed commit/source identities')
    _require(type(export) is dict and set(export) == {'path', 'sha256', 'bytes'}
             and type(export['path']) is str and _hash(export['sha256'])
             and export['sha256'] != '0' * 64 and type(export['bytes']) is int
             and 0 < export['bytes'] <= 64 * 1024 ** 2,
             'exact non-null source export receipt reference required')
    _source_path(export['path'])
    _require(type(raw_paths) is dict and type(raw_inputs) is dict
             and raw_package.get(field) == expected,
             'raw declaration differs from independently selected source authority')
    generic = raw_package['generic']
    sources, export_role = generic.get('sources'), generic.get('sourceExport')
    _require(type(sources) is dict and set(sources) == set(bindings)
             and all(type(role) is str and role in raw_inputs for role in sources.values())
             and len(set(sources.values())) == len(bindings)
             and type(export_role) is str and export_role in raw_inputs
             and export_role in raw_paths and export_role not in sources.values(),
             'exact raw source/export receipt roles required')
    receipt = raw_inputs[export_role]
    _require(type(receipt) is dict and receipt.get('basis') == 'proof-evidence'
             and type(receipt.get('source')) is str
             and receipt['source'].startswith('evidence/codec/')
             and receipt.get('sha256') == export['sha256']
             and type(receipt.get('bytes')) is int and receipt['bytes'] == export['bytes']
             and _source_path(raw_paths[export_role]) == _source_path(export['path']),
             'actual raw export receipt descriptor/path differs')
    for filename, role in sources.items():
        row = raw_inputs[role]
        _require(type(row) is dict and row.get('sha256') == bindings[filename],
                 'actual raw executed-source identity differs: ' + filename)
        member = t.REL + '/conversion/' + filename
        if origin == 'historical' and filename in _SUCCESSOR_SOURCES:
            _require(row.get('basis') == 'proof-evidence'
                     and type(row.get('source')) is str
                     and row['source'].startswith('evidence/codec/')
                     and row.get('historicalSourceExport') == {
                         'sourceCommit': _HISTORICAL_COMMIT,
                         'receiptSHA256': export['sha256'], 'member': member},
                     'historical producer/resource export provenance differs: ' + filename)
        else:
            _require(row.get('basis') == 'source-export' and row.get('source') == member
                     and 'historicalSourceExport' not in row,
                     'actual source-export member differs: ' + filename)


def portable_capsule(t, raw_paths, raw_inputs, raw_package, item,
                     baseline_index_sha, gates, common_ref, target_prefix, *,
                     expected_authority=None):
    """Return an unmaterialized codec package and exact immutable copy plan.

    common_ref is exactly {source, sha256, bytes}, under evidence/codec/. The
    caller is responsible for supplying and separately copying that real common
    envelope. copy_declarations contain {path, source, sha256, bytes}; path is the
    unchanged absolute raw source, source is its exact relative artifact target.
    expected_authority is an optional trusted, independently chosen tuple. Its
    absence preserves the strict source69 /1 route. Its presence selects /2 and
    must match raw sourceAuthority, eight source roles and the export receipt.
    Only identical raw path/hash/length references may deduplicate. Every proof
    input receives a deterministic private-path SHA suffix, stable across page
    and common subsets; no original identity is collapsed or rewritten.
    """
    _require(type(raw_package) is dict and raw_package.get('namedInputs') == raw_inputs
             and raw_package.get('kind') == 'corpus-native-bc7-repair',
             'unchanged raw native-page capsule required')
    _require(type(raw_package.get('generic')) is dict
             and 'continuation' not in raw_package, 'unwrapped raw generic page required')
    sources = raw_package['generic'].get('sources')
    _require(type(sources) is dict, 'explicit raw producer source roles required')
    producer_role = sources.get('corpus_producer.py')
    _require(isinstance(producer_role, str) and type(raw_inputs) is dict
             and producer_role in raw_inputs, 'actual raw producer role absent')
    producer_input = raw_inputs[producer_role]
    if expected_authority is None:
        _require(type(producer_input) is dict and producer_input.get('basis') == 'source-export'
                 and producer_input.get('source') == t.REL + '/conversion/corpus_producer.py'
                 and producer_input.get('sha256') == '7493baea943b8ac8eac18dbc62822a7d53a616255065c234e8c855055b849c07',
                 'fixed source69 producer role differs')
    else:
        _source_authority(t, raw_paths, raw_inputs, raw_package,
                          expected_authority, 'sourceAuthority')
    _require('producerSource' not in raw_package or raw_package['producerSource'] == producer_role,
             'top-level producer source role drifts from actual raw source')
    _require(type(item) is dict and item.get('role') in ('colour', 'mask', 'white-companion')
             and _hash(item.get('oldSHA256')) and _hash(item.get('newSHA256')),
             'exact mapped page source/candidate identity required')
    t.codec_relative(item['source'])
    _require(_hash(baseline_index_sha) and type(gates) is dict and gates,
             'exact original baseline and gate settings required')
    _require(type(common_ref) is dict and set(common_ref) == {'source', 'sha256', 'bytes'}
             and _hash(common_ref['sha256']) and type(common_ref['bytes']) is int
             and 0 < common_ref['bytes'] <= 64 * 1024 ** 2,
             'exact bounded common-envelope reference required')
    t.codec_relative(common_ref['source'])
    _require(common_ref['source'].startswith('evidence/codec/'),
             'common envelope must be actual proof evidence')
    identity = {'schema': 'troop_dds_codec_provenance/1', 'source': item['source'],
                'sourceSHA256': item['oldSHA256'], 'role': item['role'],
                'candidateSHA256': item['newSHA256'], 'baselineIndexSHA256': baseline_index_sha,
                'gateSettings': copy.deepcopy(gates), 'gateSettingsSHA256': t.digest(gates)}
    for key, expected in identity.items():
        _require(key not in raw_package or raw_package[key] == expected,
                 'raw package identity/gate field drift: ' + key)
    package = copy.deepcopy(raw_package)
    portable_inputs, copies = _portable_inputs(t, raw_paths, raw_inputs, target_prefix,
                                              (common_ref['source'],))
    _require(all(row['sha256'] == baseline_index_sha for row in portable_inputs.values()
                 if row['basis'] == 'baseline-index'), 'baseline-index identity differs')
    package.update(identity)
    package['producerSource'] = producer_role
    package['namedInputs'] = portable_inputs
    package['continuation'] = {'schema': 'troop_dds_continuation_page_portable/1',
        'common': copy.deepcopy(common_ref), 'historicalWholeRunAccepted': False,
        'ordinaryV3Acceptance': False}
    if expected_authority is not None:
        package['continuation']['schema'] = 'troop_dds_continuation_page_portable/2'
        package['continuation']['sourceAuthority'] = copy.deepcopy(expected_authority)
    # All generic roles, logical output names, private command roots and actual
    # source/dependency correspondence keys retain their original values.
    _require(package['generic'] == raw_package['generic']
             and package.get('dependencyInputs') == raw_package.get('dependencyInputs')
             and package.get('bindingInputs') == raw_package.get('bindingInputs'),
             'private correspondence or logical producer namespace changed')
    for key in ('producerProof', 'producerSource'):
        if key in package:
            _require(package[key] in portable_inputs, 'unknown raw producer role: ' + key)
    return package, copies


def portable_common(t, raw_paths, raw_inputs, raw_common, target_prefix, *,
                    expected_fresh_authority=None):
    """Return unmaterialized common metadata; no closure document is invented.

    The caller supplies all seven continuationRoles and the separate original
    privatePathRoles, historicalOutputs and importCertificates maps. This helper
    validates references and portability only. An explicitly supplied trusted
    expected_fresh_authority selects /2 and must equal raw freshAuthority; None
    retains the original /1 route. The continuation reader owns
    their exact semantic/source/resource/certificate checks after materialization.
    """
    schema = 'troop_dds_continuation_common_evidence/1'
    if expected_fresh_authority is not None:
        schema = 'troop_dds_continuation_common_evidence/2'
    _require(type(raw_common) is dict and type(raw_inputs) is dict
             and raw_common.get('namedInputs') == raw_inputs
             and raw_common.get('kind') == 'corpus-native-bc7-repair'
             and type(raw_common.get('generic')) is dict
             and ('schema' not in raw_common or raw_common['schema'] == schema),
             'explicit raw common native capsule required')
    if expected_fresh_authority is not None:
        _source_authority(t, raw_paths, raw_inputs, raw_common,
                          expected_fresh_authority, 'freshAuthority')
        _require(expected_fresh_authority['origin'] == 'fresh',
                 'common v2 requires independently selected fresh authority')
    required_roles = {'manifest', 'nativeValidation', 'innerClosure', 'historicalSourceClosure',
                      'parentCertificate', 'registryAudit', 'parentAdmission'}
    roles = raw_common.get('continuationRoles')
    _require(type(roles) is dict and set(roles) == required_roles,
             'exact explicitly supplied continuation common roles required')
    for name, role in roles.items():
        _require(isinstance(role, str) and role in raw_inputs,
                 'common role references absent input: ' + name)
    for field in ('privatePathRoles', 'historicalOutputs', 'importCertificates'):
        mapping = raw_common.get(field)
        _require(type(mapping) is dict and len(mapping) <= 100000,
                 'explicit bounded common correspondence map required: ' + field)
        seen = set()
        for key, role in mapping.items():
            _require(isinstance(key, str) and isinstance(role, str) and role in raw_inputs,
                     'common correspondence references absent input: ' + field)
            if field == 'privatePathRoles':
                normalized = _source_path(key).casefold()
            elif field == 'historicalOutputs':
                t.codec_relative(key)
                normalized = key.casefold()
            else:
                _require(_hash(key), 'import certificate requires exact source SHA256')
                normalized = key
            _require(normalized not in seen, 'common correspondence case/path alias: ' + field)
            seen.add(normalized)
    portable_inputs, copies = _portable_inputs(t, raw_paths, raw_inputs, target_prefix)
    common = copy.deepcopy(raw_common)
    common.update(schema=schema, namedInputs=portable_inputs)
    _require(all(common[field] == raw_common[field] for field in (
        'generic', 'continuationRoles', 'privatePathRoles', 'historicalOutputs', 'importCertificates')),
        'common private/logical correspondence changed')
    return common, copies
