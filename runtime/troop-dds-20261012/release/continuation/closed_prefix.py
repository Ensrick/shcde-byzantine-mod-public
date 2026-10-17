"""Proposed closed-prefix contract. Source only; not approved for execution.

No existing /3 reader is changed. Native validation is delegated to exact frozen
source69 functions; the historical source/resource closure is declared here.
"""
import ast
import copy
import hashlib
import json
import re
import sys
from pathlib import Path
from types import ModuleType

SOURCE_COMMIT = '69fdbcf9cc4c522486a9c3aca10edcd774117a95'
RECIPE_SHA = 'eabb7d3a02edf7630438cddc0c4c88d4760c1a1c8e5d744f17efd8a31230f19e'
NATIVE_GUARD_SHA = '6ba3ecfff219d0cd09df85f9de1421487306d3ecbd0164213bedfb08fb883b0b'
NATIVE_REPLAY_GUARD_SHA = '6f20cc1d01a44b228cf280c665341c913b9b0d97ee7c4a72ba1e790c44fc9ed9'
FRESH_NATIVE_REPLAY_GUARD_SHA = '02fa77d4fc0a12293ac8587d28f6ce6c1b924253cb875da4571082a94672b596'
TRANSACTION_SHA = '98e1b8c53a697a737f04917e98bf16749c3246712eb42efeea7c6997832a4d73'
FULL_CAPS_SHA = 'b0c92c039eb35d551471397f946ea5b0ae2ae27e9b8053aa6b26746499dc17b3'
FRESH_FULL_CAPS_SHA = 'd2aa85428c62f460de03a694df78af542db50638d77b84a11ae22c1d41c3cac3'
ORCHESTRATION_MODULES = frozenset({
    'closed_prefix', 'prefix_ledger', 'native_reuse', 'evidence_capsule',
    'continuation_ledger', 'coordinator_support', 'fresh_continuation',
    'immutable_inputs', 'complete_gates'})
COUNTS = {'mapped_paths': 983, 'source_sha_groups': 817,
          'failed_source_jobs': 338, 'affected_alias_paths': 407}
SOURCE8 = {
    'block_codec.py': '895009f4af7698e00c1b283ed222c5f821a8f6a905ba8bf1901a73d2ad424a50',
    'block_select.py': 'a5e10d369e4dba04e3a91acb3b4ed737f8c6744e42ea9df6707bf1fdeed4f568',
    'corpus_engine.py': '92f4f28c94bddb25de728847bb56f222884b1f2dbabf6e5cb00ee71ae8105c43',
    'corpus_producer.py': '7493baea943b8ac8eac18dbc62822a7d53a616255065c234e8c855055b849c07',
    'corpus_repair.py': 'b96e49d20efded9a3beaffec643f8c3db8427d62d0841d40a103a310c7af8cfe',
    'corpus_resource.py': '4c94b4614e1f5dede38b23ad633a89c6d26b5957328d5319294adbdc4e260764',
    'pipeline.py': 'c1b223ba1a96ef3e7250795987875200d0dc26fc34a85507718e7d18ff89cb71',
    'quality.py': '325b16559ba9a57d33f0f078b1391afbe42e03c28a5742ee888d3def029fa492'}


COHORTS_SHA = 'a8cbef79a3a35e31fe31d5375b01fd2bd81b5f385dd44dac032fad005a726581'
TRANSITIVE_INPUTS = {
    '_work/bc7-dds-20261012/conversion/survey-1/repair-inventory.json':
        '306b35752ac665e6e4902c0c627a86d19fd6f20f64056bf6651577ae0570bf82',
    '_work/bc7-dds-20261012/baseline/art-inventory.json':
        'db218990e56aa27fd0bb60ad507f37de436e1dbd595fcb08289ba006e8f2a194',
}


C3_EXTENSION_SCHEMA = 'troop_dds_C3_separate_historical_authorities/1'
C4_EXTENSION_SCHEMA = 'troop_dds_C4_separate_historical_authorities/1'
C4_CANONICAL_READBACK_SCHEMA = 'private_C4_closed_metadata_canonical_readback/1'
C4_READBACK_ROLES = frozenset({'oldGo', 'oldBefore', 'supervisorResult',
    'observerCompletion', 'ledger', 'checkpoint', 'durableExit'})
C4_EVIDENCE_ROLES = frozenset({'collectorHandoff', 'rawPreservation',
    'independentActorReadback', 'sourceAndShutdown', 'goDataUnion', 'abiAnalysis'})


def require(condition, message):
    if not condition:
        raise ValueError('Closed prefix: ' + message)


def digest(value):
    return hashlib.sha256((json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     allow_nan=False) + '\n').encode()).hexdigest()


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'duplicate JSON key')
        result[key] = value
    return result


def read(path, limit=64 * 1024 ** 2):
    path = Path(path)
    require(path.stat().st_size <= limit, 'metadata byte ceiling exceeded')
    return json.loads(path.read_text(encoding='utf-8-sig'), object_pairs_hook=unique,
                      parse_constant=lambda value: require(False, 'nonfinite JSON'))


def path_key(path):
    value = Path(path)
    require(value.is_absolute() and '..' not in value.parts, 'absolute lexical path required')
    return str(value).replace('\\', '/').casefold()


def relative(value):
    require(isinstance(value, str) and value and '\\' not in value
            and not value.startswith('/') and ':' not in value
            and all(part not in ('', '.', '..') for part in value.split('/')),
            'ordinary relative path required')
    return value


def ref(value):
    require(isinstance(value, dict) and set(value) == {'path', 'sha256', 'bytes'}
            and isinstance(value['sha256'], str) and re.fullmatch('[0-9a-f]{64}', value['sha256'])
            and type(value['bytes']) is int and 0 <= value['bytes'] <= 1024 ** 4,
            'exact path/hash/length reference required')
    path_key(value['path'])
    return value


