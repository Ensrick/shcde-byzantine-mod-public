"""Focused nondeployable candidate metadata regressions for test_transaction.

No real capture, compiler, CLR, official package, art corpus or process is run.
Tiny records explicitly model authority callees; these tests never issue it.
"""
import base64
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import types
from unittest.mock import patch


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run(t, output):
    out = Path(output).resolve()
    source = Path(__file__).resolve().parent
    if out.exists() or out == source or source in out.parents:
        raise RuntimeError('Fresh focused candidate output outside source required')
    out.mkdir(parents=True, exist_ok=False)
    tests = []
    def check(name, action, marker=None):
        try:
            action()
        except RuntimeError as error:
            if marker is None or marker not in str(error):
                raise
            tests.append({'name': name, 'passed': True, 'refusal': str(error)})
        else:
            if marker is not None:
                raise AssertionError('Expected refusal: ' + name)
            tests.append({'name': name, 'passed': True})
    def pin(path):
        return {'path': str(path), 'sha256': t.sha(path), 'bytes': path.stat().st_size}
    inputs = {str(path): t.sha(path) for path in (Path(__file__), Path(t.__file__), source / 'capture_stack.py',
                                               source / 'source-build-candidate-policy.json', source / 'test_transaction.py')}
    helper = load(source.parent / 'fixtures/owning_source_inputs.py', '_candidate_metadata_input_helper')
    capture = load(source / 'capture_stack.py', '_candidate_metadata_capture_helper')
    inputs[str(source.parent / 'fixtures/owning_source_inputs.py')] = t.sha(source.parent / 'fixtures/owning_source_inputs.py')
    with tempfile.TemporaryDirectory(prefix='tiny-', dir=out) as temporary:
        root = Path(temporary)
        original, game, build, package = [root / name for name in ('original', 'game', 'build', 'package')]
        rows, providers, records, physical, stack, paths = [], [], [], {}, {}, {}
        for name in sorted(t.SOURCE_BUILD_PROVIDERS):
            target = 'BepInEx/plugins/' + name + '/' + name + '.dll'
            locations = {'historicalPng': original / ('stack/' + target), 'currentDds': game / target,
                         'candidateDds': build / (name + '/candidate/' + name + '.dll')}
            for role, path in locations.items():
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes((name + ':' + role).encode())
            row = {'provider': name, **{role: pin(path) for role, path in locations.items()}}
            rows.append(row)
            records.append(dict(source=target, copy='stack/' + target,
                                **{key: row['historicalPng'][key] for key in ('sha256', 'bytes')}))
            providers.append({'provider': name, 'target': target, 'beforeSHA256': row['currentDds']['sha256'],
                              'afterSHA256': row['candidateDds']['sha256']})
            physical[target], stack[target] = str(locations['currentDds']), row['currentDds']['sha256']
            paths[name] = {role: str(path) for role, path in locations.items()}
        t.write(original / 'index.json', {'schema': 'troop_dds_baseline/1', 'complete': True, 'records': records})
        index_sha = t.sha(original / 'index.json')
        compiler = {'originalArtBaseline': {'path': str(original), 'indexSHA256': index_sha, 'schema': 'troop_dds_baseline/1'},
                    'baselineIndexSHA256': index_sha, 'providers': providers}
        selected = {'originalArtBaselineIndexSHA256': index_sha, 'candidateStackContext': {'sha256': 'c' * 64},
                    'selectedPaths': {'gamePath': str(game)}, 'physicalDependencies': physical}
        roles = t.source_candidate_module_roles(build, compiler, selected)
        assert all(len({identity['sha256'] for identity in row.values()}) == 3 for row in roles.values())
        tests.append({'name': 'three distinct actual byte/path module roles', 'passed': True})
        data = {'providers': rows, 'historicalBaselineIndex': pin(original / 'index.json'), '_candidateModulePaths': paths}
        built = {row['provider']: row for row in providers}
        with patch.object(helper, 'BORDER_BASELINE_SHA', roles['ByzantineBorderRiderActions']['historicalPng']['sha256']):
            check('actual fixture role join GREEN', lambda: helper.module_roles(data, built, compiler, {}))
            bad = copy.deepcopy(data)
            bad['providers'][0]['currentDds']['sha256'] = bad['providers'][0]['historicalPng']['sha256']
            check('swapped current DDS SHA refused', lambda: helper.module_roles(bad, built, compiler, {}), 'module role identity')
            bad = copy.deepcopy(data)
            bad['providers'][0].pop('currentDds')
            check('missing current DDS role refused', lambda: helper.module_roles(bad, built, compiler, {}), 'Explicit historical PNG/current DDS/candidate DDS roles')
        check('candidate context refused by default compiler entry', lambda: t.source_compiler_build_evidence(root,
              {'candidateStackContext': {}}, {}, 'a' * 64, {}), 'explicit offline admission')
        context = root / 'context.json'
        t.write(context, {'testOnly': 'not a real candidate selection or capture-state'})
        context_ref = {'source': 'context.json', 'sha256': t.sha(context), 'bytes': context.stat().st_size}
        roles_sources = {t.REL + '/release/' + name: t.sha(source / name) for name in
                         ('capture_stack.py', 'source-build-candidate-policy.json')}
        recipe = {'sourceFiles': roles_sources, 'candidateStackContextSHA256': context_ref['sha256'],
                  'candidateStackAuthorizationSHA256': '0' * 64}
        check('unknown candidate policy refused before real parent/package read', lambda: t.source_candidate_stack_context(root,
              context_ref, compiler['originalArtBaseline'], {'path': str(root / 'absent-parent'), 'indexSHA256': 'b' * 64,
              'schema': 'troop_dds_installation_stack_baseline/1'}, recipe,
              {role: {'exportSHA256': value} for role, value in roles_sources.items()}), 'not exact committed policy DATA')
        # Explicitly preserve the actual known readiness failure: the current
        # 2026-10-19 DDS Units preimage differs from legacy TARGET_HASHES (PNG).
        policy = t.read(source / 'source-build-candidate-policy.json')
        actual_current_units = 'ee793d47f01f9df9ae3bbc2a388e86181fb126e4d34f01aa01b0561697375bc7'
        units = 'BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll'
        assert capture.TARGET_HASHES[units] == '178aedb3bfcd4a1db5be05b9d41338410c76bcb199068be4a69d00c672efb3ec'
        assert len(actual_current_units) == 64
        assert capture.TARGET_HASHES[units] != actual_current_units
        current = dict(capture.TARGET_HASHES)
        current.update({units: actual_current_units, policy['seTarget']: policy['installedSE_SHA256'],
                        policy['nativeTarget']: policy['nativeSHA256']})
        for path in (original, game, package, root / 'parent'):
            path.mkdir(parents=True, exist_ok=True)
        parent_return = (original, root / 'parent', game, current, {}, {'game': str(game)})
        with patch.object(capture, '_candidate_parent', return_value=parent_return), \
                patch.object(capture, '_candidate_authority', return_value=(policy, {}, {}, {}, {})):
            check('real current DDS hash remains refused by historical-only candidate parent', lambda: capture._candidate_material(
                  original, root / 'parent', 'b' * 64, package, {}, capture.CANDIDATE_AUTHORIZATION_SHA, 'captured-parent-stack'),
                  'Installed SE/native/provider preimages differ')
        dependencies = {}
        for role in ('BepInEx/plugins/000shcdese/SHCDESE.dll', 'BepInEx/core/BepInEx.dll',
                     'Managed/mscorlib.dll', 'Managed/UnityEngine.CoreModule.dll'):
            path = package / role
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(('INERT metadata token:' + role).encode())
            dependencies[role], physical[role], stack[role] = pin(path), str(path), t.sha(path)
        dependency = {'dependencyRoot': str(game), 'dependencyContextSHA256': 'c' * 64,
                      'runtimeTimeCapabilityAccepted': False, 'dependencySelection': dependencies}
        check('selected physical dependency metadata GREEN', lambda: t.source_candidate_dependency_binding(dependency, selected, stack))
        path = Path(next(iter(dependencies.values()))['path'])
        raw = path.read_bytes()
        path.write_bytes(raw + b'drift')
        check('physical selected dependency drift refused', lambda: t.source_candidate_dependency_binding(dependency, selected, stack),
              'physical bytes/path differs')
        path.write_bytes(raw)
        entry = load(source.parent / 'fixtures/entry_checks.py', '_candidate_metadata_entry_runner')
        check('successor Preview contract must be explicit', lambda: entry.prepare_entry_environment(
              types.SimpleNamespace(preview_trusted_page_contract=None), source.parent / 'fixtures', helper,
              {'schema': 'current5_owning_source_qa_inputs/2'}), '--preview-trusted-page-contract')
        offline = root / 'offline'
        host = root / 'model-dotnet.exe'
        host.write_bytes(b'NEVER_EXECUTED')
        config = root / 'NuGet.Config'
        config.write_text('<configuration/>', encoding='utf-8')
        cache = root / 'cache'; cache.mkdir()
        args = types.SimpleNamespace(dotnet_host=host, offline_config=config, nuget_packages=cache,
                                     sdk_version='9.0.311', runtime_version='9.0.0')
        helper.validate_offline_arguments(args)
        helper.prepare_offline_output(args, offline)
        calls = []
        def invoke(command, log, **kwargs):
            calls.append((command, log, kwargs))
        for project in ('Fixtures.csproj', 'Corpus.csproj'):
            helper.build_offline_host(args, source.parent / 'fixtures', source.parent / 'fixtures',
                                      offline / project, offline, project, invoke)
        assert len(calls) == 4 and [row[0][1] for row in calls] == ['restore', 'build', 'restore', 'build']
        assert all(row[0][0] == str(host) and row[2]['cwd'] == offline for row in calls)
        assert all('-p:UseSharedCompilation=false' in row[0] for row in calls)
        tests.append({'name': 'actual four offline command preparations use explicit inert host and named invoke boundary', 'passed': True})
        _artifact_closure(t, root / 'tail', check)
        tests.extend(_compiler_flow(t, root / 'flow'))
        tests.extend(_post_dds_parent_checks(capture, t, root / 'post-dds'))
    if any(t.sha(Path(path)) != fingerprint for path, fingerprint in inputs.items()):
        raise RuntimeError('Focused source candidate test inputs changed')
    report = {'schema': 'troop_dds_source_candidate_metadata_regression/1', 'passed': True, 'count': len(tests),
              'tests': tests, 'inputs': inputs, 'runtimeTimeCapabilityAccepted': False,
              'actualCandidateConsumerReady': False,
              'boundaries': ['Tiny actual production-function byte/path/JSON/closure logic only.',
                  'Context/parent/proof/compiler/scope/ABI/deep-QA authority callees are explicit test doubles; no authority issued.',
                  'No-overlay current DDS Units.73 versus legacy PNG178 refusal is preserved; post-DDS chain tests model seven fixed-authority metadata roles without issuing real Root authority.',
                  'Offline calls are prepared and observed by invoke spy; inert model-dotnet is never executed.',
                  'No SDK/CLR, real capture/package/corpus, native/process/game/install or production time session.']}
    t.write(out / 'tests.json', report)
    return report


