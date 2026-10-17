"""Source-only explicit continuation consumer; ordinary /3 is untouched.

Uses the same aggregate/verify_package interfaces as the committed native guard.
No source, process, encoder, decoder or filesystem action runs at import time.
The captured release reader must configure exact committed source capabilities;
packages and every byte-copy declaration must already be materialized. This is
not an executable entry and no continuation/release acceptance is established.
"""
import copy
import re
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

INDEX_SCHEMA = 'troop_dds_continuation_native_release_evidence/1'
COMMON_SCHEMA = 'troop_dds_continuation_common_evidence/1'
PAGE_SCHEMA = 'troop_dds_continuation_page_portable/1'
KIND = 'corpus-native-bc7-repair'  # Native page proofs themselves stay unchanged.
COUNTS = {'mapped_paths': 983, 'source_sha_groups': 817,
          'failed_source_jobs': 338, 'affected_alias_paths': 407}
SOURCE = '69fdbcf9cc4c522486a9c3aca10edcd774117a95'
RECIPE = 'eabb7d3a02edf7630438cddc0c4c88d4760c1a1c8e5d744f17efd8a31230f19e'
GUARD_SHA = '6f20cc1d01a44b228cf280c665341c913b9b0d97ee7c4a72ba1e790c44fc9ed9'
FRESH_GUARD_SHA = '55895b968e2e01b0fa37da56b6d02e1a70e4dfe415c13860c2206b1fc2b16204'
PARENT_CONTRACT_SHA = '3e18a547352ed26b977f3cbfe404f4409e9fc4476e8b20e3eb2936c362f65b85'
FIXED_HELPERS = {'closed_prefix': '2f2aea8af3c310c975eb15439d5fd9f2da4bca3542df2d1c534a6c745569ec8c',
 'complete_gates': '7dd3e4c0035b17126392144cac0d2824c169dfcf1173d0d9464b6709fb5e2731',
 'continuation_ledger': 'd13f0ce96d70f646caef4494f1bfe39de85d2a27f87d563c295ce546f44a57b0',
 'coordinator_support': 'b340968c8a0f9909cdcfc41b9811a3daa8241307cf29945ca65408fd12694f7b',
 'evidence_capsule': '04df66fe224bfff57233b5a67f32ffde782e3d988afc9f86651dae481e4cc14e',
 'fresh_continuation': '5c1d9a575d26015dc8a75770db686a08a2b8df51d45a094cb3a3a49777454510',
 'immutable_inputs': 'c31c9c7985ec3c4871f3cb33090f493c6a412a647c73638acea7dc84cd6f094b',
 'native_reuse': '14500fd8ceb15fce9b56966bfccc435c4b6828218d5b5b917e11ac067bef4492',
 'prefix_ledger': '4dd6aec3a4244fb47c051f738e686a29868892c5ac5b7c58ae6843e550eb8a78'}
FRESH_HELPERS = {**FIXED_HELPERS,
    'continuation_ledger': '59e2628d2344ed0dd035f371b53ddf4596eb4953b9a38d35bfb1b89ea891f7b4',
    'closed_prefix': '47b82d6de76a73c85126b0c457096e19bbf9d42b11f93dae62c9fed3563ba462',
    'native_reuse': '5bf3ca4c7fdb11fb6cc8de368ca35648fbc8c787a0a3576f793b69462ac50b64',
    'coordinator_support': '2fe6f34767854f295fe5f8bf654d6de54624aafa546d2640bcb51bdbe02d6997',
    'evidence_capsule': '1567f1aca7f9b36743bdab5f7424e64ff0855e8bfe3fb358d19158fd531bd540',
    'immutable_inputs': '216875ac8ba4e41cf136bcef785cc49f8ed5c32c6c2a91f1cddb04941b15a908',
}
ROLES = frozenset({'manifest', 'nativeValidation', 'innerClosure',
    'historicalSourceClosure', 'parentCertificate', 'registryAudit', 'parentAdmission'})
_t = _g = _h = _index = _common_cache = None
_expected_fresh_authority = None
_artifacts = {}


def need(value, message):
    if not value:
        raise RuntimeError('Continuation release: ' + message)


def configure(transaction, ordinary_guard, helpers, source_rows, *, expected_fresh_authority=None):
    """Only the reviewed captured reader supplies these source capabilities.

    source_rows must originate in the committed release export/plan authority,
    never in the package being checked. The loader must compile identical
    captured bytes under the existing codec immutable closure and restore its
    module registration afterwards. The actual loader/parent-source pin remains
    a separately reviewed integration gate in this unexecuted proposal.
    """
    global _t, _g, _h, _index, _common_cache, _artifacts, _expected_fresh_authority
    names = {*FIXED_HELPERS, 'continuation_parent_contract'}
    need(type(helpers) is dict and set(helpers) == names and set(source_rows) == names,
         'exact captured helper roles required')
    fresh = expected_fresh_authority is not None
    helper_pins = FRESH_HELPERS if fresh else FIXED_HELPERS
    need(isinstance(ordinary_guard, ModuleType) and ordinary_guard.t is transaction
         and ordinary_guard.__capturedSourceSHA256 == (FRESH_GUARD_SHA if fresh else GUARD_SHA),
         'exact independently selected current/legacy native guard required')
    for name, module in helpers.items():
        row = source_rows[name]
        need(isinstance(module, ModuleType) and module.__name__ == name
             and sys.modules.get(name) is module
             and module.__file__ == row['path']
             and module.__capturedSourceSHA256 == row['sha256'], 'actual captured helper identity differs')
        need(row['sha256'] == (PARENT_CONTRACT_SHA if name == 'continuation_parent_contract'
                              else helper_pins[name]), 'frozen helper source differs')
        transaction.codec_stamp(Path(row['path']), row['sha256'], row['bytes'])
    need(helpers['native_reuse']._prefix_rows is helpers['prefix_ledger']._prefix_rows,
         'captured native/prefix import differs')
    need(helpers['coordinator_support'].import_bound is helpers['closed_prefix'].import_bound,
         'captured import-bound authority differs')
    if expected_fresh_authority is not None:
        need(type(expected_fresh_authority) is dict and set(expected_fresh_authority) == {
            'sourceCommit', 'recipe', 'sourceExport', 'sourceBindings', 'sourceFiles'}
            and expected_fresh_authority['sourceCommit'] == helpers['closed_prefix'].FRESH_SOURCE_COMMIT
            and expected_fresh_authority['sourceBindings'] == helpers['closed_prefix'].FRESH_SOURCE8,
            'independent exact committed fresh authority configuration required')
        for declaration in (expected_fresh_authority['recipe'], expected_fresh_authority['sourceExport'],
                            *expected_fresh_authority['sourceFiles'].values()):
            helpers['closed_prefix'].ref(declaration)
        need(set(expected_fresh_authority['sourceFiles']) == set(helpers['closed_prefix'].SOURCE8),
             'independent exact fresh8 source roles required')
    _expected_fresh_authority = copy.deepcopy(expected_fresh_authority)
    _t, _g, _h = transaction, ordinary_guard, helpers
    _index, _common_cache, _artifacts = None, None, {}