def _validate_structure_version(manifest, schema):
    """Pure metadata rejection seam; never imports a codec or touches a file."""
    require(manifest.get('schema') == schema, 'manifest schema')
    require(manifest.get('baseSourceCommit') == SOURCE_COMMIT
            and manifest.get('baseRecipeSHA256') == RECIPE_SHA
            and manifest.get('sourceBindings') == SOURCE8
            and manifest.get('expectedCounts') == COUNTS
            and manifest.get('metadataFinalizers') == 168, 'base authority/scope drift')
    require(manifest.get('resumeInPlace') is False and manifest.get('historicalWholeRunAccepted') is False
            and manifest.get('ordinaryV3Acceptance') is False, 'historical/full route relabeling')
    require(type(manifest.get('prefixJobs')) is int and 1 <= manifest['prefixJobs'] <= 338,
            'bounded nonempty closed-job prefix required')
    prior = Path(manifest['historicalOutput']); fresh = Path(manifest['freshOutput'])
    a, b = path_key(prior), path_key(fresh)
    require(a != b and not a.startswith(b + '/') and not b.startswith(a + '/'), 'fresh/prior overlap')
    require(fresh.parent.name == 'corpus-repairs', 'fresh corpus-repairs child required')
    require(re.fullmatch('[0-9a-f]{32}', manifest.get('historyId', '')), 'history namespace')
    rows = manifest['protectedInputs']
    require(isinstance(rows, list) and rows and len(rows) <= 100000, 'bounded protected inventory')
    names = [path_key(ref(row)['path']) for row in rows]
    require(len(names) == len(set(names)), 'protected path alias/collision')
    protected = dict(zip(names, rows))
    require(all(not name.startswith(b + '/') and name != b for name in names), 'fresh output aliases input')
    for name in ('oldGo', 'oldBefore', 'supervisorResult', 'observerCompletion',
                 'acceptedClosureReview', 'ledger', 'checkpoint', 'recipe', 'producer',
                 'nativeGuard', 'transaction', 'artInventory', 'jobAllowanceSource'):
        row = ref(manifest[name])
        require(protected.get(path_key(row['path'])) == row, 'unprotected/different required input: ' + name)
    require(manifest['recipe']['sha256'] == RECIPE_SHA
            and manifest['producer']['sha256'] == SOURCE8['corpus_producer.py'], 'base source/recipe raw pin')
    require(manifest['nativeGuard']['sha256'] == NATIVE_GUARD_SHA
            and manifest['transaction']['sha256'] == TRANSACTION_SHA,
            'fixed native guard/transaction authority differs')
    require(manifest['jobAllowanceSource']['sha256'] == (FRESH_FULL_CAPS_SHA if is_dual(manifest) else FULL_CAPS_SHA),
            'historical/fresh JobAllowance source authority differs')
    require(type(manifest['cutoffBytes']) is int and 0 < manifest['cutoffBytes'] <= manifest['ledger']['bytes']
            and re.fullmatch('[0-9a-f]{64}', manifest['cutoffSHA256']), 'ledger cutoff')
    require(isinstance(manifest.get('pageProofs'), list) and len(manifest['pageProofs']) == manifest['prefixJobs'],
            'exact prefix proof count')
    for row in manifest['pageProofs']:
        require(isinstance(row.get('sourceSHA256'), str) and re.fullmatch('[0-9a-f]{64}', row['sourceSHA256'])
                and path_key(ref(row['proof'])['path']) in set(names), 'unprotected/noncanonical page proof')
    if 'readOnlyHistoryInput' in manifest:
        row = ref(manifest['readOnlyHistoryInput'])
        require(protected.get(path_key(row['path'])) == row, 'Readonly INPUT descriptor must be exact protected metadata')
    return manifest


DUAL_SCHEMA = 'troop_dds_closed_prefix_continuation/2'
CHANGED_SOURCES = frozenset({'corpus_engine.py', 'corpus_producer.py', 'corpus_resource.py'})
FRESH_SOURCE_COMMIT = '8a89e198d9655acf0fa86229eeca3593592445f6'  # Genuine converter commit; separate helper export authority follows.
FRESH_SOURCE8 = {**SOURCE8,
    'corpus_engine.py': '73847264c301c995605995691eb90abcf88b6cbb728005a9e23184ed2c33cd2e',
    'corpus_producer.py': '9210a9be6ab4523d677125b49d1e96ad0b44f63ce5d8b70a32bb9ae2c0dd8137',
    'corpus_resource.py': '53573c3ccb1a38110ac5ee5cea43e94b057eca9fb2b8986489c5fe6139a95443'}  # Exact converter source8; independently admitted actual export remains required.
SOURCE_REL = 'runtime/troop-dds-20261012/conversion/'


def is_dual(manifest):
    return manifest.get('schema') == DUAL_SCHEMA


def _protected_reference(manifest, declared):
    ref(declared)
    rows = {path_key(row['path']): row for row in manifest['protectedInputs']}
    require(len(rows) == len(manifest['protectedInputs'])
            and rows.get(path_key(declared['path'])) == declared,
            'dual authority is outside exact protected inputs')
    return declared