def _artifact_closure(t, root, check):
    root.mkdir(parents=True)
    def document(name, value):
        t.write(root / name, value)
        return {'source': name, 'sha256': t.sha(root / name), 'bytes': (root / name).stat().st_size}
    context = document('context.json', {'testOnly': True})
    compiler = {'candidateStackContext': context, 'artifacts': [context]}
    compiler_ref = document('compiler.json', compiler)
    entry = document('entry.json', {'schema': 'troop_dds_owning_source_entrypoint_checks/2'})
    corpus = document('corpus.json', {'schema': 'troop_dds_owning_source_metadata_corpus_checks/2'})
    release = dict(compiler, schema='troop_dds_source_build_candidate_release/2', loaderBuildKind='owning-source',
                   mode='source-build', deployable=False, contextKind='offline-source-build-candidate',
                   installed=False, gameWrites=False, liveAcceptance=False, compilerBuilds=compiler_ref,
                   artifacts=[context, compiler_ref, entry, corpus], qa={'entrypoints': entry, 'corpus': corpus})
    mutate = False
    def qa(*args):
        reader = args[-1]
        assert reader(entry)['schema'].endswith('/2') and reader(corpus)['schema'].endswith('/2')
        if mutate:
            raw = bytearray((root / 'entry.json').read_bytes()); raw[-1] ^= 1
            (root / 'entry.json').write_bytes(raw)
    with patch.object(t, 'source_compiler_build_evidence', return_value={'testOnly': 'compiler authority boundary'}), \
            patch.object(t, 'source_candidate_qa_evidence', qa):
        check('actual outer candidate tail GREEN under named authority callbacks', lambda: t.source_build_evidence(
              root, release, {}, 'a' * 64, {}, allow_candidate=True))
        mutate = True
        check('consumed QA JSON mutation refused by actual final full inventory rehash', lambda: t.source_build_evidence(
              root, release, {}, 'a' * 64, {}, allow_candidate=True), 'Source-build artifact bytes differ')