def configured():
    need(_t is not None and _g is not None and _h is not None,
         'reviewed committed captured-source configure/loader required')


def artifact(root, row):
    path = _t.codec_ref(root, row)
    value = {key: row[key] for key in ('source', 'sha256', 'bytes')}
    prior = _artifacts.setdefault(row['source'], value)
    need(prior == value and not any(key.casefold() == row['source'].casefold()
         and key != row['source'] for key in _artifacts), 'portable artifact alias differs')
    return path


def package_files(root, package):
    need(package.get('kind') == KIND and type(package.get('namedInputs')) is dict
         and 0 < len(package['namedInputs']) <= 100000, 'bounded explicit common input roles required')
    _t.codec_resource_caps(package)
    files = set()
    for name, row in package['namedInputs'].items():
        need(re.fullmatch('[A-Za-z][A-Za-z0-9_-]*', name), 'noncanonical input role')
        _t.codec_relative(row['source'])
        need(row['basis'] in ('baseline-art', 'baseline-index', 'source-export', 'proof-evidence'), 'unknown input basis')
        if row['basis'] == 'proof-evidence':
            need(row['source'].startswith('evidence/codec/'), 'proof input namespace')
            artifact(root, row); files.add(row['source'])
    return files


def aggregate(root, binding, mapping, mapping_sha):
    """Explicit NEW index only; this module has no ordinary fallback."""
    global _index, _common_cache, _artifacts
    configured(); _common_cache, _artifacts = None, {}
    need(mapping['complete'] is True and len(mapping['files']) == 983
         and len(mapping['metadata']) == 168, 'complete final mapping required')
    need(type(binding.get('authority')) is dict
         and set(binding['authority']) in ({'ownedControllerGoSHA256'}, {'ownedControllerGoSHA256', 'freshAuthority'})
         and re.fullmatch('[0-9a-f]{64}', binding['authority']['ownedControllerGoSHA256']),
         'separate release-input/plan-owned controller GO pin required')
    index = _t.codec_read(artifact(root, binding))
    dual = index.get('schema') == INDEX_SCHEMA.removesuffix('/1') + '/2'
    need(index['schema'] == (INDEX_SCHEMA.removesuffix('/1') + '/2' if dual else INDEX_SCHEMA) and index['mappingSHA256'] == mapping_sha,
         'new typed index/final mapping required')
    need((_expected_fresh_authority is not None and set(binding['authority']) == {'ownedControllerGoSHA256', 'freshAuthority'}
          and binding['authority']['freshAuthority'] == _expected_fresh_authority) if dual
         else (_expected_fresh_authority is None and set(binding['authority']) == {'ownedControllerGoSHA256'}),
         'typed v2 requires independent root-plan fresh tuple; package/index cannot supply it')
    repaired = {}
    for row in mapping['files']:
        if row.get('corpusRepair') is not None:
            repaired.setdefault(row['oldSHA256'], []).append(row)
    need(len(repaired) == 338 and sum(map(len, repaired.values())) == 407
         and set(index['groups']) == set(repaired), 'complete repaired source/alias coverage differs')
    common = _t.codec_read(artifact(root, index['common']))
    need(common['schema'] == (COMMON_SCHEMA.removesuffix('/1') + '/2' if dual else COMMON_SCHEMA) and set(common['continuationRoles']) == ROLES,
         'new typed common capsule required')
    files = {binding['source'], index['common']['source']} | package_files(root, common)
    groups = {}
    for key, declaration in index['groups'].items():
        need(re.fullmatch('[0-9a-f]{64}', key) and declaration['kind'] == KIND,
             'actual unchanged native proof kind/source group required')
        rows = sorted(repaired[key], key=lambda row: row['target'])
        need(all(row.get('codecException') is None and row['corpusRepair'] == rows[0]['corpusRepair'] for row in rows),
             'mixed native/ordinary or divergent alias proof')
        package, selected = _t.codec_package(root, dict(rows[0], codecException=declaration))
        typed = package.get('continuation', {})
        need(typed.get('schema') == (PAGE_SCHEMA.removesuffix('/1') + '/2' if dual else PAGE_SCHEMA) and typed.get('common') == index['common']
             and typed.get('historicalWholeRunAccepted') is False and typed.get('ordinaryV3Acceptance') is False,
             'explicit continuation page/common dispatch required')
        need(package['namedInputs'][package['generic']['finalMapping']]['sha256'] == mapping_sha,
             'page capsule final mapping differs')
        artifact(root, declaration['proof']); files |= selected | package_files(root, package)
        groups[key] = {'binding': declaration, 'item': rows[0]}
    need(files == set(_artifacts), 'complete shared artifact inventory differs')
    _index = {'root': str(root), 'binding': copy.deepcopy(binding), 'index': index,
              'mapping': mapping, 'mappingSHA256': mapping_sha, 'groups': groups, 'common': common, 'dual': dual}
    return groups, files


def artifact_bindings():
    """Collector consumes these exact rows through its existing artifact copier."""
    need(_index is not None, 'typed index must be collected first')
    return copy.deepcopy(_artifacts)