def validate_fresh_structure(manifest):
    fresh = manifest.get('freshAuthority')
    require(type(fresh) is dict and set(fresh) == {
        'sourceCommit', 'recipe', 'sourceExport', 'sourceBindings', 'sourceFiles'},
        'explicit independently admitted fresh authority tuple required')
    require(type(fresh['sourceCommit']) is str and re.fullmatch('[0-9a-f]{40}', fresh['sourceCommit'])
            and fresh['sourceCommit'] == FRESH_SOURCE_COMMIT,
            'genuine distinct fresh source commit required')
    bindings, files = fresh['sourceBindings'], fresh['sourceFiles']
    require(type(bindings) is dict and type(files) is dict and set(bindings) == set(files) == set(SOURCE8)
            and all(type(value) is str and re.fullmatch('[0-9a-f]{64}', value) for value in bindings.values())
            and bindings == FRESH_SOURCE8,
            'only actual engine/producer/resource source successors are permitted')
    for name, declared in files.items():
        _protected_reference(manifest, declared)
        require(Path(declared['path']).name == name and declared['sha256'] == bindings[name]
                and declared['bytes'] > 0, 'fresh source role/file/raw hash differs')
    require(len({path_key(row['path']) for row in files.values()}) == 8,
            'fresh source file aliases')
    replay_guard = _protected_reference(manifest, manifest['nativeReplayGuard'])
    require(replay_guard['sha256'] == FRESH_NATIVE_REPLAY_GUARD_SHA
            and replay_guard['bytes'] > 0
            and path_key(replay_guard['path']) != path_key(manifest['nativeGuard']['path']),
            'separate fixed conditional native replay guard required')
    _protected_reference(manifest, fresh['recipe'])
    _protected_reference(manifest, fresh['sourceExport'])
    require(fresh['recipe']['sha256'] != RECIPE_SHA and fresh['recipe']['bytes'] > 0,
            'fresh recipe must have its own genuine raw identity')
    _protected_reference(manifest, manifest['historicalSourceExport'])
    historical_files = manifest.get('historicalSourceFiles')
    require(type(historical_files) is dict and set(historical_files) == set(SOURCE8),
            'complete exact historical source file roles required')
    for name, declared in historical_files.items():
        _protected_reference(manifest, declared)
        require(Path(declared['path']).name == name and declared['sha256'] == SOURCE8[name]
                and declared['bytes'] > 0, 'historical source69 raw file identity differs')
    require(len({path_key(row['path']) for row in historical_files.values()}) == 8,
            'historical source file aliases')
    return fresh


def validate_structure(manifest):
    schema = DUAL_SCHEMA if is_dual(manifest) else 'troop_dds_closed_prefix_continuation/1'
    _validate_structure_version(manifest, schema)
    if is_dual(manifest):
        validate_fresh_structure(manifest)
    else:
        require('freshAuthority' not in manifest and 'nativeReplayGuard' not in manifest,
                'fresh identity/replay guard requires typed manifest/2')
    return manifest


FRAME_ADAPTIVE_SETTINGS = {
    'version': 'frame_adaptive_v1', 'denominator': 64,
    'numerators': [0, 64, 256, 512, 1024, 2048, 4096, 8192, 16384, 32768, 65536, 131072, 262144],
    'contributorsPerFailedFrame': 10, 'maximumAdaptiveCandidates': 13,
    'fitBudgetIndex': 0, 'contextScore': 'sum_all_original_alias_contexts',
    'rawAlphaPopulation': 'any_original_rgba_nonzero',
}


def frame_adaptive_recipe(recipe, expected, *, engine_settings=None):
    """Only the separately root-selected current source tuple admits this policy."""
    require(type(expected) is dict and set(expected) == {
                'origin', 'sourceCommit', 'recipeSHA256', 'sourceBindings', 'sourceExport'}
            and expected['origin'] == 'fresh' and expected['sourceCommit'] == FRESH_SOURCE_COMMIT
            and expected['sourceBindings'] == FRESH_SOURCE8
            and type(expected['recipeSHA256']) is str
            and re.fullmatch('[0-9a-f]{64}', expected['recipeSHA256'])
            and expected['recipeSHA256'] != RECIPE_SHA
            and recipe['sourceCommit'] == expected['sourceCommit']
            and recipe['sourceBindings'] == expected['sourceBindings']
            and recipe.get('schema') == 'troop_dds_corpus_repair_recipe/3'
            and recipe.get('maskSelectionPolicy') == 'frame_adaptive_v1'
            and digest(recipe.get('maskFrameAdaptivePolicy')) == digest(FRAME_ADAPTIVE_SETTINGS),
            'frame_adaptive_v1 requires exact root-admitted current recipe/source authority')
    ref(expected['sourceExport'])
    if engine_settings is not None:
        require(digest(engine_settings) == digest(FRAME_ADAPTIVE_SETTINGS),
                'actual held current engine policy literal differs')
    return True


def frame_adaptive_engine_settings(source):
    """Parse one literal from held exact source bytes, without importing it."""
    tree = ast.parse(source.decode('utf-8-sig'))
    values = [node for node in tree.body if isinstance(node, ast.Assign)
              and any(isinstance(target, ast.Name) and target.id == 'FRAME_ADAPTIVE_SETTINGS'
                      for target in node.targets)]
    require(len(values) == 1 and len(values[0].targets) == 1,
            'one actual current engine adaptive policy literal required')
    return ast.literal_eval(values[0].value)


