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


def portable_capsule(t, raw_paths, raw_inputs, raw_package, item,
                     baseline_index_sha, gates, common_ref, target_prefix):
    """Return an unmaterialized codec package and exact immutable copy plan.

    common_ref is exactly {source, sha256, bytes}, under evidence/codec/. The
    caller is responsible for supplying and separately copying that real common
    envelope. copy_declarations contain {path, source, sha256, bytes}; path is the
    unchanged absolute raw source, source is its exact relative artifact target.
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
    _require(type(producer_input) is dict and producer_input.get('basis') == 'source-export'
             and producer_input.get('source') == t.REL + '/conversion/corpus_producer.py'
             and producer_input.get('sha256') == '7493baea943b8ac8eac18dbc62822a7d53a616255065c234e8c855055b849c07',
             'fixed source69 producer role differs')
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


def portable_common(t, raw_paths, raw_inputs, raw_common, target_prefix):
    """Return unmaterialized common metadata; no closure document is invented.

    The caller supplies all seven continuationRoles and the separate original
    privatePathRoles, historicalOutputs and importCertificates maps. This helper
    validates references and portability only. The continuation reader owns
    their exact semantic/source/resource/certificate checks after materialization.
    """
    schema = 'troop_dds_continuation_common_evidence/1'
    _require(type(raw_common) is dict and type(raw_inputs) is dict
             and raw_common.get('namedInputs') == raw_inputs
             and raw_common.get('kind') == 'corpus-native-bc7-repair'
             and type(raw_common.get('generic')) is dict
             and ('schema' not in raw_common or raw_common['schema'] == schema),
             'explicit raw common native capsule required')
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