class PortablePins:
    """Original absolute names are lookup keys only; they are never reopened."""
    def __init__(self, evidence, correspondence):
        self.evidence, self.rows = evidence, {}
        self.by_key = {}
        for original, role in correspondence.items():
            key = _h['closed_prefix'].path_key(original)
            need(key not in self.by_key and role in evidence.inputs, 'private correspondence alias/missing role')
            self.by_key[key] = role
            row = evidence.inputs[role]
            self.rows[key] = {'path': original, 'sha256': row['sha256'], 'bytes': row['bytes']}

    def named(self, path):
        key = _h['closed_prefix'].path_key(path)
        need(key in self.by_key, 'private path has no portable correspondence')
        role = self.by_key[key]
        row = self.evidence.inputs[role]
        result = self.evidence.named(role, row['sha256'])
        _t.codec_stamp(result, row['sha256'], row['bytes'])
        return result

    def reference(self, path):
        key = _h['closed_prefix'].path_key(path)
        need(key in self.rows, 'private reference has no portable correspondence')
        self.named(path)
        return copy.deepcopy(self.rows[key])

    def fingerprint(self, path):
        self.named(path)
        return self.rows[_h['closed_prefix'].path_key(path)]['sha256']

    def length(self, path):
        self.named(path)
        return self.rows[_h['closed_prefix'].path_key(path)]['bytes']

    def read_ref(self, row):
        _h['closed_prefix'].ref(row)
        need(self.fingerprint(row['path']) == row['sha256'] and self.length(row['path']) == row['bytes'],
             'raw private reference differs from actual portable bytes')
        need(row['bytes'] <= 64 * 1024 ** 2, 'bounded raw metadata reference required')
        return self.named(row['path']).read_bytes()

    def read(self, row):
        self.read_ref(row)
        return _t.codec_read(self.named(row['path']))


def role(evidence, common, name):
    return _t.codec_read(evidence.named(common['continuationRoles'][name]))


def output_view(evidence, outputs, command_root):
    view = copy.copy(evidence)
    view.generic = dict(evidence.generic, outputs=outputs, outputRelativeRoot=command_root)
    view.batch_cache = view.stored_cache = view.resource_cache = None
    return view


def terminal_membership(evidence, resource, final):
    """Exact unchanged native-guard terminal membership body below."""
    t, require = _t, _g.require
    art_records = evidence.read('artInventory')
    expected_art = {row['target']: row['newSHA256'] for row in final['files']}
    expected_metadata = {row['source']: row for row in final['metadata']}
    require(len(expected_metadata) == 168 and all(row['target'] == path for path, row in expected_metadata.items()), 'finalized metadata identities/targets differ')
    registry = t.codec_read(evidence.named(evidence.generic['recipeInputs']['registryAudit']))
    metadata_scope = {row['path']: row['sha256'] for key in ('manifests', 'hashInventories') for row in registry[key]}
    metadata_scope.update({row['path']: row['sha256'] for row in registry['heraldryRegistries'] if Path(row['path']).name != 'standing-frames.tsv'})
    require(len(metadata_scope) == 168 and {key: row['oldSHA256'] for key, row in expected_metadata.items()} == metadata_scope,
            'resource finalizer metadata scope changed')
    converted = {row['source'] for row in final['files']}
    expected_art.update({path: descriptor['sha256'] for path, descriptor in art_records.items() if path not in converted})
    expected_art.update({path: row['newSHA256'] for path, row in expected_metadata.items()})
    converted_targets = {row['target'] for row in final['files']}
    for path, descriptor in resource['files'].items():
        if path == 'RESOURCE_LEDGER.jsonl':
            continue
        require(descriptor['sha256'] is not None and 'mutableStage' not in descriptor, 'terminal mutable file cannot promote')
        if path.startswith('art/'):
            relative = path[4:]
            require(relative in expected_art and descriptor['sha256'] == expected_art[relative], 'terminal shared tree member/hash differs')
            if relative in converted_targets or relative in expected_metadata:
                require(evidence.bundle_root is not None, 'resource tree closure requires actual bundle context')
                actual = t.secure(evidence.bundle_root, relative)
            else:
                actual = evidence.original(relative, descriptor['sha256'])
            require(t.codec_stamp(actual, descriptor['sha256'], descriptor['bytes'])[0] == descriptor['sha256'],
                    'terminal shared tree allocation source bytes/length differ from actual bundle')
        else:
            _, retained = evidence.output(path, descriptor['sha256'])
            require(retained.stat().st_size == descriptor['bytes'], 'terminal retained proof/cache length differs')
    require({path[4:] for path in resource['files'] if path.startswith('art/')} == set(expected_art), 'terminal shared tree incomplete/extra')


def historical_proof_joins(manifest, prefix_jobs, proofs, final, old,
                           historical_checkpoint, check_rows, art_records, read_original):
    """Pure existing receipt/resource/checkpoint joins; no native/I/O authority.

    read_original is the real PortablePins.read at the closure callsite. Focused
    metadata controls may supply an explicitly named metadata-document stub;
    that does not prove the separate raw-byte lock/hash contract or acceptance.
    """
    declared = manifest['pageProofs']
    need([row['sourceSHA256'] for row in declared] == [job['source_sha256'] for job in prefix_jobs],
         'exact contiguous original-order prefix proof list')
    # These are the same original receipt/resource/checkpoint joins performed by
    # coordinator_support.preparation. A matching candidate or JSON object is
    # insufficient: imported proof bytes must be the original settled receipt.
    for declaration, job in zip(declared, prefix_jobs):
        key = job['source_sha256']
        expected = Path(manifest['historicalOutput']) / 'jobs' / key / 'receipt.json'
        need(_h['closed_prefix'].path_key(declaration['proof']['path']) == _h['closed_prefix'].path_key(expected),
             'historical proof path')
        original_proof = read_original(declaration['proof'])
        final_rows = [row for row in final['files'] if row['oldSHA256'] == key]
        need(original_proof == proofs[key] and original_proof.get('passed') is True
             and original_proof.get('nativePayloadProof') is True
             and original_proof['sourceCommit'] == SOURCE and original_proof['recipeSHA256'] == RECIPE
             and original_proof['sourceBindings'] == _h['closed_prefix'].SOURCE8
             and original_proof['aliases'] == job['aliases']
             and all(row['corpusRepair']['proofSHA256'] == declaration['proof']['sha256'] for row in final_rows),
             'original historical receipt raw identity/authority differs from imported final proof')
    need(Path(manifest['checkpoint']['path']).name == 'mapping-checkpoint-' + str(len(prefix_jobs)).zfill(4) + '.json',
         'prefix checkpoint ordinal')
    expected_old_art = {row['target']: row['newSHA256'] for row in historical_checkpoint['files']}
    converted = {row['source'] for row in historical_checkpoint['files']}
    expected_old_art.update({path: row['sha256'] for path, row in art_records.items()
                             if path not in converted})
    need({name[4:] for name in old['files'] if name.startswith('art/')} == set(expected_old_art)
         and all(old['files']['art/' + path]['sha256'] == sha for path, sha in expected_old_art.items()),
         'historical settled checkpoint tree/alias inventory differs')
    checkpoint_member = old['files'].get(Path(manifest['checkpoint']['path']).name)
    need(checkpoint_member is not None and checkpoint_member['sha256'] == manifest['checkpoint']['sha256']
         and checkpoint_member['bytes'] == manifest['checkpoint']['bytes'], 'checkpoint is not in settled cutoff inventory')
    for declaration, job in zip(declared, prefix_jobs):
        key = job['source_sha256']; original = declaration['proof']
        descriptor = old['files'].get('jobs/' + key + '/receipt.json')
        need(descriptor is not None and descriptor['sha256'] == original['sha256']
             and descriptor['bytes'] == original['bytes'], 'proof is not immutable settled resource member')
        page = proofs[key]
        candidate = old['files'].get('jobs/' + key + '/' + _h['closed_prefix'].relative(page['candidate']['source']))
        width, height = job['physical_dimensions']
        need(candidate is not None and candidate['sha256'] == page['candidate']['sha256']
             and candidate['bytes'] == 148 + width * height,
             'historical candidate lacks exact settled native byte identity')
        need(all(row['corpusRepair']['proofSHA256'] == original['sha256'] for row in check_rows.values()
                 if row['oldSHA256'] == key), 'checkpoint proof raw hash')