def frame_adaptive_stage_skips(page, recipe):
    """Versioned mask metadata only; final real-file/native gates remain required."""
    stages = page['stages']
    require(page.get('role') == 'mask' and page.get('passed') is True
            and page.get('schema') == 'troop_dds_corpus_native_page_proof/3'
            and page.get('DIAGNOSTIC_ONLY') is False and page.get('nativePayloadProof') is True
            and page['gates']['passed'] is True
            and len(stages) in (1, 2)
            and all(type(row['stage']) is int for row in stages)
            and [row['stage'] for row in stages] == list(range(len(stages)))
            and all(row['gates']['passed'] is (index == len(stages) - 1)
                    for index, row in enumerate(stages)), 'frame_adaptive_v1 native mask stage shape differs')
    require(set(stages[-1]) == {'stage', 'gates'}, 'final adaptive stage must be an ordinary real-file gate')
    if len(stages) == 1:
        return set()
    first = stages[0]
    require(type(first['gates'].get('physicalHardHoles')) is int
            and first['gates']['physicalHardHoles'] >= 0,
            'adaptive physical hole count must be an exact nonnegative integer')
    def search(value, passed):
        require(type(value) is dict and value.get('policy') == 'frame_adaptive_v1'
                and value.get('passed') is passed and value.get('nativePageProof') is False
                and type(value.get('weightedGateCalls')) is int and 0 <= value['weightedGateCalls'] <= 13
                and type(value.get('adaptiveGateCalls')) is int and 0 <= value['adaptiveGateCalls'] <= 13,
                'actual versioned adaptive search summary differs')
        fields = {'policy', 'weightedGateCalls', 'adaptiveGateCalls', 'passed', 'nativePageProof', 'stopReason'}
        reason = value.get('stopReason')
        if passed and reason == 'WEIGHTED_WHOLE_GATE_PASS':
            require(set(value) == fields | {'numerator'} and 1 <= value['weightedGateCalls'] <= 13
                    and value['adaptiveGateCalls'] == 0
                    and type(value.get('numerator')) is int
                    and value['numerator'] == FRAME_ADAPTIVE_SETTINGS['numerators'][value['weightedGateCalls'] - 1],
                    'weighted whole-gate success ordinal differs')
        elif passed and reason == 'ADAPTIVE_WHOLE_GATE_PASS':
            require(set(value) == fields | {'candidateIndex', 'blockPolicySHA256'}
                    and value['weightedGateCalls'] == 13 and value['adaptiveGateCalls'] >= 1
                    and type(value.get('candidateIndex')) is int
                    and value['candidateIndex'] == value['adaptiveGateCalls'] - 1
                    and type(value.get('blockPolicySHA256')) is str
                    and re.fullmatch('[0-9a-f]{64}', value['blockPolicySHA256']),
                    'adaptive whole-gate success ordinal/policy differs')
        else:
            require(not passed and set(value) == fields and reason in {
                'PHYSICAL_HOLES_REMAIN', 'NO_TESTED_SAFE_FRAME_PREFIX',
                'RAW_ALPHA_RED_WITH_ALL_FRAMES_PASS', 'NO_BLOCK_POLICY_CHANGE',
                'MAXIMUM_ADAPTIVE_CANDIDATES'}, 'unknown/unsuccessful adaptive search verdict')
            require((reason == 'PHYSICAL_HOLES_REMAIN' and value['weightedGateCalls'] <= 12
                        and value['adaptiveGateCalls'] == 0)
                    or (reason == 'NO_TESTED_SAFE_FRAME_PREFIX' and value['weightedGateCalls'] == 13
                        and value['adaptiveGateCalls'] == 0)
                    or (reason in {'RAW_ALPHA_RED_WITH_ALL_FRAMES_PASS', 'NO_BLOCK_POLICY_CHANGE'}
                        and value['weightedGateCalls'] == 13 and 1 <= value['adaptiveGateCalls'] <= 13)
                    or (reason == 'MAXIMUM_ADAPTIVE_CANDIDATES' and value['weightedGateCalls'] == 13
                        and value['adaptiveGateCalls'] == 13), 'failed official search counters differ')
    if 'fit' not in first:
        require(set(first) == {'stage', 'gates', 'officialAdaptiveSearch'}
                and first['gates']['physicalHardHoles'] == 0,
                'fit omission requires only a zero-hole official search')
        search(first['officialAdaptiveSearch'], True)
        return {0}
    require(set(first) in ({'stage', 'gates', 'fit', 'adaptiveSearch'},
                           {'stage', 'gates', 'officialAdaptiveSearch', 'fit', 'adaptiveSearch'}),
            'fitted adaptive mask stage fields differ')
    require(('officialAdaptiveSearch' in first) is (first['gates']['physicalHardHoles'] == 0),
            'official search presence must match the original zero-hole gate')
    if 'officialAdaptiveSearch' in first:
        require(first['gates']['physicalHardHoles'] == 0, 'official search requires zero physical holes')
        search(first['officialAdaptiveSearch'], False)
    fit = first['fit']
    require(type(fit) is dict and set(fit) == {
                'blocksAttempted', 'selectionImprovements', 'elapsedSeconds', 'completeFrameProof'}
            and type(fit['blocksAttempted']) is int and 1 <= fit['blocksAttempted'] <= recipe['maximumBlocksPerStage']
            and type(fit['selectionImprovements']) is int and fit['selectionImprovements'] == 0
            and type(fit['elapsedSeconds']) in (int, float) and 0 <= fit['elapsedSeconds'] < float('inf')
            and fit['completeFrameProof'] is False,
            'actual FIRST-budget collection result differs; it is not a complete frame proof')
    search(first['adaptiveSearch'], True)
    return set()


def validate_dual_recipe_policy(old_recipe, recipe, *, current_source_authority=None, engine_settings=None):
    """Only root-pinned fresh512 may add the explicit current adaptive policy."""
    adaptive = recipe.get('maskSelectionPolicy') == 'frame_adaptive_v1'
    changed = {'sourceCommit', 'sourceBindings', 'controllerSource', 'stageSeconds', 'fullExecution'}
    added = {'fitBatchLimit'}
    if adaptive:
        require(engine_settings is not None, 'held engine policy literal required before current admission')
        frame_adaptive_recipe(recipe, current_source_authority, engine_settings=engine_settings)
        changed.add('maskSelectionPolicy'); added.add('maskFrameAdaptivePolicy')
    require('fitBatchLimit' not in old_recipe and 'maskFrameAdaptivePolicy' not in old_recipe
            and type(recipe.get('fitBatchLimit')) is int and recipe['fitBatchLimit'] == 512
            and set(recipe) == set(old_recipe) | added
            and all(recipe[name] == value for name, value in old_recipe.items() if name not in changed),
            'fresh recipe changes quality, fitter, inputs, ranking, resource policy or limits')
    old_policy, policy = old_recipe['fullExecution'], recipe['fullExecution']
    require(type(old_policy) is dict and type(policy) is dict
            and set(old_policy) == set(policy)
            and all(policy[name] == value for name, value in old_policy.items() if name != 'stageSeconds'),
            'fresh stage allocation changes another full operator field')
    require(type(old_recipe['stageSeconds']) is int and old_recipe['stageSeconds'] == 2400
            and type(old_policy['stageSeconds']) is int and old_policy['stageSeconds'] == 2400
            and type(recipe['stageSeconds']) is int and type(policy['stageSeconds']) is int
            and recipe['stageSeconds'] == policy['stageSeconds']
            and recipe['stageSeconds'] in (2400, 3000),
            'only consistent integer legacy2400 or approved3000 stage allocation is permitted')
    require((policy['aggregateFitSecondsPerJob'], policy['jobWorkSeconds'],
             policy['subjectWorkSeconds'], policy['tailReserveSeconds'], policy['totalSeconds'])
                == (3600, 4200, 43200, 300, 43500),
            'original aggregate/job/subject/tail/total allowances must remain exact')