def _compiler_flow(t, root):
    """Full five-provider function flow; real compiler/scope/context/ABI are declared boundaries."""
    root.mkdir(parents=True)
    artifacts = []
    def blob(name, raw):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        ref = {'source': name, 'sha256': t.sha(path), 'bytes': path.stat().st_size}
        artifacts.append(ref)
        return ref
    def doc(name, value):
        return blob(name, (json.dumps(value, sort_keys=True) + '\n').encode())
    recipe = {'sourceFiles': {}, 'providers': [], 'protectedRoles': {
        'Hoplite': {'target': 'hoplite.dll', 'sha256': '1' * 64},
        'Roster': {'target': 'roster.dll', 'sha256': '2' * 64}}}
    stack = {'hoplite.dll': '1' * 64, 'roster.dll': '2' * 64}
    rows = []
    for name in sorted(t.SOURCE_BUILD_PROVIDERS):
        project = name + '.csproj'
        fingerprint = hashlib.sha256(name.encode()).hexdigest()
        target = 'BepInEx/plugins/' + name + '/' + name + '.dll'
        stack[target] = fingerprint
        wanted = {'provider': name, 'target': target, 'project': project, 'version': '1.0.0.0',
                  'informationalVersion': 'tiny', 'captureTargetSHA256': '3' * 64,
                  'sourceFiles': {project: fingerprint}}
        recipe['sourceFiles'][project] = fingerprint
        recipe['providers'].append(wanted)
        output = blob(name + '/candidate/' + name + '.dll', ('candidate:' + name).encode())
        provider_recipe = doc(name + '/recipe.json', wanted)
        arg = blob(name + '/args.b64', base64.b64encode((str(root / project)).encode()) + b'\n')
        files = blob(name + '/files.b64', base64.b64encode((str(root / project)).encode()) + b'\n')
        inputs = {str(root / project): {'sha256': fingerprint, 'bytes': 1}}
        capture = doc(name + '/capture.json', {'schema': 'troop_dds_compiler_capture_execution/1', 'tag': 'capture',
            'exitCode': 0, 'skipCompilerExecution': True, 'compilerInvoked': False,
            'project': project, 'arguments': arg, 'files': files})
        admission = doc(name + '/admission.json', {'schema': 'troop_dds_compiler_capture_admission/1', 'passed': True,
            'captureTargetSHA256': wanted['captureTargetSHA256'], 'argumentsSHA256': arg['sha256'],
            'filesSHA256': files['sha256'], 'inputsSHA256': t.digest(inputs), 'sourceFiles': wanted['sourceFiles']})
        closure = doc(name + '/closure.json', {'schema': 'troop_dds_evaluated_compiler_closure/1', 'project': project,
            'sourceFiles': wanted['sourceFiles'], 'inputsBefore': inputs, 'inputsAfter': inputs,
            'captureTargetSHA256': wanted['captureTargetSHA256'], 'argumentInputPaths': [], 'importPaths': [],
            'committedInputPaths': {project: str(root / project)}, 'capture': capture, 'admission': admission})
        builds = []
        for tag in ('build1', 'build2'):
            builds.append(doc(name + '/' + tag + '.json', {'schema': 'troop_dds_source_owner_build_execution/1',
                'tag': tag, 'exitCode': 0, 'stopCause': None, 'compilerInvoked': True, 'skipCompilerExecution': False,
                'project': project, 'recipeSHA256': provider_recipe['sha256'], 'compilerClosureSHA256': closure['sha256'],
                'outputDLLSHA256': output['sha256'], 'outputPDBSHA256': '4' * 64, 'arguments': arg, 'files': files}))
        scope = doc(name + '/scope.json', {'schema': 'troop_dds_owning_source_scope/2', 'provider': name,
            'beforeSHA256': fingerprint, 'afterSHA256': output['sha256'], 'recipeSHA256': provider_recipe['sha256'],
            'compilerClosureSHA256': closure['sha256']})
        scope_admission = doc(name + '/scope-admission.json', {'schema': 'troop_dds_owning_source_scope_admission/1',
            'provider': name, 'sourceScope': scope, 'validatorSource': t.SOURCE_BUILD_SCOPE_VALIDATOR,
            'validatorSourceSHA256': '5' * 64, 'facts': {'actualCompilerSourceCommit': '6' * 40}})
        rows.append(dict(wanted, beforeSHA256=fingerprint, afterSHA256=output['sha256'], recipe=provider_recipe,
            recipeSHA256=provider_recipe['sha256'], sourceScope=scope, sourceScopeSHA256=scope['sha256'],
            compilerClosure=closure, builds=builds, sourceScopeAdmission=scope_admission))
    recipe_ref = doc('recipe.json', recipe)
    static = doc('static.json', {'declared': 'terminal ABI boundary'})
    context = doc('context.json', {'declared': 'context authority boundary'})
    hashes = dict(recipe['sourceFiles'])
    bindings = {p: {'exportSHA256': h} for p, h in hashes.items()}
    bindings[t.SOURCE_BUILD_RECIPE] = {'exportSHA256': recipe_ref['sha256']}
    bindings[t.SOURCE_BUILD_SCOPE_VALIDATOR] = {'exportSHA256': '5' * 64}
    base = {'schema': 'troop_dds_source_compiler_builds/1', 'mode': 'source-build', 'loaderBuildKind': 'owning-source',
        'assetContractSHA256': '7' * 64, 'sourceRecipe': recipe_ref, 'sourceHashes': hashes,
        'providers': rows, 'artifacts': artifacts, 'staticABI': static,
        'originalArtBaseline': {}, 'installationStackBaseline': {'indexSHA256': '8' * 64}}
    selected = {'testOnly': 'distinct context authority callback'}
    calls = []
    results = []
    candidate_mode = False
    def abi(*args):
        expected = selected if candidate_mode else None
        assert args[-1] == expected, 'Selected context clobbered by per-provider candidate DLL Path'
        calls.append(expected)
    with patch.object(t, 'loader_source_paths', return_value=set(hashes)), \
            patch.object(t, 'source_scope_admitter', return_value=lambda *args: {'actualCompilerSourceCommit': '6' * 40}), \
            patch.object(t, 'source_compiler_commit_evidence'), \
            patch.object(t, 'source_candidate_stack_context', return_value=(stack, selected)), \
            patch.object(t, 'source_static_abi_control', abi):
        for candidate_mode in (False, True):
            value = copy.deepcopy(base)
            if candidate_mode:
                value['candidateStackContext'] = context
            assert t.source_compiler_build_evidence(root, value, stack, '7' * 64, bindings, allow_candidate=True) == recipe
            results.append({'name': 'whole compiler flow preserves ' + ('candidate selected binding' if candidate_mode else 'installed None binding'), 'passed': True})
        value = dict(base, candidateStackContext=context)
        try:
            t.source_compiler_build_evidence(root, value, stack, '7' * 64, bindings)
        except RuntimeError as error:
            assert 'explicit offline admission' in str(error)
        else:
            raise AssertionError('Default compiler path accepted candidate context')
        results.append({'name': 'whole compiler flow candidate default refusal', 'passed': True})
    assert calls == [None, selected]
    return results