def historical_common_view(evidence, common, manifest, pins):
    generic = common.get('historicalGeneric')
    need(type(generic) is dict and set(generic) == {'sources', 'recipe', 'before', 'sourceExport'}
         and type(generic['sources']) is dict and set(generic['sources']) == set(_h['closed_prefix'].SOURCE8),
         'exact historical source/recipe/BEFORE/export common view required')
    for field, declaration in (('recipe', manifest['recipe']), ('before', manifest['oldBefore']),
                                ('sourceExport', manifest['historicalSourceExport'])):
        need(generic[field] == pins.by_key[_h['closed_prefix'].path_key(declaration['path'])]
             and evidence.inputs[generic[field]]['sha256'] == declaration['sha256']
             and evidence.inputs[generic[field]]['bytes'] == declaration['bytes'],
             'historical common raw role differs from original authority')
    expected = _h['closed_prefix'].page_authority(manifest, True)
    for name, declaration in manifest['historicalSourceFiles'].items():
        role = generic['sources'][name]
        row = evidence.inputs[role]
        need(role == pins.by_key[_h['closed_prefix'].path_key(declaration['path'])]
             and row['sha256'] == declaration['sha256'] and row['bytes'] == declaration['bytes'],
             'actual original source8 common role differs')
        if name in _h['closed_prefix'].CHANGED_SOURCES:
            need(row['basis'] == 'proof-evidence' and row.get('historicalSourceExport') == {
                'sourceCommit': SOURCE, 'receiptSHA256': manifest['historicalSourceExport']['sha256'],
                'member': _t.REL + '/conversion/' + name}, 'original changed source must be archived proof evidence')
        else:
            need(row['basis'] == 'source-export' and row['source'] == _t.REL + '/conversion/' + name
                 and 'historicalSourceExport' not in row, 'unchanged mathematical source role differs')
    view = copy.copy(evidence)
    view.generic = dict(evidence.generic, **generic)
    view.package = dict(evidence.package, generic=view.generic, sourceAuthority=expected)
    view.batch_cache = view.stored_cache = view.resource_cache = None
    view.maximum_batch_records = 256  # Historical view never inherits fresh512.
    return view