def validate_dual_authorities(manifest, admission, pins):
    """Join a root-admitted fresh export without rewriting old source69 inputs."""
    fresh = validate_fresh_structure(manifest)
    require(admission.get('freshAuthority') == fresh,
            'fresh authority must equal separately root-admitted tuple')
    old_go = pins.read(manifest['oldGo'])
    old_export = pins.read(manifest['historicalSourceExport'])
    require(old_go['pins'].get(manifest['historicalSourceExport']['path'])
                == manifest['historicalSourceExport']['sha256']
            and old_export.get('schema') == 'troop_dds_committed_source_export/1'
            and old_export['sourceCommit'] == SOURCE_COMMIT,
            'historical source export is not genuine old GO-pinned source69')
    for name, declared in manifest['historicalSourceFiles'].items():
        require(old_go['pins'].get(declared['path']) == declared['sha256']
                and old_export['sourceBindings'].get(SOURCE_REL + name) == SOURCE8[name]
                and pins.fingerprint(declared['path']) == declared['sha256']
                and pins.length(declared['path']) == declared['bytes'],
                'historical source/export/held raw identity differs')
    exported = pins.read(fresh['sourceExport'])
    require(exported.get('schema') == 'troop_dds_committed_source_export/1'
            and exported['sourceCommit'] == fresh['sourceCommit'], 'actual fresh export commit differs')
    for name, declared in fresh['sourceFiles'].items():
        require(exported['sourceBindings'].get(SOURCE_REL + name) == fresh['sourceBindings'][name]
                and pins.fingerprint(declared['path']) == declared['sha256']
                and pins.length(declared['path']) == declared['bytes'],
                'fresh source/export/held raw identity differs')
    old_recipe, recipe = pins.read(manifest['recipe']), pins.read(fresh['recipe'])
    require(old_recipe['sourceCommit'] == SOURCE_COMMIT and old_recipe['sourceBindings'] == SOURCE8
            and recipe['sourceCommit'] == fresh['sourceCommit']
            and recipe['sourceBindings'] == fresh['sourceBindings'], 'old/new actual recipe source identity differs')
    settings = (frame_adaptive_engine_settings(pins.bytes(fresh['sourceFiles']['corpus_engine.py']['path']))
                if recipe.get('maskSelectionPolicy') == 'frame_adaptive_v1' else None)
    validate_dual_recipe_policy(old_recipe, recipe,
        current_source_authority=page_authority(manifest, False), engine_settings=settings)
    return fresh


def page_authority(manifest, imported):
    """Only an independently admitted imported-source membership selects origin."""
    if not is_dual(manifest):
        return None
    fresh = manifest['freshAuthority']
    return {'origin': 'historical' if imported else 'fresh',
            'sourceCommit': SOURCE_COMMIT if imported else fresh['sourceCommit'],
            'recipeSHA256': RECIPE_SHA if imported else fresh['recipe']['sha256'],
            'sourceBindings': dict(SOURCE8 if imported else fresh['sourceBindings']),
            'sourceExport': manifest['historicalSourceExport'] if imported else fresh['sourceExport']}


def validate_captured_orchestration(manifest, admission, pins, captured_modules):
    """Bind the future caller's actual captured modules to exact root admission.

    The trusted captured-source loader supplies __capturedSourceSHA256 from the
    raw buffer it actually compiled. A module's declaration alone is insufficient:
    root-admitted/protected bytes, canonical source identity and sys.modules must
    all agree. This validator never imports or executes an orchestration module.
    """
    declared = manifest.get('orchestrationSources')
    admitted = admission.get('orchestrationSources')
    require(type(declared) is dict and type(admitted) is dict
            and len(declared) == len(admitted) == len(ORCHESTRATION_MODULES)
            and declared == admitted, 'exact root-admitted orchestration inventory differs')
    require(type(captured_modules) is dict
            and set(captured_modules) == ORCHESTRATION_MODULES,
            'captured module names missing/extra/duplicate/case-aliased')
    protected_rows = manifest['protectedInputs']
    require(type(protected_rows) is list and 0 < len(protected_rows) <= 100000,
            'bounded protected orchestration inputs required')
    protected = {}
    for row in protected_rows:
        ref(row)
        key = path_key(row['path'])
        require(key not in protected, 'protected orchestration path alias')
        protected[key] = row
    seen_names, seen_paths, seen_objects = set(), set(), set()
    for source, expected_sha in declared.items():
        require(isinstance(source, str) and 0 < len(source) <= 32767
                and isinstance(expected_sha, str) and re.fullmatch('[0-9a-f]{64}', expected_sha),
                'orchestration source path/hash malformed')
        key = path_key(source)
        path = Path(source)
        module_name = path.stem
        require(module_name in ORCHESTRATION_MODULES and path.name == module_name + '.py'
                and module_name not in seen_names and key not in seen_paths,
                'orchestration module filename/duplicate/case alias differs')
        canonical = path.resolve(strict=True)
        require(path.as_posix() == canonical.as_posix(), 'orchestration source path is not canonical')
        require(key in protected and protected[key]['sha256'] == expected_sha,
                'orchestration source is outside exact protected admission')
        module = captured_modules[module_name]
        require(isinstance(module, ModuleType) and id(module) not in seen_objects
                and module.__name__ == module_name and sys.modules.get(module_name) is module,
                'captured module object/name/sys.modules identity differs')
        module_file = getattr(module, '__file__', None)
        require(isinstance(module_file, str) and len(module_file) <= 32767,
                'captured module lacks bounded source filename')
        path_key(module_file)
        actual_path = Path(module_file)
        require(actual_path.name == module_name + '.py'
                and actual_path.as_posix() == canonical.as_posix()
                and actual_path.resolve(strict=True).as_posix() == canonical.as_posix(),
                'captured module source filename/canonical path differs')
        require(pins.fingerprint(source) == expected_sha
                and pins.length(source) == protected[key]['bytes']
                and getattr(module, '__capturedSourceSHA256', None) == expected_sha,
                'actual captured bytes differ from held/root-admitted source')
        seen_names.add(module_name); seen_paths.add(key); seen_objects.add(id(module))
    require(seen_names == ORCHESTRATION_MODULES, 'exact nine captured orchestration modules required')
    return {'schema': 'troop_dds_captured_orchestration_validation/1', 'passed': True,
            'moduleCount': len(seen_names), 'orchestrationSourcesSHA256': digest(declared),
            'actualCapturedBufferDigestRequired': True, 'rootAdmissionJoined': True}