def _post_dds_parent_checks(capture, t, root):
    """Actual shared selector/closure on tiny metadata; legacy/policy authority is explicitly modeled."""
    root.mkdir(parents=True)
    game, original, parent = [root / name for name in ('game', 'original', 'parent')]
    for path in (game, original, parent): path.mkdir()
    policy = copy.deepcopy(t.read(Path(capture.__file__).with_name('source-build-candidate-policy.json')))
    spec = policy['postDdsParent']
    providers, legacy, current, transitions = sorted(capture.TARGET_HASHES), dict(capture.TARGET_HASHES), {}, []
    for target in providers:
        path = game / target; path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(('INERT current DDS token ' + target).encode())
        digest = t.sha(path)
        transitions.append({'target': target, 'legacySHA256': legacy[target],
            'sourceO_SHA256': hashlib.sha256(('SourceO:' + target).encode()).hexdigest(),
            'currentSHA256': digest, 'bytes': path.stat().st_size})
        current[target] = digest
    spec['transitions'] = transitions
    protected = {}
    for target in list(spec['protectedRoles']) + [policy['seTarget'], policy['nativeTarget'], 'Managed/retained.dll']:
        path = game / target; path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(('INERT retained token ' + target).encode())
        legacy[target] = current[target] = t.sha(path)
        protected[target] = path
    spec['protectedRoles'] = {target: legacy[target] for target in spec['protectedRoles']}
    policy['installedSE_SHA256'], policy['nativeSHA256'] = legacy[policy['seTarget']], legacy[policy['nativeTarget']]
    policy['installedSEBytes'], policy['nativeBytes'] = protected[policy['seTarget']].stat().st_size, protected[policy['nativeTarget']].stat().st_size
    spec['legacyExecutableCount'], spec['sourceOOperationCount'] = len(legacy), 6
    documents = {}
    paths = {role: (parent / ('index.json' if role == 'legacyIndex' else 'executable-stack.json')
                   if role in ('legacyIndex', 'legacyExecutables') else root / (role + '.json'))
             for role in spec['authorities']}
    def store(role, value):
        documents[role] = value; t.write(paths[role], value)
        spec['authorities'][role] = {'sha256': t.sha(paths[role]), 'bytes': paths[role].stat().st_size}
    store('legacyExecutables', legacy)
    index = {'schema': capture.SCHEMA, 'complete': True, 'game': str(game),
        'originalArtBaselineIndexSHA256': capture.ORIGINAL_SHA,
        'executableStackSHA256': spec['authorities']['legacyExecutables']['sha256'],
        'reviewedAuthorizationSHA256': 'a' * 64}
    store('legacyIndex', index)
    context = {'installationStackBaselineSchema': capture.SCHEMA,
               'installationStackBaselineIndexSHA256': spec['authorities']['legacyIndex']['sha256']}
    context_binding = {'indexSHA256': context['installationStackBaselineIndexSHA256'], 'schema': capture.SCHEMA,
        'originalArtBaselineIndexSHA256': capture.ORIGINAL_SHA, 'reviewedAuthorizationSHA256': 'a' * 64}
    ops = [{'kind': 'replace', 'source': row['target'], 'target': row['target'],
            'before': row['legacySHA256'], 'after': row['sourceO_SHA256'], 'version': 'old'} for row in transitions]
    ops.append({'target': 'art/table.tsv', 'kind': 'replace', 'source': 'art/table.tsv', 'before': 'b' * 64, 'after': 'c' * 64})
    source_plan = {'schema': 'troop_dds_install_plan/1', 'promotable': True, 'sourceCommit': spec['sourceOCommit'],
        'baselineIndexSHA256': capture.ORIGINAL_SHA, 'installationStackBaseline': context_binding,
        'operations': ops, 'operationsSHA256': capture._candidate_digest(ops)}
    store('sourceOPlan', source_plan)
    source_receipt = {'schema': 'troop_dds_install_receipt/1', 'state': 'INSTALLED', 'sourceCommit': spec['sourceOCommit'],
        'baselineIndexSHA256': capture.ORIGINAL_SHA, 'installationStackBaseline': context_binding,
        'planSHA256': spec['authorities']['sourceOPlan']['sha256'], 'game': str(game), 'gameStartedOrControlled': False,
        'coverageReadHandlesClosed': True, 'executableFiles': len(legacy), 'operations': ops}
    store('sourceOReceipt', source_receipt)
    after_source = dict(legacy, **{row['target']: row['sourceO_SHA256'] for row in transitions})
    repair_rows = [{'target': row['target'], 'sourceCommit': spec['repairCommit'],
                   'replaces': row['sourceO_SHA256'], 'sha256': row['currentSHA256'], 'version': 'new'} for row in transitions]
    store('repairPlan', {'schema': 'troop_dds_dll_repair_plan/1', 'promotable': True, 'sourceCommit': spec['repairCommit'],
        'gameWrites': False, 'buildStack': after_source, 'stackSourceOverrides': {p: 'declared-old-source' for p in providers},
        'files': repair_rows})
    store('repairReceipt', {'schema': 'byzantine_abi_migration_install/1', 'items': [], 'gameStarted': False,
        'abicheckAfterExit': 0, 'seSha256': policy['installedSE_SHA256'].upper(), 'game': str(game), 'otherFilesPreserved': 12,
        'newFiles': [{'target': row['target'], 'sourceCommit': spec['repairCommit'], 'inputSha256': row['sourceO_SHA256'],
                      'sha256': row['currentSHA256'].upper(), 'version': 'new'} for row in transitions]})
    def authority_ref(role):
        return dict(path=str(paths[role]), **spec['authorities'][role])
    store('rootAcceptance', {'schema': 'root_dds_followup_actual_install_closure/1', 'passed': True,
        'originalSessionExitCode': 0, 'sourceCommit': spec['repairCommit'], 'plan': authority_ref('repairPlan'),
        'actualInstallerReceipt': authority_ref('repairReceipt'), 'gameLaunchedByInstaller': False,
        'sharedLockObservedFree': True, 'rollbackDryRun': 'PASS', 'protectedFileCount': 12,
        'actualOwnedDLLsAndSE': dict({row['target']: row['currentSHA256'] for row in transitions},
                                    **{policy['seTarget']: policy['installedSE_SHA256']})})
    authority = {role: str(path) for role, path in paths.items()}
    legacy_tuple = (original, parent, game, legacy, context, index)
    baseline_policy = copy.deepcopy(policy)
    baseline_documents = copy.deepcopy(documents)
    tests = []
    def restore():
        spec.clear(); spec.update(copy.deepcopy(baseline_policy['postDdsParent']))
        policy.clear(); policy.update(copy.deepcopy(baseline_policy)); policy['postDdsParent'] = spec
        for role, value in baseline_documents.items(): t.write(paths[role], value)
    def call(authorities=None, game_role='installed-game'):
        return capture._candidate_parent_selection(legacy_tuple, policy, authority if authorities is None else authorities, game_role)
    def refusal(name, action, marker):
        try: action()
        except RuntimeError as error:
            assert marker in str(error), (name, str(error))
        else: raise AssertionError('Expected post-DDS refusal: ' + name)
        tests.append({'name': name, 'passed': True})
    selected, post = call()
    assert selected[3] == current and len(post['transitions']) == 5
    capture._candidate_post_dds_closure(post, policy)
    tests.append({'name': 'actual shared post-DDS five-overlay selector and terminal closure GREEN under modeled exact authority', 'passed': True})
    policy['seBytes'] = policy['installedSEBytes'] + 7
    call()  # Candidate size must not constrain the installed preimage.
    policy['installedSEBytes'] = policy['seBytes']
    refusal('distinct installed/candidate SE sizes stay independent; wrong installed size refuses', call, 'physical executable differs')
    restore()
    assert capture._candidate_parent_selection(legacy_tuple, policy, None, 'captured-parent-stack') == (legacy_tuple, None)
    tests.append({'name': 'no-overlay selector returns strict legacy parent unchanged', 'passed': True})
    refusal('post-DDS captured-parent path refused', lambda: call(game_role='captured-parent-stack'), 'only explicit installed-game')
    missing = dict(authority); missing.pop('rootAcceptance')
    refusal('missing exact authority refused', lambda: call(missing), 'Exact seven')
    raw = paths['repairReceipt'].read_bytes(); paths['repairReceipt'].write_bytes(raw + b' ')
    refusal('wrong fixed authority bytes refused', call, 'authority bytes differ'); restore()
    # Semantic controls repin only their declared model authority boundary; real
    # source policy pins never change and no authority is issued by this test.
    for name, role, change, marker in [
        ('SourceO must be INSTALLED', 'sourceOReceipt', lambda v: v.update(state='FAILED'), 'SourceO installed'),
        ('repair commit cannot differ', 'repairPlan', lambda v: v.update(sourceCommit='0' * 40), 'repair plan/actual'),
        ('repair before chain cannot differ', 'repairPlan', lambda v: v['files'][0].update(replaces='0' * 64), 'repair input/output'),
        ('repair after chain cannot differ', 'repairPlan', lambda v: v['files'][0].update(sha256='0' * 64), 'repair input/output'),
        ('missing replacement refused', 'repairPlan', lambda v: v['files'].pop(), 'exactly five'),
        ('sixth replacement refused', 'repairReceipt', lambda v: v['newFiles'].append(dict(v['newFiles'][0], target='extra.dll')), 'exactly five'),
        ('Root closed acceptance must pass', 'rootAcceptance', lambda v: v.update(passed=False), 'Root acceptance'),
        ('inherited buildStack drift refused', 'repairPlan', lambda v: v['buildStack'].update({'Managed/retained.dll': '0' * 64}), 'repair plan/actual'),
    ]:
        value = copy.deepcopy(baseline_documents[role]); change(value); store(role, value)
        refusal(name, call, marker); restore()
    extra_plan = copy.deepcopy(baseline_documents['sourceOPlan'])
    extra_plan['operations'][-1] = {'kind': 'replace', 'target': 'extra.dll', 'source': 'extra.dll',
                                  'before': 'b' * 64, 'after': 'c' * 64, 'version': 'unknown'}
    extra_plan['operationsSHA256'] = capture._candidate_digest(extra_plan['operations'])
    store('sourceOPlan', extra_plan)
    extra_receipt = copy.deepcopy(baseline_documents['sourceOReceipt'])
    extra_receipt.update(operations=extra_plan['operations'], planSHA256=spec['authorities']['sourceOPlan']['sha256'])
    store('sourceOReceipt', extra_receipt)
    refusal('sixth SourceO executable refused despite joined model receipt', call, 'extra/missing executable')
    restore()
    for target in [providers[0], *baseline_policy['postDdsParent']['protectedRoles'], policy['seTarget'], policy['nativeTarget'], 'Managed/retained.dll']:
        path = game / target; raw = path.read_bytes(); path.write_bytes(raw + b'drift')
        refusal('physical current/protected/inherited drift: ' + target, call, 'physical executable differs')
        path.write_bytes(raw)
    _, post = call()
    raw = paths['rootAcceptance'].read_bytes(); paths['rootAcceptance'].write_bytes(raw + b' ')
    refusal('terminal consumed authority churn refused', lambda: capture._candidate_post_dds_closure(post, policy), 'authority bytes differ')
    paths['rootAcceptance'].write_bytes(raw)
    _, post = call(); path = game / providers[0]; raw = path.read_bytes(); path.write_bytes(raw + b'X')
    refusal('terminal physical executable churn refused', lambda: capture._candidate_post_dds_closure(post, policy), 'terminal churn')
    path.write_bytes(raw)
    return tests