def common_closure(stage, baseline, gates):
    global _common_cache
    configured(); need(_index is not None and _index['root'] == str(stage), 'explicit typed aggregate context required')
    closure = getattr(_t, '_codec_closure', None)
    need(closure is not None, 'existing release codec immutable closure required; no nested producer closure')
    if _common_cache is not None:
        need(_common_cache['owner'] is closure, 'common closure owner changed')
        return _common_cache
    index, common = _index['index'], _index['common']
    need(_t.codec_read(artifact(stage, index['common'])) == common, 'common capsule changed')
    paths = _t.codec_inputs(stage, baseline, common)
    evidence = _g.Evidence(paths, common['namedInputs'], common)
    evidence.bundle_root = stage / 'bundle'
    pins = PortablePins(evidence, common['privatePathRoles'])
    manifest = role(evidence, common, 'manifest'); _h['closed_prefix'].validate_structure(manifest)
    dual = _h['closed_prefix'].is_dual(manifest)
    need(dual == _index['dual'], 'typed index/manifest source route differs')
    fresh_authority = _expected_fresh_authority if dual else None
    need(not dual or manifest.get('freshAuthority') == fresh_authority, 'manifest cannot choose fresh execution identity')
    execution_commit = fresh_authority['sourceCommit'] if dual else SOURCE
    execution_recipe_sha = fresh_authority['recipe']['sha256'] if dual else RECIPE
    manifest_sha = evidence.inputs[common['continuationRoles']['manifest']]['sha256']
    helper_pins = FRESH_HELPERS if dual else FIXED_HELPERS
    need(len(manifest['orchestrationSources']) == len(helper_pins)
         and {Path(path).stem: pin for path, pin in manifest['orchestrationSources'].items()} == helper_pins,
         'actual runtime orchestration and committed replay helper bytes differ')
    manifest_ref = pins.reference(manifest['manifestPath'])
    admission_ref = pins.reference(manifest['continuationGoPath'])
    need(manifest_ref['sha256'] == manifest_sha and pins.read(manifest_ref) == manifest,
         'external manifest self pin differs from actual role')
    admission = pins.read(admission_ref)
    need(manifest['executionApproved'] is True
         and admission['schema'] == ('troop_dds_continuation_root_go/2' if dual else 'troop_dds_continuation_root_go/1')
         and admission['executionApproved'] is True and admission['manifestSHA256'] == manifest_sha
         and admission['sourceReviewPassed'] is True and admission['structuralControlsPassed'] is True
         and admission['unchangedNativeAndQualityControlsAccepted'] is True
         and admission['continuationAwareCallerReviewPassed'] is True
         and admission['limits'] == manifest['limits'] and admission['baseSourceCommit'] == SOURCE
         and admission['baseRecipeSHA256'] == RECIPE
         and admission['orchestrationSources'] == manifest['orchestrationSources'],
         'genuine separately pinned continuation root admission differs')
    recipe, initial, final = evidence.read('recipe'), evidence.read('initialMapping'), evidence.read('finalMapping')
    corpus, before, after = evidence.read('corpusReceipt'), evidence.read('before'), evidence.read('after')
    need(evidence.inputs[evidence.generic['recipe']]['sha256'] == execution_recipe_sha
         and recipe['sourceCommit'] == execution_commit
         and recipe['sourceBindings'] == (fresh_authority['sourceBindings'] if dual else _h['closed_prefix'].SOURCE8),
         'unchanged actual source69/recipe authority required')
    need(corpus['schema'] == ('troop_dds_corpus_continuation_receipt/2' if dual else 'troop_dds_corpus_continuation_receipt/1')
         and corpus['resourceMode'] == 'allocated_continuation_stored_traces' and corpus['passed'] is True
         and corpus['sourceCommit'] == execution_commit and corpus['recipeSHA256'] == execution_recipe_sha
         and (not dual or (corpus['freshAuthority'] == fresh_authority and corpus['baseSourceCommit'] == SOURCE
                           and corpus['baseRecipeSHA256'] == RECIPE))
         and corpus['baseConversionSourceCommit'] == SOURCE and corpus['counts'] == COUNTS
         and corpus['historicalWholeRunAccepted'] is False and corpus['ordinaryV3Acceptance'] is False
         and corpus['orchestrationManifestSHA256'] == manifest_sha
         and corpus['orchestrationSources'] == manifest['orchestrationSources']
         and corpus['importedJobs'] == manifest['prefixJobs']
         and corpus['newlyExecutedJobs'] == 338 - manifest['prefixJobs']
         and corpus['releaseAdapterAcceptance'] == corpus['installationAcceptance'] == corpus['liveAcceptance'] == 'PENDING',
         'typed complete corpus/source identity required')
    need(corpus['mappingSHA256'] == _index['mappingSHA256']
         == evidence.inputs[evidence.generic['finalMapping']]['sha256'] and final == _index['mapping'], 'actual final map differs')
    need(before and before == after and corpus['allInputBindingsUnchanged'] is True
         and corpus['inputBindingsBeforeSHA256'] == evidence.inputs[evidence.generic['before']]['sha256']
         and corpus['inputBindingsAfterSHA256'] == evidence.inputs[evidence.generic['after']]['sha256'], 'genuine new BEFORE/AFTER closure required')
    need(all(pins.fingerprint(path) == value for path, value in before.items()), 'current input/source closure correspondence differs')
    need(common['continuationRoles']['registryAudit'] == evidence.generic['recipeInputs']['registryAudit'],
         'registry audit continuation role must join the unchanged recipe input')
    cohort_path = Path(manifest['historicalAuthorityExtension']['cohorts']['path'])
    cohort_relative = _h['closed_prefix'].relative(recipe['namedInputs']['cohorts']['source'])
    work_root = cohort_path
    for part in Path(cohort_relative).parts:
        work_root = work_root.parent
    need(_h['closed_prefix'].path_key(work_root / cohort_relative) == _h['closed_prefix'].path_key(cohort_path)
         and set(evidence.generic['recipeInputs']) == set(recipe['namedInputs']), 'genuine work-root/input derivation differs')
    named = {}
    for name, declaration in recipe['namedInputs'].items():
        original = work_root / _h['closed_prefix'].relative(declaration['source'])
        key = _h['closed_prefix'].path_key(original)
        need(pins.by_key.get(key) == evidence.generic['recipeInputs'][name]
             and pins.fingerprint(original) == declaration['sha256'], 'recipe input/root correspondence differs')
        named[name] = original
    if dual:
        _h['closed_prefix'].validate_dual_authorities(manifest, admission, pins)
        evidence.maximum_batch_records = _h['native_reuse'].page_batch_limit(
            _g, recipe, _h['closed_prefix'].page_authority(manifest, False))
        need(common.get('freshAuthority') == _h['closed_prefix'].page_authority(manifest, False),
             'common cannot choose fresh page authority')
        for name, declaration in fresh_authority['sourceFiles'].items():
            source_role = evidence.generic['sources'][name]
            row = evidence.inputs[source_role]
            need(source_role == pins.by_key[_h['closed_prefix'].path_key(declaration['path'])]
                 and row['basis'] == 'source-export' and row['source'] == _t.REL + '/conversion/' + name
                 and row['sha256'] == declaration['sha256'] and row['bytes'] == declaration['bytes'],
                 'fresh source must bind actual current committed export')
        need(evidence.generic['sourceExport'] == pins.by_key[_h['closed_prefix'].path_key(fresh_authority['sourceExport']['path'])],
             'common fresh export role differs from root tuple')
        old_evidence = historical_common_view(evidence, common, manifest, pins)
        old_recipe, old_before = old_evidence.read('recipe'), old_evidence.read('before')
    else:
        need('freshAuthority' not in common and 'historicalGeneric' not in common, 'dual common view requires typed v2')
        old_evidence, old_recipe, old_before = evidence, recipe, before
    historical = _h['closed_prefix'].historical_source_closure(manifest,
        {'before': old_before, 'root': work_root, 'recipe': old_recipe, 'named': named}, pins)
    need(historical == role(evidence, common, 'historicalSourceClosure') and historical['schema'] == 'troop_dds_historical_source_closure/2'
         and corpus['historicalSourceClosureSHA256'] == evidence.inputs[common['continuationRoles']['historicalSourceClosure']]['sha256'],
         'independent exact historical union closure/2 differs')
    bounds, jobs, scopes = _g.batch_phase_bounds(evidence, recipe, initial, final)
    old_bounds, old_jobs, old_scopes = _g.batch_phase_bounds(old_evidence, old_recipe, initial, final) if dual else (bounds, jobs, scopes)
    need(old_jobs == jobs and old_scopes == scopes, 'old/new geometry, alias, request, budget or context plan differs')
    ordered = sorted(jobs.values(), key=lambda job: (job['role'] == 'mask', job['source_sha256']))
    need(len(ordered) == 338, 'complete original planned338 required')
    parent_go_role = common['continuationRoles']['parentAdmission']
    need(evidence.inputs[parent_go_role]['sha256'] == _index['binding']['authority']['ownedControllerGoSHA256'],
         'independent release-input parent GO pin differs')
    expected = {'sourceCommit': execution_commit, 'recipeSHA256': execution_recipe_sha,
        **({'freshAuthority': fresh_authority} if dual else {}),
        'orchestrationManifestSHA256': manifest_sha, 'limits': manifest['limits'], 'counts': COUNTS,
        'ownedControllerGoSHA256': evidence.inputs[parent_go_role]['sha256'],
        'importedSourceOrder': [job['source_sha256'] for job in ordered[:manifest['prefixJobs']]],
        'newlyExecutedSourceOrder': [job['source_sha256'] for job in ordered[manifest['prefixJobs']:]],
        'orchestrationManifestRef': manifest_ref, 'continuationAdmissionRef': admission_ref}
    certificate = role(evidence, common, 'parentCertificate')
    need(certificate['rawEvidence']['corpusReceipt']
         == pins.reference(Path(manifest['freshOutput']) / 'CORPUS_RECEIPT.json')
         and pins.by_key[_h['closed_prefix'].path_key(certificate['rawEvidence']['corpusReceipt']['path'])]
             == evidence.generic['corpusReceipt']
         and pins.by_key[_h['closed_prefix'].path_key(certificate['rawEvidence']['ownedControllerGo']['path'])]
             == parent_go_role, 'parent raw corpus/owned GO must join the exact common capsule roles')
    parent = _h['continuation_parent_contract'].validate_parent(certificate, expected, pins.read_ref)
    need(parent['passed'] is True, 'actual typed parent source/job/quiescence/close/footer certificate required')
    need(all(common['continuationRoles'][name] == evidence.generic['outputs'][filename] for name, filename in (
        ('nativeValidation', 'CONTINUATION_NATIVE_VALIDATION.json'),
        ('innerClosure', 'CONTINUATION_INPUT_CLOSURE.json'),
        ('historicalSourceClosure', 'HISTORICAL_SOURCE_CLOSURE.json'))),
        'actual retained continuation output/role join differs')
    inner_inputs = [*manifest['protectedInputs'], manifest_ref, admission_ref]
    need(len({_h['closed_prefix'].path_key(row['path']) for row in inner_inputs}) == len(inner_inputs),
         'external manifest/admission self-pin aliases a protected input')
    inner = role(evidence, common, 'innerClosure')
    need(inner['schema'] == 'troop_dds_continuation_input_closure/1' and inner['passed'] is True
         and inner['actualClosingByteReadback'] is True and inner['errors'] == []
         and len(inner['closeHandleResults']) == inner['actualHeldFileCount']
         and inner['declaredInputCount'] == len(inner_inputs)
         and inner['actualHeldFileCount'] >= inner['declaredInputCount']
         and len(inner['actualBeforeAfterRecords']) == inner['actualHeldFileCount']
         and all(value == 1 for value in inner['closeHandleResults'])
         and corpus['sourceClosureSHA256'] == evidence.inputs[common['continuationRoles']['innerClosure']]['sha256'],
         'genuine inner input closure/actual raw handle results required')
    inner_records = {_h['closed_prefix'].path_key(name): row for name, row in inner['actualBeforeAfterRecords'].items()}
    need(len(inner_records) == len(inner['actualBeforeAfterRecords']), 'inner closure path aliases')
    for declared in inner_inputs:
        actual = inner_records.get(_h['closed_prefix'].path_key(declared['path']))
        need(actual is not None and actual['sha256'] == actual['actualClosingSHA256'] == declared['sha256']
             and actual['before'] == actual['after'] and actual['bytes'] == declared['bytes'],
             'declared input lacks genuine closing byte/file identity')
    computed = evidence.read('diskPlan')
    need(computed['schema'] == 'troop_dds_corpus_disk_plan/3' and computed['resourceMode'] == _g.BATCH_RESOURCE_MODE
         and computed['completionWithinQuotaGuaranteed'] is False and computed['compressionSavingsAssumed'] is False
         and computed['hardlinkSavingsAssumed'] is False and computed['policy'] == recipe['diskPolicy']
         and computed['worstCasePlan'] == _g.expected_disk_plan(evidence, recipe, initial), 'original cumulative disk plan differs')
    need(type(recipe['maximumBlocksPerStage']) is int and 1 <= recipe['maximumBlocksPerStage'] <= 1048576
         and type(recipe['stageSeconds']) in (int,float) and 0 < recipe['stageSeconds'] <= 3600
         and recipe['diskPolicy']['temporaryBytes'] >= computed['worstCasePlan']['peakTemporaryBytes'],
         'unchanged work/temporary bounds required')
    proofs = {}
    for job in ordered:
        key = job['source_sha256']; rows = [row for row in final['files'] if row['oldSHA256'] == key]
        need(rows and all(row['corpusRepair'] == rows[0]['corpusRepair'] for row in rows), 'actual aliases differ')
        reference = rows[0]['corpusRepair']; _, proof_path = evidence.output(reference['proof'], reference['proofSHA256'])
        proof = _t.codec_read(proof_path)
        need(proof['aliases'] == job['aliases'] and proof['source']['sha256'] == key, 'actual proof/job context differs')
        proofs[key] = proof
    bindings = {'sourceCommit': execution_commit, 'recipeSHA256': execution_recipe_sha,
        'sourceBindingsSHA256': _g.resource_digest(recipe['sourceBindings']),
        'fitterBindingSHA256': _g.resource_digest(recipe['fitter'])}
    old_bindings = {'sourceCommit': SOURCE, 'recipeSHA256': RECIPE,
        'sourceBindingsSHA256': _g.resource_digest(old_recipe['sourceBindings']),
        'fitterBindingSHA256': _g.resource_digest(old_recipe['fitter'])}
    old = _h['prefix_ledger'].batch_resource_prefix_ledger(_g, pins.named(manifest['ledger']['path']),
        old_recipe, old_bindings, old_bounds, old_scopes, cutoffBytes=manifest['cutoffBytes'], cutoffSHA256=manifest['cutoffSHA256'])
    need(old['sha256'] == manifest['ledger']['sha256'] and old['bytes'] == manifest['ledger']['bytes']
         and old['header']['allocationUnitBytes'] == computed['allocationUnitBytes'],
         'whole original RED ledger raw identity/allocation unit differs')
    prefix_jobs = ordered[:manifest['prefixJobs']]
    _h['closed_prefix'].prefix_phase_span(old, prefix_jobs, proofs)
    historical_checkpoint = pins.read(manifest['checkpoint'])
    check_rows = _h['closed_prefix'].checkpoint_rows(initial, historical_checkpoint, prefix_jobs, proofs)
    historical_proof_joins(manifest, prefix_jobs, proofs, final, old, historical_checkpoint,
                           check_rows, evidence.read('artInventory'), pins.read)
    copies = {name: descriptor for name, descriptor in old['files'].items()
              if not name.startswith('art/') and name != 'RESOURCE_LEDGER.jsonl'}
    copies['RESOURCE_LEDGER.jsonl'] = manifest['ledger']
    need(set(common['historicalOutputs']) == set(copies), 'historical retained capsule inventory differs')
    for name, descriptor in copies.items():
        actual = evidence.named(common['historicalOutputs'][name], descriptor['sha256'])
        _t.codec_stamp(actual, descriptor['sha256'], descriptor['bytes'])
    for phase, field, extra in (
        ('shared_tree', 'sharedTreeUpperBound', _h['coordinator_support'].SHARED_EXTRA),
        ('finalizer', 'finalizerUpperBound', _h['coordinator_support'].FINAL_EXTRA)):
        raw = bounds[(phase, None, None)]
        need(computed[field] == _g.resource_upper(raw['logicalBytes'], raw['fileSlots'], raw['directorySlots'],
             computed['allocationUnitBytes'], recipe['diskPolicy']['directoryEntryReserveBytes']), 'original computed phase bound differs')
        bounds[(phase, None, None)] = _h['coordinator_support'].plus(raw, extra)
    final_raw = bounds[('finalizer', None, None)]
    final_upper = _g.resource_upper(final_raw['logicalBytes'], final_raw['fileSlots'], final_raw['directorySlots'],
                                  computed['allocationUnitBytes'], recipe['diskPolicy']['directoryEntryReserveBytes'])
    need(final_upper['allocatedBytes'] <= recipe['diskPolicy']['finalizerReserveBytes'], 'unchanged finalizer reserve undercomputed')
    producer = SimpleNamespace(FRAME_ROW_MAXIMUM_BYTES=_t.literal_assignment(
        evidence.named(evidence.generic['sources']['corpus_producer.py']), 'FRAME_ROW_MAXIMUM_BYTES'))
    state = {'by_path': {row['source']: row for row in initial['files']}}
    imports = {}
    imported = [job['source_sha256'] for job in ordered[:manifest['prefixJobs']]]
    need(set(common['importCertificates']) == set(imported), 'exact contiguous import certificates required')
    for index, key in enumerate(imported):
        cert = _t.codec_read(evidence.named(common['importCertificates'][key]))
        need(cert['schema'] == ('troop_dds_imported_closed_page/2' if dual else 'troop_dds_imported_closed_page/1') and cert['passed'] is True
             and cert['historicalWholeRunAccepted'] is False and cert['fittingExecutedInContinuation'] is False
             and cert['sourceSHA256'] == key and cert['sourceCommit'] == SOURCE and cert['recipeSHA256'] == RECIPE
             and (not dual or (cert['freshAuthority'] == fresh_authority and cert['executingSourceCommit'] == execution_commit
                               and cert['executingRecipeSHA256'] == execution_recipe_sha
                               and cert['baseSourceCommit'] == SOURCE and cert['baseRecipeSHA256'] == RECIPE))
             and cert['historicalProofSHA256'] == final['files'][next(i for i,r in enumerate(final['files']) if r['oldSHA256']==key)]['corpusRepair']['proofSHA256']
             and cert['candidateSHA256'] == proofs[key]['candidate']['sha256']
             and cert['historicalLedgerSHA256'] == manifest['ledger']['sha256']
             and cert['cutoffBytes'] == manifest['cutoffBytes'] and cert['cutoffSHA256'] == manifest['cutoffSHA256']
             and cert['orchestrationManifestSHA256'] == manifest_sha
             and cert['historicalSourceClosureSHA256'] == corpus['historicalSourceClosureSHA256']
             and cert['currentJobWorkSecondsLimit'] == 4200
             and cert['elapsedAcceptance'] == 'PENDING_POST_SETTLEMENT', 'actual imported closed-page certificate differs')
        view = output_view(evidence, evidence.generic['outputs'], evidence.generic['outputRelativeRoot'])
        view.generic = dict(view.generic, jobPrefix='imports/' + key)
        fresh_gate_view = dict(proofs[key], frameReport={'source':'frames.jsonl','sha256':cert['freshFrameReportSHA256']},
                              gates=cert['freshActualQualityGate'])
        _g.check_frames(fresh_gate_view, next(row for row in final['files'] if row['oldSHA256']==key), view)
        imports[key] = cert
        bounds[('import_page', key, None)] = _h['closed_prefix'].import_bound(
            state, ordered[index], copies if index == 0 else {}, producer)
    ledger = corpus['resourceLedger']; _, ledger_path = evidence.output('RESOURCE_LEDGER.jsonl', ledger['sha256'])
    need(set(ledger) == {'source','sha256','bytes','settledLeases','mode','completedFitScopes','settledFitBatches','continuationManifestSHA256'}
         and ledger['continuationManifestSHA256'] == manifest_sha
         and ledger['source'] == 'RESOURCE_LEDGER.jsonl'
         and all(type(ledger[name]) is int for name in ('bytes','settledLeases','completedFitScopes','settledFitBatches'))
         and ledger['mode'] == 'allocated_continuation_stored_traces' and ledger['bytes'] == ledger_path.stat().st_size,
         'genuine continuation complete ledger descriptor differs')
    fresh = _h['native_reuse'].continuation_resource_ledger(_g, ledger_path, recipe, bindings, bounds, scopes,
                                                         manifest_sha256=manifest_sha,
                                                         source_authority=_h['closed_prefix'].page_authority(manifest, False))
    _h['closed_prefix'].prefix_phase_span(fresh, ordered, proofs, imports=imports, finalizer=True,
        current_recipe=recipe, current_source_authority=_h['closed_prefix'].page_authority(manifest, False))
    need(fresh['header']['allocationUnitBytes'] == computed['allocationUnitBytes']
         and fresh['settledLeases'] == ledger['settledLeases']
         and len(fresh['scopes']) == ledger['completedFitScopes']
         and fresh['settledFitBatches'] == ledger['settledFitBatches'], 'actual footer counters differ')
    _g.resource_output_membership(evidence, fresh)
    terminal_membership(evidence, fresh, final)
    native = role(evidence, common, 'nativeValidation')
    need(native['schema'] == ('troop_dds_continuation_native_validation/2' if dual else 'troop_dds_continuation_native_validation/1') and native['passed'] is True
         and native['historicalWholeRunAccepted'] is False and native['counts'] == COUNTS
         and native['metadataFinalizers'] == 168 and set(native['pages']) == set(jobs)
         and native['baseSourceCommit'] == SOURCE and native['baseRecipeSHA256'] == RECIPE
         and (not dual or (native['freshAuthority'] == fresh_authority and native['executingSourceCommit'] == execution_commit
                           and native['executingRecipeSHA256'] == execution_recipe_sha
                           and native['unchangedFinalizerAndSupplementalExecuted'] is True))
         and native['orchestrationManifestSHA256'] == manifest_sha
         and corpus['nativeValidationSHA256'] == evidence.inputs[common['continuationRoles']['nativeValidation']]['sha256']
         and set(native['importJobAllowanceClosures']) == set(imported), 'actual complete native validation report differs')
    for row in native['importJobAllowanceClosures'].values():
        need(row['passed'] is True and row['jobWorkSecondsLimit'] == 4200 and row['fittingExecuted'] is False
             and row['historicalFitSecondsCharged'] is False and row['finalAdmission']['stages'] == []
             and row['finalAdmission']['aggregateFitSeconds'] == 0
             and type(row['finalAdmission']['jobElapsedSeconds']) in (int,float)
             and 0 <= row['finalAdmission']['jobElapsedSeconds'] <= 4200, 'actual post-settlement import allowance differs')
    old_command = Path(manifest['historicalOutput']).relative_to(Path(recipe['outputRoot'])).as_posix()
    old_view = output_view(old_evidence, common['historicalOutputs'], old_command)
    _g.verify_all_batch_traces(old_view, old_recipe, _h['evidence_capsule'].native_trace_view(old))
    _g.verify_all_batch_traces(evidence, recipe, _h['evidence_capsule'].native_trace_view(fresh))
    last = proofs[ordered[-1]['source_sha256']]
    supplemental = evidence.read('supplemental')
    need(corpus['supplementalReceiptSHA256'] == evidence.inputs[evidence.generic['supplemental']]['sha256'], 'actual complete supplemental receipt differs')
    _h['complete_gates'].complete_gates(_g, evidence, initial, final, last, recipe, corpus, supplemental)
    evidence.close()
    _common_cache = {'owner':closure,'evidence':evidence,'pins':pins,'manifest':manifest,'recipe':recipe,
        'oldEvidence':old_evidence,'historicalRecipe':old_recipe,'historicalBefore':old_before,'dual':dual,
        'initial':initial,'final':final,'before':before,'fresh':fresh,'old':old,'ordered':ordered,
        'proofs':proofs,'imports':imports,'native':native,'parent':parent,'oldCommand':old_command}
    return _common_cache