def _historical_source_closure_for_extension(manifest, state, pins, extension_schema):
    """Join original separate authorities, never fabricate producer AFTER.

    The original closing maps hash GO.pins plus GO itself. GO.dataInputPins are
    a disjoint separately held inventory, not rows in those closing hash maps.
    Two other BEFORE metadata identities are transitively fixed by the genuine
    GO-pinned and closing-hashed COHORTS source. No other extension is accepted.
    """
    docs = {name: pins.read(manifest[name]) for name in ('oldGo', 'oldBefore',
             'supervisorResult', 'observerCompletion', 'acceptedClosureReview')}
    go, before, supervisor, observer, review = (docs[name] for name in (
        'oldGo', 'oldBefore', 'supervisorResult', 'observerCompletion', 'acceptedClosureReview'))
    require(go.get('sourceCommit') == SOURCE_COMMIT and go.get('counts') == COUNTS
            and go.get('executionApproved') is True and go.get('fullCorpusExecutionApproved') is True,
            'genuine old admitted authority required')
    require(go['limits'] == manifest['limits'], 'historical/new owned limits cannot change')
    require(path_key(go['output']) == path_key(manifest['historicalOutput']), 'old output identity')
    expected = dict(go['pins'])
    expected[manifest['oldGo']['path']] = manifest['oldGo']['sha256']
    expected = {path_key(path): sha for path, sha in expected.items()}
    require(len(expected) == len(go['pins']) + 1, 'old GO self/alias collision')
    for label, observed in (('supervisor', supervisor['finallyInputPins']), ('observer', observer['afterPins'])):
        normalized = {path_key(path): row for path, row in observed.items()}
        require(len(normalized) == len(observed) and set(normalized) == set(expected), label + ' exact closure membership')
        require(all(row.get('matches') is True and row.get('sha256') == expected[path]
                    for path, row in normalized.items()), label + ' actual closing pin mismatch')

    data = {path_key(path): sha for path, sha in go['dataInputPins'].items()}
    require(len(data) == len(go['dataInputPins']) == 2464 and not set(data) & set(expected)
            and all(isinstance(sha, str) and re.fullmatch('[0-9a-f]{64}', sha) for sha in data.values())
            and observer['heldDataInputPaths'] == len(data),
            'exact original disjoint held data declaration required')
    require(observer['inputMembership']['beforeWork']['passed'] is True
            and observer['inputMembership']['closure']['passed'] is True
            and observer['membershipErrors'] == {} and observer['finalCounterErrors'] == []
            and supervisor['finalCounterError'] is None and supervisor['finalClosureError'] is None,
            'old source/membership closure incomplete')
    # Recorded scans establish ordinary membership, not payload after-hashes.
    # The original read-sharing-only locks establish data immutability through
    # work/exit; the actual durable exit records their eventual closure below.
    for phase in ('beforeWork', 'closure'):
        scan = observer['inputMembership'][phase]
        require(scan.get('payloadBytesRead') == 0 and scan.get('payloadHashesComputed') == 0,
                'recorded membership basis must remain metadata only')
        for role, count, root in (('baseline', 1481, Path(state['root']) / 'baseline/art'),
                                  ('candidate', 1481, Path(state['root']) / state['recipe']['candidateInput'])):
            tree = scan['trees'][role]
            require(tree.get('passed') is True and tree.get('files') == count
                    and path_key(tree['root']) == path_key(root), 'actual old ordinary tree membership differs')
    quiescence = supervisor['failedSubjectOwnedJobQuiescence']
    require(supervisor['passed'] is False and supervisor['closureComplete'] is False
            and supervisor['failedSubjectOwnedJobQuiescenceError'] is None
            and quiescence['passed'] is True and quiescence['observedActiveProcesses'] == 0
            and observer['observedSupervisorExit'] is True and type(observer['supervisorExitCode']) is int,
            'actual old failed run exit/owned-job quiescence required')
    require(review.get('preservationAndMetadataReadbackPassed') is True
            and review.get('actualRunPassed') is False and review.get('fullCorpusAccepted') is False
            and review.get('durableHeldInputHandlesClosed') is True
            and review.get('inputMembershipBeforeAndClosureRecordedPass') is True,
            'accepted independent old closure review required')
    records = {path_key(path): row for path, row in review['records'].items()}
    require(len(records) == len(review['records']), 'independent readback path collision')
    for name in ('oldGo', 'oldBefore', 'supervisorResult', 'observerCompletion', 'ledger', 'checkpoint'):
        declared = manifest[name]
        row = records.get(path_key(declared['path']))
        require(row is not None and row['sha256'] == declared['sha256']
                and row['bytes'] == declared['bytes'], 'independent old readback does not bind ' + name)

    extension = manifest['historicalAuthorityExtension']
    require(type(extension) is dict and set(extension) == {'schema', 'cohorts', 'durableExit', 'transitiveInputs'}
            and extension['schema'] == extension_schema,
            'explicit bounded C3 authority extension required' if extension_schema == C3_EXTENSION_SCHEMA
            else 'explicit bounded C4 authority extension required')
    require(type(extension['transitiveInputs']) is list and len(extension['transitiveInputs']) == 2,
            'only the exact two original transitive metadata inputs are allowed')
    protected = {path_key(row['path']): row for row in manifest['protectedInputs']}
    require(len(protected) == len(manifest['protectedInputs']), 'protected authority alias/collision')
    for declared in (extension['cohorts'], extension['durableExit'], *extension['transitiveInputs']):
        ref(declared)
        require(protected.get(path_key(declared['path'])) == declared, 'unprotected historical extension input')
    cohort_ref = extension['cohorts']
    require(cohort_ref['sha256'] == COHORTS_SHA
            and path_key(cohort_ref['path']) == path_key(state['named']['cohorts'])
            and state['recipe']['namedInputs']['cohorts']['sha256'] == COHORTS_SHA
            and expected.get(path_key(cohort_ref['path'])) == COHORTS_SHA,
            'transitive authority must be actual GO-pinned and closing-hashed COHORTS')
    cohorts = pins.read(cohort_ref)
    require(cohorts.get('schema') == 'troop_dds_repair_generalization_metadata_census/1',
            'actual transitive cohort schema differs')
    exit_ref = extension['durableExit']
    exit_record = records.get(path_key(exit_ref['path']))
    require(exit_record is not None and exit_record['sha256'] == exit_ref['sha256']
            and exit_record['bytes'] == exit_ref['bytes'], 'durable exit is not accepted raw original')
    durable_exit = pins.read(exit_ref)
    require(durable_exit.get('schema') == 'private_wmi_observer_exit/1'
            and durable_exit.get('passed') is False and durable_exit.get('heldInputHandlesClosed') is True
            and type(durable_exit.get('observerExitCode')) is int
            and durable_exit['observerExitCode'] != 0,
            'actual failed durable observer exit/held-handle closure required')

    transitive = {}
    declared_transitive = {path_key(row['path']): row for row in extension['transitiveInputs']}
    require(len(declared_transitive) == 2, 'transitive alias/collision')
    for relative, sha in TRANSITIVE_INPUTS.items():
        path = Path(state['root']).parent.parent / relative
        key = path_key(path)
        row = declared_transitive.get(key)
        require(cohorts['inputs'].get(relative) == sha and row is not None and row['sha256'] == sha
                and key not in expected and key not in data,
                'unbound, overlapping or different transitive metadata authority')
        transitive[key] = sha

    before_normalized = {path_key(path): sha for path, sha in before.items()}
    require(len(before_normalized) == len(before), 'producer BEFORE path alias/collision')
    authority = {**expected, **data, **transitive}
    require(before and before == state['before'], 'old/current complete source/tool/art input map differs')
    require(all(authority.get(path) == sha for path, sha in before_normalized.items())
            and all(before_normalized.get(path) == sha for path, sha in {**data, **transitive}.items()),
            'producer BEFORE does not join exact original separate authorities')
    require(all(pins.fingerprint(path) == sha for path, sha in before.items()),
            'current before map is outside fresh protected inputs')
    return {'schema': 'troop_dds_historical_source_closure/2', 'passed': True,
            'historicalWholeRunAccepted': False, 'originalProducerAfterPresent': False,
            'oldBeforeSHA256': manifest['oldBefore']['sha256'], 'currentBeforeDigest': digest(state['before']),
            'sourceCommit': SOURCE_COMMIT, 'recipeSHA256': manifest['baseRecipeSHA256'],
            'originalMetadataRefs': {name: manifest[name] for name in docs},
            'historicalAuthorityExtension': extension,
            'exactClosingPinCount': len(expected), 'protectedDataCount': len(data),
            'transitiveMetadataCount': len(transitive),
            'sourceClosureBasis': 'Original GO/source closing hashes; separately declared immutable held data; exactly two COHORTS-bound metadata inputs; actual durable handle-closure return and accepted independent readback',
            'membershipBasis': 'Recorded ordinary tree scans read/hash zero payload bytes; no data AFTER map is fabricated'}


def historical_source_closure(manifest, state, pins):
    """Retain the C3 route; admit only explicitly typed genuine C4 metadata."""
    extension = manifest.get('historicalAuthorityExtension')
    review = pins.read(manifest['acceptedClosureReview'])
    require(review.get('schema') != C4_CANONICAL_READBACK_SCHEMA
            or (type(extension) is dict and extension.get('schema') == C4_EXTENSION_SCHEMA),
            'C4 canonical readback requires explicit C4 authority extension')
    if type(extension) is not dict or extension.get('schema') != C4_EXTENSION_SCHEMA:
        return _historical_source_closure_for_extension(manifest, state, pins, C3_EXTENSION_SCHEMA)
    require(review.get('schema') == C4_CANONICAL_READBACK_SCHEMA
            and review.get('executionApproved') is False
            and review.get('historicalWholeRunAccepted') is False
            and review.get('nativePrefixAcceptance') is False
            and review.get('prefixImportApproved') is False,
            'genuine C4 closed-metadata-only canonical readback required')
    declared = review.get('roleRefs')
    require(type(declared) is dict and set(declared) == C4_READBACK_ROLES,
            'exact C4 canonical raw role references required')
    for name, row in declared.items():
        ref(row)
        expected = extension['durableExit'] if name == 'durableExit' else manifest[name]
        require(row == expected, 'C4 canonical raw role differs from actual manifest: ' + name)
    evidence = review.get('evidenceRefs')
    require(type(evidence) is dict and set(evidence) == C4_EVIDENCE_ROLES,
            'exact C4 canonical provenance references required')
    protected = {path_key(row['path']): row for row in manifest['protectedInputs']}
    require(len(protected) == len(manifest['protectedInputs']), 'C4 provenance protected alias/collision')
    for row in evidence.values():
        ref(row)
        require(protected.get(path_key(row['path'])) == row
                and pins.fingerprint(row['path']) == row['sha256']
                and pins.length(row['path']) == row['bytes'],
                'C4 canonical provenance is not exact held/protected metadata')
    # The unchanged core independently rejoins actual original GO closing maps,
    # separate held data, fixed COHORTS/two transitive authorities and BEFORE.
    return _historical_source_closure_for_extension(manifest, state, pins, C4_EXTENSION_SCHEMA)