def verify_package(stage, baseline, item, gates, binding):
    """New typed whole closure plus unchanged actual native/pixel page replay."""
    common = common_closure(stage, baseline, gates)
    key = item['oldSHA256']
    need(_index['groups'][key]['binding'] == binding, 'page was not admitted by the explicit typed index')
    package, _ = _t.codec_package(stage, dict(item, codecException=binding))
    typed = package.get('continuation', {})
    need(typed.get('schema') == (PAGE_SCHEMA.removesuffix('/1') + '/2' if common['dual'] else PAGE_SCHEMA) and typed.get('common') == _index['index']['common'], 'typed page/common join differs')
    need(package['kind'] == KIND and package['baselineIndexSHA256'] == _t.sha(baseline / 'index.json')
         and package['gateSettings'] == gates and package['gateSettingsSHA256'] == _t.digest(gates)
         and package['producerSource'] == package['generic']['sources']['corpus_producer.py'],
         'actual original baseline/gate/source package context differs')
    inputs = package['namedInputs']; paths = _t.codec_inputs(stage, baseline, package)
    proof = _t.codec_read(paths[package['producerProof']])
    need(proof == common['proofs'][key] and inputs[package['producerProof']]['sha256']
         == next(row for row in common['final']['files'] if row['oldSHA256']==key)['corpusRepair']['proofSHA256'],
         'unchanged actual native proof raw binding differs')
    imported = key in common['imports']
    expected_proof = ('history/' + common['manifest']['historyId'] + '/' if imported else '') + 'jobs/' + key + '/receipt.json'
    aliases = [row for row in common['final']['files'] if row['oldSHA256'] == key]
    need(all(row['corpusRepair'] == {'proof':expected_proof,'proofSHA256':inputs[package['producerProof']]['sha256'],
             'sourceSHA256':key} for row in aliases), 'exact historical/new alias proof namespace differs')
    need(package['generic']['outputRelativeRoot'] == (common['oldCommand'] if imported else
         Path(common['manifest']['freshOutput']).relative_to(Path(common['recipe']['outputRoot'])).as_posix()),
         'original/new captured worker command namespace differs')
    expected_authority = _h['closed_prefix'].page_authority(common['manifest'], imported)
    need(not common['dual'] or (typed.get('sourceAuthority') == package.get('sourceAuthority') == expected_authority),
         'per-page package cannot choose origin/source authority')
    target = _t.secure(stage / 'bundle', item['target'])
    result = _h['native_reuse'].replay_page(_g, paths, inputs, package, proof, target, item, gates,
        common['initial'], common['final'], common['historicalBefore'] if imported else common['before'],
        _h['evidence_capsule'].native_trace_view(common['old'] if imported else common['fresh']),
        bundle_root=stage / 'bundle', source_authority=expected_authority)
    need(result == common['native']['pages'][key], 'independent native replay differs from actual retained final report')
    if imported:
        need(result == common['imports'][key]['nativeReplay'], 'actual imported native replay differs')
    need(_t.codec_package(stage, dict(item, codecException=binding))[0] == package
         and _t.codec_inputs(stage, baseline, package) == paths, 'page capsule changed before/end')
    common['evidence'].close()
    return {**result, 'releaseDispatch':'typed-continuation/2' if common['dual'] else 'typed-continuation/1', 'ordinaryV3Acceptance':False,
            'historicalWholeRunAccepted':False, 'liveAcceptance':'PENDING'}