def prefix_phase_span(resource, jobs, proofs, *, imports=None, finalizer=False,
                      current_recipe=None, current_source_authority=None):
    """Require original serial order, ending after each real checkpoint."""
    imports = imports or {}
    admitted = [value['admit'] for value in resource['leases'].values()]
    cursor = 0
    def take(phase, job=None, stage=None):
        nonlocal cursor
        require(cursor < len(admitted) and (admitted[cursor]['phase'], admitted[cursor]['job'],
                admitted[cursor]['stage']) == (phase, job, stage), 'prefix phase/job/stage order')
        value = admitted[cursor]; cursor += 1
        require(resource['leases'][value['leaseId']]['settle'] is not None, 'unsettled included phase')
        return value
    take('shared_tree')
    for job in jobs:
        key = job['source_sha256']; page = proofs[key]; stages = page['stages']
        if key in imports:
            admission = take('import_page', key)
            require(admission['leaseId'] == imports[key]['importLeaseId'], 'fresh import certificate lease')
            take('checkpoint')
            continue
        require(1 <= len(stages) <= 4 and [row['stage'] for row in stages] == list(range(len(stages)))
                and all(row['gates']['passed'] is (index == len(stages) - 1)
                        for index, row in enumerate(stages)), 'original stage verdict/order')
        skipped = set()
        if current_recipe is not None and current_recipe.get('maskSelectionPolicy') == 'frame_adaptive_v1':
            frame_adaptive_recipe(current_recipe, current_source_authority)
            require(page['sourceCommit'] == current_source_authority['sourceCommit']
                    and page['sourceBindings'] == current_source_authority['sourceBindings']
                    and page['recipeSHA256'] == current_source_authority['recipeSHA256']
                    and page['role'] == job['role'], 'current adaptive phase proof authority/role differs')
            if job['role'] == 'mask':
                skipped = frame_adaptive_stage_skips(page, current_recipe)
        take('job_setup_official', key)
        for stage in range(len(stages)):
            take('frame_gate', key, stage)
            if stage == len(stages) - 1 or stage in skipped:
                continue
            opening = take('fit_stage_open', key, stage)
            owner = resource['scopes'].get(opening['stageScopeId'])
            require(owner and owner['ended'] and owner['job'] == key and owner['stage'] == stage,
                    'historical ended fit scope')
            count = requests = 0
            while cursor < len(admitted) and admitted[cursor]['phase'] == 'fit_batch':
                batch = take('fit_batch', key, stage)
                require(batch['stageScopeId'] == owner['stageScopeId'] and batch['batch']['index'] == count,
                        'historical contiguous fit batch')
                count += 1; requests += batch['batch']['recordCount']
            closing = take('fit_stage_close', key, stage)
            require(closing['stageScopeId'] == owner['stageScopeId']
                    and (requests, count) == (owner['usedRequests'], owner['usedBatches']), 'historical fit totals')
        publication = take('page_publish', key)
        require(publication['leaseId'] == page['resourceLeaseId'], 'historical proof publication lease')
        take('checkpoint')
    if finalizer:
        take('finalizer')
    require(cursor == len(admitted), 'prefix contains extra/started/finalizer work')


def checkpoint_rows(initial, checkpoint, jobs, proofs):
    require(checkpoint.get('complete') is False and checkpoint.get('corpusRepairRedSources') == [],
            'incomplete clean prefix checkpoint required')
    old = {row['source']: row for row in initial['files']}
    current = {row['source']: row for row in checkpoint['files']}
    require(len(old) == len(initial['files']) == len(current) == len(checkpoint['files']) == 983
            and set(old) == set(current), 'checkpoint complete mapped set')
    prefix = {job['source_sha256']: job for job in jobs}
    for path, row in current.items():
        original = old[path]
        if original['oldSHA256'] not in prefix:
            require(row == original, 'checkpoint changes a nonprefix row')
            continue
        page = proofs[original['oldSHA256']]
        require(all(row[key] == original[key] for key in ('source', 'target', 'oldSHA256', 'role',
                'logicalWidth', 'logicalHeight', 'width', 'height')), 'checkpoint original geometry/role')
        require(row['newSHA256'] == page['candidate']['sha256'] and row['format'] == 'BC7_UNORM'
                and row['corpusRepair']['sourceSHA256'] == original['oldSHA256']
                and row['corpusRepair']['proof'] == 'jobs/' + original['oldSHA256'] + '/receipt.json',
                'checkpoint candidate/proof alias binding')
    return current


def import_bound(state, job, copies, producer):
    """Conservative actual copies, alias replacement and unchanged frame-gate bound."""
    rows = [state['by_path'][alias['context']['source']] for alias in job['aliases']]
    frame_bytes = sum(alias['context']['frameContext']['rowCount'] for alias in job['aliases']) * producer.FRAME_ROW_MAXIMUM_BYTES
    # File and directory-entry allocation are charged again by the original
    # resource upper_bound; no hardlink/compression saving is assumed.
    return {'logicalBytes': sum(row['bytes'] for row in copies.values())
            + sum(row['width'] * row['height'] + 148 for row in rows) + frame_bytes + 8 * 1024 ** 2,
            'fileSlots': len(copies) + len(rows) + 4,
            'directorySlots': len({parent.as_posix() for name in copies for parent in Path(name).parents}) + 5}


def recompute_page_gate(producer, state, job, proof, candidate, grid, tree, report):
    """No fitting: unchanged source69 alias/frame/raw-alpha gate on actual pixels."""
    row = state['by_path'][job['aliases'][0]['context']['source']]
    _, padded = producer.original_rgba(producer.inside(state['baseline'], row['source']), row, state)
    np = state['selector'].np
    selection = state['engine'].Selection(padded, job['role'], np, state['recipe']['maskSelectionPolicy'])
    selection.pixels = state['selector'].decode(candidate)
    raw = Path(grid).read_bytes()
    require(len(raw) == row['width'] * row['height'] // 4, 'native grid byte length')
    selection.choice = np.frombuffer(raw, dtype='<i4').reshape(row['height'] // 4, row['width'] // 4)[::-1]
    state['alphaIndexByColourSHA'] = {}
    if job['role'] == 'mask':
        for index, alias in enumerate(job['aliases']):
            state['alphaIndexByColourSHA'].setdefault(alias['context']['pairedOriginalColourSHA256'], index)
    result, _ = producer.validate_selection(selection, job['aliases'], row, state, tree, report)
    require(result['passed'] is True and result['frameCount'] == proof['gates']['frameCount'],
            'fresh actual native frame/raw-alpha gate failed')
    return result
