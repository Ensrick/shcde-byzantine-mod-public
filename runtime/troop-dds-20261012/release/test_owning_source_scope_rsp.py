"""Pure metadata regressions for fixed PG globals and owning source binders.

Run this file with Python, or use unittest discovery. The production module is
loaded from this file's directory; no copied helper or private capture fixture is
used. Windows paths below are synthetic strings interpreted by ntpath, so these
cases also run on other hosts. The document callback is an in-memory spy: actual
bounded document transport, full build/source admission, compilers and binaries
are separate integration boundaries.
"""
import base64
import copy
import hashlib
import importlib.util
import ntpath
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

TX_SPEC = importlib.util.spec_from_file_location("dds_portable_recipe_test_subject", Path(__file__).with_name("transaction.py"))
TX = importlib.util.module_from_spec(TX_SPEC)
TX_SPEC.loader.exec_module(TX)


SOURCE = Path(__file__).with_name("validate_owning_source_scope.py")
MODULE_SPEC = importlib.util.spec_from_file_location("dds_scope_rsp_test_subject", SOURCE)
SCOPE = importlib.util.module_from_spec(MODULE_SPEC)
MODULE_SPEC.loader.exec_module(SCOPE)


class FixedPgGlobalsTests(unittest.TestCase):
    def fixture(self):
        root = r"X:\pg-scope-fixture\capture"
        obj = r"X:\pg-scope-fixture\build\obj"
        output = r"X:\pg-scope-fixture\build\bin"
        project = "tools/abi/ParityGate/ParityGate.csproj"
        properties = [
            "-p:Configuration=Release",
            "-p:BaseIntermediateOutputPath=" + obj + "/",
            "-p:MSBuildProjectExtensionsPath=" + obj + "/",
            "-p:IntermediateOutputPath=" + ntpath.join(obj, "Release", "net9.0") + "/",
            "-p:BaseOutputPath=" + output + "/",
            "-p:OutputPath=" + ntpath.join(output, "Release", "net9.0") + "/",
            "-p:Deterministic=true",
            "-p:ContinuousIntegrationBuild=true",
            "-p:DebugType=portable",
            "-p:DebugSymbols=true",
            "-p:UseSharedCompilation=false",
            "-p:EnableNETAnalyzers=false",
            "-p:DdsParityGateCaptureNoAnalyzers=true",
            "-p:SourceRevisionId=" + "a" * 40,
        ]
        spec = {
            "ownedIntermediateRoot": obj,
            "ownedOutputRoot": output,
            "project": project,
            "sourcePaths": {project: r"X:\pg-scope-fixture\export\ParityGate.csproj"},
            "host": {"path": r"X:\pg-scope-fixture\tools\dotnet.exe"},
            "msbuild": {"path": r"X:\pg-scope-fixture\tools\MSBuild.dll"},
            "globalProperties": properties[:],
            "msbuildGlobalsResponse": {
                "source": "proof/globals.json", "sha256": "f" * 64, "bytes": 1
            },
            "argv": {},
        }
        path = ntpath.join(root, "globals.rsp")
        for tag in ("capture", "build1", "build2"):
            spec["argv"][tag] = [
                spec["host"]["path"], spec["msbuild"]["path"], spec["sourcePaths"][project],
                "-nologo", "-m:1", "-nr:false", "-v:quiet", "@" + path,
                "-p:CustomAfterMicrosoftCSharpTargets=" + ntpath.join(root, "OwnedCapture.targets"),
                "-p:ProvideCommandLineArgs=true", "-p:UseSharedCompilation=false",
                "-p:DdsCaptureRoot=" + root, "-t:PrepareResources,Compile",
                "-p:SkipCompilerExecution=" + ("true" if tag == "capture" else "false"),
                "-p:DdsCaptureTag=" + tag, "-getItem:Analyzer,EmbeddedResource",
            ]
        state = {
            "spec": spec,
            "policy": {"producerSourceCommit": "a" * 40},
            "mechanism": {"namespace": {"innerRoot": root}},
            "response": {
                "schema": "pg2_fixed_msbuild_globals_response/1",
                "path": path, "sha256": "", "bytes": 0, "base64": "",
                "properties": properties[:],
            },
            "before": {},
        }
        self.set_raw(state, ("\n".join(properties) + "\n").encode("utf-8"))
        return state

    def set_raw(self, state, raw):
        response = state["response"]
        response.update(
            sha256=hashlib.sha256(raw).hexdigest(),
            bytes=len(raw), base64=base64.b64encode(raw).decode("ascii"),
        )
        state["before"][response["path"]] = {
            "sha256": response["sha256"], "bytes": response["bytes"]
        }

    def append_raw(self, state, suffix):
        self.set_raw(state, base64.b64decode(state["response"]["base64"]) + suffix)

    def invoke(self, state):
        calls = []

        def document(declaration):
            self.assertEqual(declaration, state["spec"]["msbuildGlobalsResponse"])
            calls.append(declaration)
            return state["response"]

        SCOPE.verify_pg_msbuild_opt_ins(
            state["spec"], state["policy"], state["mechanism"], state["before"], document
        )
        return calls

    def test_exact_held_fourteen_properties_and_three_phase_argv(self):
        state = self.fixture()
        original = copy.deepcopy(state)
        self.assertEqual(len(self.invoke(state)), 1)
        self.assertEqual(state, original)

    def test_utf8_bom_is_hashed_as_held_raw_evidence(self):
        state = self.fixture()
        self.set_raw(state, b"\xef\xbb\xbf" + base64.b64decode(state["response"]["base64"]))
        self.assertEqual(len(self.invoke(state)), 1)

    def test_existing_inline_route_does_not_read_a_response(self):
        spec = {"argv": {tag: [
            "-p:DdsParityGateCaptureNoAnalyzers=true", "-p:EnableNETAnalyzers=false"
        ] for tag in ("capture", "build1", "build2")}}

        def forbidden_document(_):
            self.fail("The preserved literal-inline route must not read response evidence")

        SCOPE.verify_pg_msbuild_opt_ins(spec, {}, {}, {}, forbidden_document)

    def test_tampering_is_refused(self):
        cases = [
            ("unheld_response", lambda s: s["before"].clear()),
            ("wrong_response_path", lambda s: s["response"].__setitem__(
                "path", s["response"]["path"] + "-other")),
            ("stale_response_sha", lambda s: s["response"].__setitem__("sha256", "0" * 64)),
            ("wrong_response_length", lambda s: s["response"].__setitem__(
                "bytes", s["response"]["bytes"] + 1)),
            ("boolean_response_length", lambda s: s["response"].__setitem__("bytes", True)),
            ("oversize_response_length", lambda s: s["response"].__setitem__(
                "bytes", 2 * 1024 * 1024 + 1)),
            ("extra_response_field", lambda s: s["response"].__setitem__("extra", False)),
            ("noncanonical_base64", lambda s: s["response"].__setitem__(
                "base64", s["response"]["base64"] + "\n")),
            ("false_projection", lambda s: s["response"]["properties"].__setitem__(
                0, "-p:Configuration=Debug")),
            ("false_recipe_properties", lambda s: s["spec"]["globalProperties"].__setitem__(
                0, "-p:Configuration=Debug")),
            ("duplicate_property", lambda s: self.append_raw(s, b"-p:EnableNETAnalyzers=false\n")),
            ("override_property", lambda s: self.append_raw(s, b"-p:EnableNETAnalyzers=true\n")),
            ("extra_raw_response", lambda s: self.append_raw(s, b"@other.rsp\n")),
            ("duplicate_argv_response", lambda s: s["spec"]["argv"]["build1"].append(
                "@" + s["response"]["path"])),
            ("extra_argv_response", lambda s: s["spec"]["argv"]["build1"].append("@other.rsp")),
            ("inline_override", lambda s: s["spec"]["argv"]["build1"].append(
                "-p:EnableNETAnalyzers=true")),
            ("partial_inline", lambda s: s["spec"]["argv"]["capture"].append(
                "-p:EnableNETAnalyzers=false")),
            ("changed_response_operand", lambda s: s["spec"]["argv"]["build2"].__setitem__(
                7, "@other.rsp")),
            ("missing_phase", lambda s: s["spec"]["argv"].pop("build2")),
            ("wrong_output_root", lambda s: s["spec"].__setitem__(
                "ownedOutputRoot", r"X:\pg-scope-fixture\elsewhere\bin")),
            ("different_revision", lambda s: s["policy"].__setitem__(
                "producerSourceCommit", "b" * 40)),
        ]
        for name, mutate in cases:
            with self.subTest(name=name):
                state = self.fixture()
                mutate(state)
                with self.assertRaises(ValueError):
                    self.invoke(state)

    def test_same_count_property_reordering_is_refused(self):
        state = self.fixture()
        lines = base64.b64decode(state["response"]["base64"]).splitlines()
        lines[0], lines[1] = lines[1], lines[0]
        self.set_raw(state, b"\n".join(lines) + b"\n")
        with self.assertRaises(ValueError):
            self.invoke(state)


class SourceReviewOriginTests(unittest.TestCase):
    def policy(self):
        return {'sourceAuthorityProfile': 'candidate-6d/1',
                'sourceCommit': '6d5a8112d3073f52403c314c9606891836e7ff8c',
                'sourceEvidence': [
                    {'source': 'evidence/semantic-join.json', 'sha256': '33e1e070e4548ee44b6d7818e68c3b3e28240d7d72150fb4ee3dae6d4e742dbc', 'bytes': 3924},
                    {'source': 'evidence/semantic-readback.json', 'sha256': 'bb47bf50181961564231d269273c9a7d7b09eb4d5ef03ead2b8c3407bb19fdae', 'bytes': 51206},
                    {'source': 'evidence/body-review.json', 'sha256': '28ab48b6aa43d75b21b6bea72ffb385ce4d36474e15c72b1c9f400f94f615d94', 'bytes': 220410}]}

    def test_explicit_six_d_and_legacy_origin_are_distinct(self):
        policy = self.policy()
        self.assertEqual(SCOPE.source_review_authority(policy), 'candidate-6d')
        legacy = {'sourceCommit': 'f9a0bdc771322e0becaef72d96f11781757ece08'}
        self.assertEqual(SCOPE.source_review_authority(legacy), 'legacy-f9')
        self.assertEqual(SCOPE.compiler_source_origin(policy['sourceCommit'], policy, 'candidate-6d'), policy['sourceCommit'])
        self.assertEqual(SCOPE.compiler_source_origin(policy['sourceCommit'], legacy, 'legacy-f9'), policy['sourceCommit'])
        with self.assertRaises(ValueError):
            SCOPE.compiler_source_origin(legacy['sourceCommit'], legacy, 'legacy-f9')
        with self.assertRaises(ValueError):
            SCOPE.compiler_source_origin('22b313120208fd1d95d0963f236ce69b04c1c353', policy, 'candidate-6d')

    def test_explicit_profile_cannot_omit_current_capture(self):
        legacy = {'sourceCommit': 'f9a0bdc771322e0becaef72d96f11781757ece08'}
        self.assertIsNone(SCOPE.current_compiler_input_closure({}, {}, legacy, {}, lambda ref: None))
        with self.assertRaises(ValueError):
            SCOPE.current_compiler_input_closure({}, {}, self.policy(), {}, lambda ref: None)

    def test_authority_mixtures_and_incomplete_evidence_are_refused(self):
        mutations = [
            ('missing_profile', lambda p: p.pop('sourceAuthorityProfile')),
            ('unknown_profile', lambda p: p.__setitem__('sourceAuthorityProfile', 'any-reviewed-commit')),
            ('wrong_origin', lambda p: p.__setitem__('sourceCommit', '22b313120208fd1d95d0963f236ce69b04c1c353')),
            ('missing_evidence', lambda p: p['sourceEvidence'].pop()),
            ('duplicate_evidence', lambda p: p['sourceEvidence'].__setitem__(1, copy.deepcopy(p['sourceEvidence'][0]))),
            ('changed_hash', lambda p: p['sourceEvidence'][0].__setitem__('sha256', 'c' * 64)),
            ('changed_length', lambda p: p['sourceEvidence'][0].__setitem__('bytes', 3925)),
            ('source_collision', lambda p: p['sourceEvidence'][1].__setitem__('source', p['sourceEvidence'][0]['source'].upper())),
            ('absolute_artifact', lambda p: p['sourceEvidence'][0].__setitem__('source', 'C:/evidence.json')),
            ('legacy_evidence', lambda p: p['sourceEvidence'][0].__setitem__('sha256', 'ce3d227ea43403a8ce33bc7c2125e32cfaed30551d849b96425616acf6802172')),
        ]
        for name, mutate in mutations:
            with self.subTest(name=name):
                policy = self.policy(); mutate(policy)
                with self.assertRaises(ValueError):
                    SCOPE.source_review_authority(policy)


class HistoricalQualificationRoleTests(unittest.TestCase):
    # Real original indexed PNG and installed current DDS roles. The raw fresh
    # comparison baseline equals current DDS for all five; it is never rewritten.
    CASES = [
        ('ByzantineTeamHeraldry', 'cbf9e74f547e1213d0f1b79ad2d4af88364ea7c5aae867fc4c974597dd857b2f', 'd33c2e0d5fd26e11bb4d20be758aa6f4824b342fef714fd212a6180eba2d11aa'),
        ('ByzantinePreview', '4f4908f844a624e2e6ded617fe1f21232029faf11f0d0008c5ef25f293f5af73', '390233616e91c6125531ee60fbb16667805875e5e0790624b2665a52bf8c3928'),
        ('ByzantineUnits', '178aedb3bfcd4a1db5be05b9d41338410c76bcb199068be4a69d00c672efb3ec', 'ee793d47f01f9df9ae3bbc2a388e86181fb126e4d34f01aa01b0561697375bc7'),
        ('ByzantineIconBearerController', 'e3b90f33a454da2423bc1ad935c8319efdf3889c7ef6bfcd7ae684556b71a0c2', '070219208beac577e934f2a715a609f135b5130a6482553f660bc0823d854d05'),
        ('ByzantineBorderRiderActions', 'ccc69aa48d0866cce8f118533930a637fed0c35ce2a86ebb8e6bd3bab3a85559', '93b6dee9407cc620455a356cdd63db87b013f71722a46ac10046fbcb8ef88669')]

    def fixture(self, name, old, current):
        facts = SCOPE.SIX_D_BASELINE_ROLES[name]
        ref = {'source': 'qualifications/' + name + '.json',
               'sha256': facts['qualificationSHA256'], 'bytes': facts['qualificationBytes']}
        scope = {'beforeSHA256': current, 'historicalQualification': {'role': 'historical-png', 'baselineSHA256': old, 'evidence': copy.deepcopy(ref)}}
        row = {'provider': name, 'beforeSHA256': current}
        wanted = {'scopeAdmission': {'baselineSHA256': old, 'baselineQualification': copy.deepcopy(ref)}}
        recipe = {'candidateStackContextSHA256': 'a' * 64}
        return scope, row, wanted, recipe

    def test_five_current_comparisons_keep_separate_historical_qualification(self):
        for name, old, current in self.CASES:
            with self.subTest(provider=name):
                scope, row, wanted, recipe = self.fixture(name, old, current)
                before = copy.deepcopy((scope, row))
                self.assertEqual(SCOPE.historical_qualification(scope, row, wanted, recipe, 'candidate-6d'),
                                 wanted['scopeAdmission']['baselineQualification'])
                self.assertEqual((scope, row), before)
                self.assertEqual(scope['beforeSHA256'], current)

    def test_role_hash_and_evidence_swaps_are_refused(self):
        for name, old, current in self.CASES:
            mutations = [
                ('comparison_relabel', lambda s, r, w, p: s.__setitem__('beforeSHA256', old)),
                ('transaction_relabel', lambda s, r, w, p: r.__setitem__('beforeSHA256', old)),
                ('qualification_relabel', lambda s, r, w, p: s['historicalQualification'].__setitem__('baselineSHA256', current)),
                ('wrong_role', lambda s, r, w, p: s['historicalQualification'].__setitem__('role', 'current-dds')),
                ('provider_qualification_relabel', lambda s, r, w, p: w['scopeAdmission'].__setitem__('baselineSHA256', current)),
                ('evidence_hash', lambda s, r, w, p: s['historicalQualification']['evidence'].__setitem__('sha256', 'e' * 64)),
                ('evidence_length', lambda s, r, w, p: s['historicalQualification']['evidence'].__setitem__('bytes', 1)),
                ('qualification_shape', lambda s, r, w, p: s['historicalQualification'].__setitem__('passed', True)),
                ('missing_context', lambda s, r, w, p: p.pop('candidateStackContextSHA256')),
            ]
            for reason, mutate in mutations:
                with self.subTest(provider=name, reason=reason):
                    state = self.fixture(name, old, current); mutate(*state)
                    with self.assertRaises(ValueError):
                        SCOPE.historical_qualification(*state, 'candidate-6d')

    def test_legacy_coupling_is_preserved(self):
        name, old, current = self.CASES[0]
        scope, row, wanted, recipe = self.fixture(name, old, current)
        scope = {'beforeSHA256': old, 'baselineQualification': wanted['scopeAdmission']['baselineQualification']}
        row['beforeSHA256'] = old
        self.assertEqual(SCOPE.historical_qualification(scope, row, wanted, recipe, 'legacy-f9'), scope['baselineQualification'])
        row['beforeSHA256'] = current
        with self.assertRaises(ValueError):
            SCOPE.historical_qualification(scope, row, wanted, recipe, 'legacy-f9')




class CurrentInformationalVersionTests(unittest.TestCase):
    def fixture(self):
        root = r'X:\owning-info\source'
        obj = r'X:\owning-info\outputs\preview\obj'
        project = 'runtime/preview/ByzantinePreview.csproj'
        project_path = ntpath.join(root, project.replace('/', '\\'))
        generated_path = ntpath.join(obj, 'Release', 'ByzantinePreview.AssemblyInfo.cs')
        version = '0.1.15'
        dll_sha, project_sha = 'd' * 64, 'c' * 64
        documents = {}
        def put(name, value):
            raw = json.dumps(value, sort_keys=True).encode()
            ref = {'source': 'proof/' + name + '.json', 'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)}
            documents[ref['source']] = (copy.deepcopy(ref), value)
            return ref
        def pinrow(raw):
            return {'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)}
        source = ('// <auto-generated>\nusing System.Reflection;\n'
                  '[assembly: System.Reflection.AssemblyInformationalVersionAttribute("' + version + '")]\n').encode()
        generated = {'path': generated_path, **pinrow(source), 'base64': base64.b64encode(source).decode()}
        source_pin = pinrow(source)
        argv = ['-p:SourceRevisionId=' + '6d5a8112d3073f52403c314c9606891836e7ff8c',
                '-p:IncludeSourceRevisionInInformationalVersion=false', '-p:BaseIntermediateOutputPath=' + obj + '\\']
        canonical = {'argv': argv, 'sourceRoot': root, 'project': {'path': project_path, 'sha256': project_sha}}
        canonical_ref = put('canonical', canonical)
        bundle = {'schema': 'troop_dds_compiler_sidecar_bytes/1', 'artifacts': []}
        phases = []
        for tag in ('capture', 'build1', 'build2'):
            phase = {'tag': tag}
            for role, lines in (('arguments', ['/noconfig', generated_path]),
                                ('files', [generated_path, generated_path, project_path])):
                raw = ''.join(base64.b64encode(line.encode()).decode() + '\n' for line in lines).encode()
                ref = {'source': 'proof/' + tag + '.' + role + '.b64', **pinrow(raw)}
                bundle['artifacts'].append({'binding': ref, 'base64': base64.b64encode(raw).decode()})
                phase[role] = ref
            if tag == 'capture': phase['rawClosedEvidence'] = {'canonicalInputs': canonical_ref}
            else: phase['outputDLLSHA256'] = dll_sha
            phases.append(phase)
        capture_ref = put('capture', phases[0])
        builds = [put(tag, phase) for tag, phase in zip(('build1', 'build2'), phases[1:])]
        attrs = ['[instance [mscorlib]System.Void [mscorlib]System.Reflection.AssemblyInformationalVersionAttribute'
                 '::.ctor([mscorlib]System.String)([mscorlib]System.String "' + version + '")]']
        full = {'schema': 'paritygate-full-inventory/1', 'tool': 'ParityGate/2',
                'candidate': {'sha256': dll_sha}, 'candidateInventory': {'assemblyAttrs': attrs}}
        full_ref = put('full-inventory', full)
        scope = {'provider': 'ByzantinePreview', 'afterSHA256': dll_sha, 'fullInventory': full_ref}
        scope_ref = put('scope', scope)
        proof = {'schema': 'troop_dds_current_generated_informational_version/1', 'provider': 'ByzantinePreview',
                 'project': project, 'candidateDLLSHA256': dll_sha, 'generatedSource': generated,
                 'sidecars': put('six-sidecars', bundle)}
        proof_ref = put('generated-info', proof)
        held = {generated_path: source_pin, project_path: {'sha256': project_sha, 'bytes': 100}}
        row = {'provider': 'ByzantinePreview', 'project': project, 'afterSHA256': dll_sha,
               'sourceScope': scope_ref, 'builds': builds}
        wanted = {'provider': row['provider'], 'project': project, 'informationalVersion': version,
                  'sourceFiles': {project: project_sha}}
        closure = {'project': project, 'capture': capture_ref, 'informationalVersionEvidence': proof_ref,
                   'committedInputPaths': {project: project_path},
                   'inputsBefore': copy.deepcopy(held), 'inputsAfter': copy.deepcopy(held)}
        actual = {'inputsBefore': copy.deepcopy(held), 'closure': {'finalInputs': copy.deepcopy(held)},
                  'fileUnion': [generated_path],
                  'builds': [{'tag': tag, 'dll': {'sha256': dll_sha}} for tag in ('build1', 'build2')]}
        return dict(row=row, wanted=wanted, closure=closure, actual=actual, canonical=canonical,
                    proof=proof, generated=generated, bundle=bundle, phases=phases, full=full,
                    scope=scope, documents=documents, generated_path=generated_path)

    def invoke(self, state):
        calls = []
        def document(ref):
            saved, value = state['documents'][ref['source']]
            self.assertEqual(ref, saved)
            calls.append(ref['source'])
            return value
        result = SCOPE.current_compiler_informational_version(state['row'], state['wanted'],
            state['closure'], state['actual'], document)
        self.assertIsNone(result)
        return calls

    def refuses(self, change):
        state = self.fixture()
        change(state)
        with self.assertRaises((ValueError, KeyError, TypeError, UnicodeError)):
            self.invoke(state)

    def test_actual_shaped_absent_property_joins_generated_and_emitted(self):
        self.assertEqual(len(self.invoke(self.fixture())), 8)

    def test_explicit_exact_override_retains_light_route(self):
        state = self.fixture()
        state['canonical']['argv'].append('-p:InformationalVersion=0.1.15')
        del state['closure']['informationalVersionEvidence']
        self.assertEqual(len(self.invoke(state)), 2)

    def test_explicit_wrong_value(self):
        self.refuses(lambda s: s['canonical']['argv'].append('-p:InformationalVersion=wrong'))

    def test_explicit_duplicate(self):
        self.refuses(lambda s: s['canonical']['argv'].extend(['-p:InformationalVersion=0.1.15'] * 2))

    def test_alias_override_is_not_absent(self):
        self.refuses(lambda s: s['canonical']['argv'].append('/p:informationalversion=0.1.15'))

    def test_combined_override_is_not_absent(self):
        self.refuses(lambda s: s['canonical']['argv'].append('-p:Other=true;InformationalVersion=0.1.15'))

    def test_absent_evidence(self):
        self.refuses(lambda s: s['closure'].pop('informationalVersionEvidence'))

    def test_cross_owner(self):
        self.refuses(lambda s: s['proof'].__setitem__('provider', 'ByzantineUnits'))

    def test_cross_project(self):
        self.refuses(lambda s: s['proof'].__setitem__('project', 'runtime/units/ByzantineUnits.csproj'))

    def test_wrong_candidate_sha(self):
        self.refuses(lambda s: s['proof'].__setitem__('candidateDLLSHA256', 'a' * 64))

    def test_wrong_project_source_pin(self):
        self.refuses(lambda s: s['canonical']['project'].__setitem__('sha256', 'a' * 64))

    def test_wrong_generated_filename(self):
        self.refuses(lambda s: s['generated'].__setitem__('path', r'X:\owning-info\outputs\preview\obj\Release\Other.AssemblyInfo.cs'))

    def test_wrong_generated_root(self):
        self.refuses(lambda s: s['canonical']['argv'].__setitem__(2, '-p:BaseIntermediateOutputPath=X:\\other\\'))

    def test_raw_generated_hash(self):
        self.refuses(lambda s: s['generated'].__setitem__('base64', base64.b64encode(b'changed').decode()))

    def test_held_bookend_missing(self):
        self.refuses(lambda s: s['closure']['inputsAfter'].pop(s['generated_path']))

    def test_held_bookend_changed(self):
        self.refuses(lambda s: s['actual']['closure']['finalInputs'][s['generated_path']].__setitem__('sha256', 'a' * 64))

    def test_missing_actual_file_union(self):
        self.refuses(lambda s: s['actual'].__setitem__('fileUnion', []))

    def rewrite_generated(self, state, raw):
        pin = {'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)}
        state['generated'].update(pin, base64=base64.b64encode(raw).decode())
        for snapshot in (state['closure']['inputsBefore'], state['closure']['inputsAfter'],
                         state['actual']['inputsBefore'], state['actual']['closure']['finalInputs']):
            snapshot[state['generated_path']] = copy.deepcopy(pin)

    def test_duplicate_generated_attribute(self):
        def change(s):
            raw = base64.b64decode(s['generated']['base64'])
            self.rewrite_generated(s, raw + raw)
        self.refuses(change)

    def test_commented_generated_attribute(self):
        def change(s):
            self.rewrite_generated(s, b'/*\n' + base64.b64decode(s['generated']['base64']) + b'*/\n')
        self.refuses(change)

    def test_typed_metadata_value(self):
        self.refuses(lambda s: s['full']['candidateInventory']['assemblyAttrs'].__setitem__(0,
                     s['full']['candidateInventory']['assemblyAttrs'][0].replace('0.1.15', '0.1.16')))

    def test_typed_metadata_constructor(self):
        self.refuses(lambda s: s['full']['candidateInventory']['assemblyAttrs'].__setitem__(0,
                     s['full']['candidateInventory']['assemblyAttrs'][0].replace('::.ctor', '::.Other')))

    def test_duplicate_typed_metadata(self):
        self.refuses(lambda s: s['full']['candidateInventory']['assemblyAttrs'].extend(
                     s['full']['candidateInventory']['assemblyAttrs'][:]))

    def test_inventory_candidate_sha(self):
        self.refuses(lambda s: s['full']['candidate'].__setitem__('sha256', 'a' * 64))

    def test_actual_build_candidate_sha(self):
        self.refuses(lambda s: s['actual']['builds'][1]['dll'].__setitem__('sha256', 'a' * 64))

    def test_phase_sidecar_descriptor_cannot_be_substituted(self):
        self.refuses(lambda s: s['phases'][1]['arguments'].__setitem__('bytes', 1))

    def rewrite_sidecar(self, state, index, lines, update_phase=True):
        item = state['bundle']['artifacts'][index]
        raw = ''.join(base64.b64encode(line.encode()).decode() + '\n' for line in lines).encode()
        item['binding'] = {**item['binding'], 'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)}
        item['base64'] = base64.b64encode(raw).decode()
        if update_phase:
            state['phases'][index // 2]['arguments' if index % 2 == 0 else 'files'] = copy.deepcopy(item['binding'])

    def test_generated_source_not_in_actual_csc_args(self):
        self.refuses(lambda s: self.rewrite_sidecar(s, 2, ['/noconfig']))

    def test_generated_source_not_in_actual_filelist(self):
        self.refuses(lambda s: self.rewrite_sidecar(s, 3, [r'X:\other.cs']))

    def test_duplicate_csc_generated_source(self):
        self.refuses(lambda s: self.rewrite_sidecar(s, 0, ['/noconfig', s['generated_path'], s['generated_path']]))

    def test_sidecar_bundle_raw_pin(self):
        self.refuses(lambda s: s['bundle']['artifacts'][0].__setitem__('base64', base64.b64encode(b'changed').decode()))

    def test_capture_build_args_must_be_equal(self):
        self.refuses(lambda s: self.rewrite_sidecar(s, 2, ['/noconfig', '/checked+', s['generated_path']]))


class FixedCurrentOwnerGlobalsTests(unittest.TestCase):
    """Synthetic fixed-layout mutations; physical original five are a separate gate."""
    def fixture(self, provider='ByzantinePreview', owner='preview'):
        root = 'X:' + ntpath.sep + 'closed6d'
        game = 'X:' + ntpath.sep + 'selected-game'
        source = ntpath.join(root, 'source')
        projects = {'heraldry': 'runtime/team-heraldry/HeraldryRuntime.csproj',
                    'preview': 'runtime/preview/ByzantinePreview.csproj',
                    'units': 'runtime/units/ByzantineUnits.csproj',
                    'icon': 'runtime/icon-bearer/IconBearerController.csproj',
                    'border': 'runtime/troop-dds-20261012/owners/border-actions/BorderRiderActions.csproj'}
        project = projects[owner]
        cap = ntpath.join(root, 'outputs', owner, 'capture')
        rsp = ntpath.join(cap, 'globals.rsp')
        obj = ntpath.join(root, 'outputs', owner, 'obj') + ntpath.sep
        properties = ['-p:Configuration=Release', '-p:GameDir=' + game,
            '-p:ManagedDir=' + ntpath.join(game, 'Stronghold Crusader Definitive Edition_Data', 'Managed'),
            '-p:ExtenderDir=' + ntpath.join(game, 'BepInEx', 'plugins', '000shcdese'),
            '-p:BaseIntermediateOutputPath=' + obj, '-p:MSBuildProjectExtensionsPath=' + obj,
            '-p:OutputPath=' + ntpath.join(root, 'outputs', owner, 'bin') + ntpath.sep,
            '-p:AppendTargetFrameworkToOutputPath=false', '-p:AppendRuntimeIdentifierToOutputPath=false',
            '-p:SourceRevisionId=' + SCOPE.SIX_D_SOURCE_COMMIT, '-p:EnableSourceControlManagerQueries=false',
            '-p:Deterministic=true', '-p:RestoreConfigFile=' + ntpath.join(root, 'infrastructure', 'offline.NuGet.Config'),
            '-p:RestoreIgnoreFailedSources=false', '-p:RestoreNoCache=true', '-p:NuGetAudit=false',
            '-p:UseSharedCompilation=false', '-p:BuildInParallel=false', '-p:TreatWarningsAsErrors=true',
            '-p:IncludeSourceRevisionInInformationalVersion=false', '-p:ImportDirectoryBuildProps=false',
            '-p:ImportDirectoryBuildTargets=false']
        if owner in ('preview', 'units', 'icon'):
            properties.append('-p:HeraldryReferencePath=' + ntpath.join(root, 'outputs', 'heraldry', 'obj', 'Release', 'ByzantineTeamHeraldry.dll'))
        if owner == 'preview':
            properties.append('-p:DdsPreviewPageIndexDataSource=' + ntpath.join(root, 'generated', 'TrustedPageIndexData.g.cs'))
        documents = {}
        def put(name, value):
            raw = json.dumps(value, sort_keys=True).encode()
            ref = {'source': 'proof/' + name + '.json', 'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)}
            documents[ref['source']] = (copy.deepcopy(ref), value)
            return ref
        phases, originals = [], []
        for tag in ('capture', 'build1', 'build2'):
            argv = [ntpath.join('X:' + ntpath.sep, 'tools', 'dotnet.exe'),
                ntpath.join('X:' + ntpath.sep, 'tools', 'MSBuild.dll'),
                ntpath.join(source, project.replace('/', ntpath.sep)),
                '-nologo', '-m:1', '-nr:false', '-v:quiet', '@' + rsp,
                '-p:CustomAfterMicrosoftCSharpTargets=' + ntpath.join(root, 'infrastructure', owner + '.CaptureCompilerInputs.targets'),
                '-p:ProvideCommandLineArgs=true', '-p:UseSharedCompilation=false', '-p:DdsCaptureRoot=' + cap,
                '-t:PrepareResources,Compile', '-p:SkipCompilerExecution=' + ('true' if tag == 'capture' else 'false'),
                '-p:DdsCaptureTag=' + tag, '-getItem:Compile,ReferencePathWithRefAssemblies,Analyzer,EmbeddedResource',
                '-getProperty:NETCoreSdkVersion,CustomAfterMicrosoftCSharpTargets,MSBuildBinPath,RoslynTasksAssembly']
            original = {'owner': owner, 'phase': tag, 'argv': argv, 'exitCode': 0, 'error': None,
                        'closurePassed': True, 'ownedActiveAfter': 0}
            originals.append(original)
            phases.append({'tag': tag, 'rawPhase': put(tag + '-raw', original)})
        proof = {'schema': 'troop_dds_current_fixed_msbuild_globals_response/1', 'path': rsp}
        snapshots = [{}, {}, {}, {}]
        state = dict(row={'provider': provider, 'builds': [put(tag, phase) for tag, phase in zip(('build1', 'build2'), phases[1:])]},
            wanted={'project': project}, closure={'capture': put('capture', phases[0]), 'inputsBefore': snapshots[0],
                'inputsAfter': snapshots[1], 'argumentInputPaths': [rsp], 'msbuildGlobalsResponse': put('response', proof)},
            actual={'canonicalOwner': owner, 'inputsBefore': snapshots[2], 'closure': {'finalInputs': snapshots[3]},
                'configuredDependencyFiles': [rsp]}, canonical={'argv': copy.deepcopy(originals[0]['argv']),
                'sourceRoot': source, 'sourceCommit': SCOPE.SIX_D_SOURCE_COMMIT}, proof=proof, originals=originals,
            properties=properties, snapshots=snapshots, documents=documents)
        self.response(state, properties)
        return state

    def response(self, state, properties):
        raw = (chr(10).join(('"' + x + '"') if ' ' in x else x for x in properties) + chr(10)).encode()
        state['proof'].update(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(), base64=base64.b64encode(raw).decode())
        for snapshot in state['snapshots']:
            snapshot[state['proof']['path']] = {'sha256': state['proof']['sha256'], 'bytes': len(raw)}

    def invoke(self, state):
        def document(ref):
            saved, value = state['documents'][ref['source']]
            self.assertEqual(ref, saved)
            return value
        return SCOPE.current_compiler_msbuild_arguments(state['row'], state['wanted'], state['closure'],
            state['actual'], state['canonical'], document)

    def test_five_owner_shapes_keep_original_literal_argv(self):
        pairs = [('ByzantineTeamHeraldry', 'heraldry'), ('ByzantinePreview', 'preview'),
                 ('ByzantineUnits', 'units'), ('ByzantineIconBearerController', 'icon'),
                 ('ByzantineBorderRiderActions', 'border')]
        for provider, owner in pairs:
            with self.subTest(owner=owner):
                state = self.fixture(provider, owner)
                literal = copy.deepcopy(state['canonical']['argv'])
                effective = self.invoke(state)
                self.assertEqual(state['canonical']['argv'], literal)
                self.assertIn('-p:SourceRevisionId=' + SCOPE.SIX_D_SOURCE_COMMIT, effective)
                self.assertIn('-p:IncludeSourceRevisionInInformationalVersion=false', effective)
                self.assertNotIn('@' + state['proof']['path'], effective)

    def test_existing_inline_route_returns_original(self):
        argv = ['-p:SourceRevisionId=' + SCOPE.SIX_D_SOURCE_COMMIT]
        self.assertIs(SCOPE.current_compiler_msbuild_arguments({}, {}, {}, {}, {'argv': argv}, None), argv)

    def test_fixed_response_mutations_refuse(self):
        cases = {
            'missing-response': lambda s: s['closure'].pop('msbuildGlobalsResponse'),
            'wrong-owner': lambda s: s['actual'].__setitem__('canonicalOwner', 'units'),
            'wrong-source': lambda s: s['canonical'].__setitem__('sourceCommit', 'f' * 40),
            'raw-pin': lambda s: s['proof'].__setitem__('sha256', 'a' * 64),
            'bookend-drift': lambda s: s['snapshots'][3][s['proof']['path']].__setitem__('bytes', 1),
            'unheld-role': lambda s: s['closure']['argumentInputPaths'].clear(),
            'nested-response': lambda s: self.response(s, s['properties'] + ['@X:/nested.rsp']),
            'duplicate-property': lambda s: self.response(s, s['properties'] + [s['properties'][9]]),
            'alias-property': lambda s: self.response(s, [x.replace('-p:SourceRevisionId=', '/p:SourceRevisionId=') for x in s['properties']]),
            'changed-property': lambda s: self.response(s, [x.replace('-p:TreatWarningsAsErrors=true', '-p:TreatWarningsAsErrors=false') for x in s['properties']]),
            'inline-override': lambda s: s['canonical']['argv'].append('-p:SourceRevisionId=' + 'f' * 40),
            'raw-phase-argv': lambda s: s['originals'][1]['argv'].append('-p:InformationalVersion=changed'),
            'raw-phase-open': lambda s: s['originals'][2].__setitem__('ownedActiveAfter', 1),
            'raw-phase-failed': lambda s: s['originals'][0].__setitem__('exitCode', 1),
        }
        for name, mutate in cases.items():
            with self.subTest(case=name):
                state = self.fixture()
                mutate(state)
                with self.assertRaises(ValueError):
                    self.invoke(state)


    def test_same_size_raw_bytes_with_same_properties_refuse(self):
        state = self.fixture()
        raw = base64.b64decode(state['proof']['base64'])
        changed = raw.replace(bytes([10]), bytes([13]), 1)
        self.assertEqual(len(raw), len(changed))
        self.assertNotEqual(raw, changed)
        self.assertEqual([SCOPE.compiler_words(x) for x in raw.decode().splitlines()],
                         [SCOPE.compiler_words(x) for x in changed.decode().splitlines()])
        state['proof']['base64'] = base64.b64encode(changed).decode()
        with self.assertRaisesRegex(ValueError, 'raw bytes/hash/length'):
            self.invoke(state)

    def test_response_path_and_each_bookend_leg_refuse(self):
        for leg in range(4):
            with self.subTest(bookend=leg):
                state = self.fixture()
                state['snapshots'][leg][state['proof']['path']]['sha256'] = 'b' * 64
                with self.assertRaisesRegex(ValueError, 'input bookends'):
                    self.invoke(state)
        for role in ('descriptor', 'argv'):
            with self.subTest(path=role):
                state = self.fixture()
                if role == 'descriptor': state['proof']['path'] += '.other'
                else: state['canonical']['argv'][7] += '.other'
                with self.assertRaises(ValueError):
                    self.invoke(state)

    def test_source_namespace_can_differ_from_output_namespace(self):
        state = self.fixture()
        source = 'Y:' + ntpath.sep + 'frozen6d' + ntpath.sep + 'source'
        state['canonical']['sourceRoot'] = source
        project = ntpath.join(source, state['wanted']['project'].replace('/', ntpath.sep))
        state['canonical']['argv'][2] = project
        for original in state['originals']: original['argv'][2] = project
        properties = [('-p:DdsPreviewPageIndexDataSource=' + ntpath.join(ntpath.dirname(source), 'generated', 'TrustedPageIndexData.g.cs'))
                      if value.startswith('-p:DdsPreviewPageIndexDataSource=') else value for value in state['properties']]
        self.response(state, properties)
        self.assertIn('-p:SourceRevisionId=' + SCOPE.SIX_D_SOURCE_COMMIT, self.invoke(state))


class PortableRecipeBindingTests(unittest.TestCase):
    """Actual binders, synthetic paths and in-memory document transport only."""
    def policy(self):
        refs = [{'source': 'proof/evidence' + str(i) + '.json', 'sha256': sha, 'bytes': size}
                for i, (sha, size) in enumerate(sorted(SCOPE.SIX_D_SOURCE_EVIDENCE))]
        return {'bindingProfile': 'portable-candidate-6d/1', 'sourceAuthorityProfile': 'candidate-6d/1',
                'sourceCommit': SCOPE.SIX_D_SOURCE_COMMIT, 'sourceEvidence': refs}

    def recipe(self):
        return {'schema': 'troop_dds_source_build_recipe/2', 'scopeAdmission': self.policy(),
                'sourceFiles': {'runtime/example.cs': 'a' * 64}, 'binarySources': [],
                'abiReportOutputRole': 'actual-json-option',
                'abiToolchain': {name: str(i + 1) * 64 for i, name in enumerate(
                    ('dotnet.exe','abicheck.dll','mono.cecil.dll','abicheck.deps.json','abicheck.runtimeconfig.json'))}}

    def tool_state(self, root=r'X:\relocated'):
        recipe = self.recipe();argv = [ntpath.join(root, 'host', 'dotnet.exe'), ntpath.join(root, 'tool', 'AbiCheck.dll')]
        key = lambda value: ntpath.normcase(ntpath.normpath(value))
        paths = [key(argv[0]), key(argv[1])] + [key(ntpath.join(ntpath.dirname(argv[1]), name))
                for name in ('mono.cecil.dll','abicheck.deps.json','abicheck.runtimeconfig.json')]
        before = {path: value for path, value in zip(paths, recipe['abiToolchain'].values())}
        return recipe, argv, before, key

    def test_v2_explicit_opt_in_and_source_union(self):
        r = self.recipe();self.assertEqual(TX.source_build_recipe_profile(r), 'portable-candidate-6d')
        self.assertIn('runtime/example.cs', TX.loader_source_paths('owning-source', r))

    def test_unknown_non6d_or_missing_profile_refuse(self):
        changes = [lambda r:r.update(schema='troop_dds_source_build_recipe/3'),
                   lambda r:r['scopeAdmission'].update(sourceCommit='0' * 40),
                   lambda r:r['scopeAdmission'].update(sourceAuthorityProfile='candidate-other/1'),
                   lambda r:r['scopeAdmission'].pop('bindingProfile'),
                   lambda r:r.update(scopeAdmission=[])]
        for mutate in changes:
            r = self.recipe();mutate(r)
            with self.subTest(recipe=r), self.assertRaises(RuntimeError): TX.source_build_recipe_profile(r)

    def test_legacy_recipe_stays_legacy(self):
        self.assertEqual(TX.source_build_recipe_profile({'schema':'troop_dds_source_build_recipe/1'}), 'legacy')

    def test_same_tools_at_two_declared_locations(self):
        for root in (r'X:\relocated', r'Y:\independent'):
            r, argv, before, key = self.tool_state(root)
            self.assertEqual(TX.source_portable_abi_tools(r, argv, before, key), before)

    def test_missing_unknown_and_case_duplicate_tool_roles_refuse(self):
        for role in ('missing','unknown','duplicate-case'):
            r, argv, before, key = self.tool_state()
            if role == 'missing': r['abiToolchain'].pop('mono.cecil.dll')
            elif role == 'unknown': r['abiToolchain']['other.dll'] = 'f' * 64
            else: r['abiToolchain']['Mono.Cecil.dll'] = r['abiToolchain']['mono.cecil.dll']
            with self.subTest(role=role), self.assertRaises(RuntimeError): TX.source_portable_abi_tools(r, argv, before, key)

    def test_host_checker_wrong_name_and_missing_companion_refuse(self):
        for index in (0,1,2):
            r, argv, before, key = self.tool_state()
            if index < 2: argv[index] += '.other'
            else: before.pop(next(p for p in before if p.endswith('mono.cecil.dll')))
            with self.subTest(index=index), self.assertRaises(RuntimeError): TX.source_portable_abi_tools(r, argv, before, key)

    def test_wrong_tool_hash_and_other_directory_companion_refuse(self):
        for mode in ('hash','directory'):
            r, argv, before, key = self.tool_state();path = next(p for p in before if p.endswith('mono.cecil.dll'))
            if mode == 'hash': before[path] = 'f' * 64
            else: before[key(r'Z:\elsewhere\mono.cecil.dll')] = before.pop(path)
            with self.subTest(mode=mode), self.assertRaises(RuntimeError): TX.source_portable_abi_tools(r, argv, before, key)

    def test_portable_runtime_identity_and_legacy_path_equality(self):
        actual = {'path':r'X:\runtime\python.exe','sha256':'a' * 64,'bytes':123}
        stable = {k:actual[k] for k in ('sha256','bytes')}
        self.assertTrue(SCOPE.physical_runtime_identity(actual, stable, True))
        self.assertTrue(SCOPE.physical_runtime_identity(actual, actual, False))
        changed = dict(actual, path=r'Y:\runtime\python.exe')
        self.assertTrue(SCOPE.physical_runtime_identity(changed, stable, True))
        self.assertFalse(SCOPE.physical_runtime_identity(changed, actual, False))
        self.assertFalse(SCOPE.physical_runtime_identity(dict(actual, bytes=124), stable, True))
        self.assertFalse(SCOPE.physical_runtime_identity(dict(actual, sha256='b' * 64), stable, True))

    def test_portable_policy_unknown_or_non6d_refuses(self):
        self.assertFalse(SCOPE.portable_binding_policy({'sourceCommit':'f9a0bdc771322e0becaef72d96f11781757ece08'}))
        for key, value in [('bindingProfile','portable-other/1'),('sourceCommit','0' * 40)]:
            p = self.policy();p[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError): SCOPE.portable_binding_policy(p)

    def command_state(self):
        base = FixedCurrentOwnerGlobalsTests();state = base.fixture()
        def put(name, value):
            raw = json.dumps(value, sort_keys=True).encode();ref = {'source':'proof/' + name + '.json',
                'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
            state['documents'][ref['source']] = (ref, value);return ref
        capture = state['documents'][state['closure']['capture']['source']][1]
        capture['rawClosedEvidence'] = {'canonicalInputs':put('canonical-portable',state['canonical']),
            'captureResult':put('actual-portable',state['actual'])}
        state['closure']['capture'] = put('capture-portable',capture)
        state['row']['compilerClosure'] = put('closure-portable',state['closure'])
        def document(ref):
            saved,value = state['documents'][ref['source']];self.assertEqual(ref,saved);return value
        refs = [r'X:\selected-game\Stronghold Crusader Definitive Edition_Data\Managed',
                r'X:\selected-game\BepInEx\core',r'X:\selected-game\BepInEx\plugins\000shcdese',
                r'X:\closed6d\outputs\heraldry\obj\Release']
        host = {'path':r'X:\tools\dotnet.exe','sha256':'a' * 64,'bytes':123}
        policy = self.policy();policy['compareCommand'] = {'host':{k:host[k] for k in ('sha256','bytes')},
            'referenceRoles':['compiler-managed','compiler-bepinex-core','compiler-se','candidate-heraldry'],'keepNops':False}
        producer = {'argv':[host['path']], 'toolPath':r'X:\tool\ParityGate.dll'}
        raw = {'options':{'refs':refs,'keepNops':False}}
        actual = {'pinsBefore':{host['path']:{k:host[k] for k in ('sha256','bytes')}}}
        return state,policy,producer,raw,actual,document

    def invoke_command(self, bundle):
        state,policy,producer,raw,actual,document = bundle
        return SCOPE.compare_command_binding(state['row'],state['wanted'],policy,producer,raw,actual,document)

    def test_four_refs_derive_from_validated_actual_response(self):
        b = self.command_state();self.assertEqual(self.invoke_command(b)[2],b[3]['options']['refs'])

    def test_unknown_missing_duplicate_or_reordered_reference_roles_refuse(self):
        for mode in ('unknown','missing','duplicate','order'):
            b = self.command_state();roles = b[1]['compareCommand']['referenceRoles']
            if mode == 'unknown': roles[0] = 'chosen-path'
            elif mode == 'missing': roles.pop()
            elif mode == 'duplicate': roles[1] = roles[0]
            else: roles.reverse()
            with self.subTest(mode=mode), self.assertRaises(ValueError): self.invoke_command(b)

    def test_changed_actual_refs_or_host_hash_refuse(self):
        for mode in ('refs','host'):
            b = self.command_state()
            if mode == 'refs': b[3]['options']['refs'][0] = r'Z:\unbound'
            else: b[4]['pinsBefore'][b[2]['argv'][0]]['sha256'] = 'f' * 64
            with self.subTest(mode=mode), self.assertRaises(ValueError): self.invoke_command(b)

    def test_legacy_command_keeps_exact_paths(self):
        b = list(self.command_state());command = b[1]['compareCommand'];b[1].pop('bindingProfile')
        command['host']['path'] = b[2]['argv'][0];command['toolPath'] = b[2]['toolPath']
        command['refs'] = b[3]['options']['refs'];command.pop('referenceRoles')
        self.assertEqual(self.invoke_command(b)[2],command['refs'])
        command['host']['path'] = r'Y:\other\dotnet.exe'
        with self.assertRaises(KeyError): self.invoke_command(b)


    def scope_model(self, module, keep_nops=False):
        """Tiny full caller; transport/compiler/history/tool issuance are models.

        All real raw/source-pack/inventory/review/command/caller predicates run.
        Empty identical inventories avoid pretending the model reviews a real DLL.
        """
        documents = {}
        def put(name, value):
            raw = json.dumps(value, sort_keys=True, separators=(',', ':')).encode()
            ref = {'source':'scope-model/' + name + '.json','sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
            documents[ref['source']] = (ref,value);return ref
        source = 'runtime/source.cs';data = b'class ConstructedScope {}';sha = hashlib.sha256(data).hexdigest()
        bindings = {source:{'blobSHA256':sha,'exportSHA256':sha}}
        behavior = {'allowedChanges':['Explicit constructed empty-inventory caller control'],
                    'protectedBehavior':['No actual source/build admission is issued'],
                    'forbiddenChanges':['No game/native or real provider behavior claim']}
        wanted = {'provider':'ByzantineTeamHeraldry','target':'BepInEx/plugins/ByzantineTeamHeraldry/ByzantineTeamHeraldry.dll',
                  'project':source,'sourceFiles':{source:sha},'scopeAdmission':{
                    'expectedBehaviorScopeSHA256':module.digest(behavior),'protectedEqualSelectors':['/characteristics']}}
        wanted_ref = put('wanted',wanted);closure_ref = put('closure',{'declared':'compiler authority boundary'})
        row = {k:wanted[k] for k in ('provider','target','project')}
        row.update(beforeSHA256='1' * 64,afterSHA256='2' * 64,recipe=wanted_ref,recipeSHA256=wanted_ref['sha256'],compilerClosure=closure_ref)
        inventory = {'assemblyDesc':'constructed','assemblyAttrs':[],'moduleDesc':'constructed','moduleAttrs':[],
            'characteristics':'constructed','references':{},'moduleReferences':{},'resources':{},'exportedTypes':{},
            'typeRefKinds':{},'typeOrder':[],'literals':{},'methodCount':0,'bodyCount':0,'types':{}}
        refs = [r'X:\constructed\refs'];host = {'path':r'X:\tools\dotnet.exe','sha256':'3' * 64,'bytes':123}
        tool = r'X:\tools\ParityGate.dll';before = r'X:\constructed\before.dll';after = r'X:\constructed\after.dll'
        sides = {label:{'path':path,'sha256':row[field],'size':1,'assembly':'Constructed 1.0.0.0','compiler':{}}
            for label,path,field in [('baseline',before,'beforeSHA256'),('candidate',after,'afterSHA256')]}
        stats = {side+kind:0 for side in ('baseline','candidate') for kind in ('Types','TypeDefs','Methods','Bodies','Literals')}
        stats.update(generatedPairedByContent=0,generatedPairedByOrder=0,generatedOnlyBaseline=0,
                     generatedOnlyCandidate=0,typeDefOrderIdentical=True)
        raw = {'tool':'ParityGate/2','generatedAtUtc':'constructed unit model','verdict':'PASS',**sides,
            'options':{'refs':refs,'keepNops':keep_nops},'normalization':['constructed'],
            'counts':{'differences':0,'byStatus':{},'byClass':{},'byKind':{}},'unexplainedMembers':[],
            'differences':[],'unusedAllowlistEntries':[],'warnings':[],'stats':stats,'generatedRenames':[],
            'needsReview':[],'humanReviewed':[],'allowlist':None,'host':{'runtime':'model','dotnetSdk':'model'}}
        raw_ref = put('raw',raw)
        projection = {'schema':'paritygate-full-inventory/1','tool':raw['tool'],
            **{side:{k:sides[side][k] for k in ('sha256','size','assembly')} for side in sides},
            'normalization':raw['normalization'],'keepNops':keep_nops,
            'baselineInventory':inventory,'candidateInventory':copy.deepcopy(inventory)}
        inventory_ref = put('inventory',projection)
        pack_ref = put('pack',{'schema':'owning_source_raw_pack/1','files':{source:{
            'base64':base64.b64encode(data).decode(),'sha256':sha,'bytes':len(data)}}})
        policy = self.policy();policy.update(producerToolSHA256='4' * 64,producerSourcePins={source:sha},
            compareCommand={'host':{k:host[k] for k in ('sha256','bytes')},
                'referenceRoles':['compiler-managed','compiler-bepinex-core','compiler-se','candidate-heraldry'],
                'keepNops':keep_nops})
        for ref in policy['sourceEvidence']:documents[ref['source']] = (ref,{'declared':'source authority boundary'})
        recipe = {'schema':'troop_dds_source_build_recipe/2','scopeAdmission':policy,'sourceFiles':{source:sha}}
        invariants = {name:{'baselineSHA256':module.digest(value),'candidateSHA256':module.digest(value),
            'mode':'equal','sourceSpans':[0],'reason':'Constructed identical inventory; actual projection predicate runs'}
            for name,value in module.projections(inventory).items()}
        review = {'schema':'owning_source_agent_scope_review/1','authority':{
            'kind':'agent-source-review','human':False,'reviewer':'constructed unit test boundary'},
            'limitations':module.LIMITATIONS,'provider':row['provider'],'recipeSHA256':row['recipeSHA256'],
            'compilerClosureSHA256':closure_ref['sha256'],'rawParity':raw_ref,'fullInventory':inventory_ref,
            'sourcePack':pack_ref,'sourceCommit':module.SIX_D_SOURCE_COMMIT,'sourceDomain':bindings,
            'sourceEvidence':policy['sourceEvidence'],'expectedBehaviorScope':behavior,
            'sourceSpans':[{'source':source,'startByte':0,'endByte':len(data),'sha256':sha,
                'purpose':'Actual constructed raw source bytes, no production source authority'}],
            'inventoryDeltas':[],'rawWarnings':[],'rawStats':stats,'generatedRenames':[],'parityDeltas':[],
            'invariants':invariants,'protectedEqualSelectors':['/characteristics']}
        review_ref = put('review',review)
        argv = [host['path'],tool,'--baseline',before,'--baseline-sha256',row['beforeSHA256'],
                '--candidate',after,'--candidate-sha256',row['afterSHA256'],'--refs',*refs,
                '--out',r'X:\constructed\REPORT.json','--inventory-json',r'X:\constructed\INVENTORY.json']
        if keep_nops:argv.append('--keep-nops')
        snapshots = {host['path']:{k:host[k] for k in ('sha256','bytes')},tool:{'sha256':'4' * 64,'bytes':1},
            before:{'sha256':row['beforeSHA256'],'bytes':1},after:{'sha256':row['afterSHA256'],'bytes':1},
            r'X:\constructed\source.cs':{'sha256':sha,'bytes':len(data)}}
        actual = {'argv':argv,'exitCode':0,'stopCause':None,'elapsedSeconds':0.1,'externalTimeoutSeconds':30,
                  'pinsBefore':snapshots,'pinsAfter':copy.deepcopy(snapshots),
                  'artifacts':{'rawParity':raw_ref,'fullInventory':inventory_ref}}
        actual_ref = put('actual',actual)
        producer = {'schema':'paritygate_inventory_actual_metadata/1','toolSHA256':'4' * 64,
            'sourcePinsBefore':{source:sha},'sourcePinsAfter':{source:sha},'baselineSHA256':row['beforeSHA256'],
            'candidateSHA256':row['afterSHA256'],'rawParity':raw_ref,'fullInventory':inventory_ref,
            'exitCode':0,'timedOut':False,'execution':actual_ref,'argv':argv,'sourcePaths':{source:r'X:\constructed\source.cs'},
            'toolPath':tool,'rawParityPath':r'X:\constructed\REPORT.json','fullInventoryPath':r'X:\constructed\INVENTORY.json'}
        producer_ref = put('producer',producer);qualification = put('historical',{'declared':'historical authority boundary'})
        scope = {'schema':'troop_dds_owning_source_scope/2','provider':row['provider'],
            'beforeSHA256':row['beforeSHA256'],'afterSHA256':row['afterSHA256'],'recipeSHA256':row['recipeSHA256'],
            'compilerClosureSHA256':closure_ref['sha256'],'sourceCommit':module.SIX_D_SOURCE_COMMIT,
            'rawParity':raw_ref,'fullInventory':inventory_ref,'sourcePack':pack_ref,'review':review_ref,
            'producer':producer_ref,'historicalQualification':{'role':'historical-png','baselineSHA256':'5' * 64,'evidence':qualification}}
        def document(ref):
            saved,value = documents[ref['source']];self.assertEqual(ref,saved);return value
        return scope,row,wanted,recipe,bindings,document,qualification,actual

    def invoke_full_scope_model(self, module, state):
        scope,row,wanted,recipe,bindings,document,qualification,actual = state
        with patch.object(module,'current_compiler_input_closure',return_value=module.SIX_D_SOURCE_COMMIT), \
                patch.object(module,'historical_qualification',return_value=qualification), \
                patch.object(module,'producer_source_domain',return_value={'declared':'producer-source boundary'}), \
                patch.object(module,'portable_comparison_refs',return_value=[r'X:\constructed\refs']), \
                patch.object(module,'validate_tool_build',return_value={'declared':'tool-build authority boundary'}):
            return module.validate_owning_source_scope(scope,row,wanted,recipe,bindings,document)

    def test_complete_scope_caller_reaches_both_keep_nops_argv(self):
        for flag in (False,True):
            state = self.scope_model(SCOPE,flag)
            with self.subTest(keepNops=flag):
                facts = self.invoke_full_scope_model(SCOPE,state)
                self.assertEqual(facts['rawDeltaCount'],0)
                self.assertEqual(facts['rawParityVerdict'],'PASS')

    def test_complete_scope_caller_refuses_changed_final_keep_nops_argument(self):
        state = self.scope_model(SCOPE,True)
        # The execution and producer share argv deliberately, to reach the final
        # grammar check rather than fail the earlier equality predicate.
        state[-1]['argv'].pop()
        with self.assertRaisesRegex(ValueError,'exact supported argv'):
            self.invoke_full_scope_model(SCOPE,state)


class C1DefaultOffProfileTests(unittest.TestCase):
    """Constructed transport/compiler models; never production C1 evidence."""
    START = 'M:System.Void ByzantineUnits.UnitsPlugin::Start(BepInEx.Logging.ManualLogSource,System.IntPtr,System.ReadOnlySpan`1<System.Byte>)'

    def policy(self):
        return {'sourceAuthorityProfile':'candidate-c1-default-off/1',
                'bindingProfile':'portable-candidate-c1-default-off/1',
                'sourceCommit':SCOPE.C1_SOURCE_COMMIT,
                'sourceCorrection':copy.deepcopy(SCOPE.C1_SOURCE_CORRECTION),
                'sourceEvidence':[{'source':'proof/c1-' + str(i) + '.json','sha256':sha,'bytes':size}
                    for i,(sha,size) in enumerate(sorted(SCOPE.C1_SOURCE_EVIDENCE))]}

    def test_exact_c1_opt_in_and_distinct_basis(self):
        policy=self.policy()
        self.assertEqual(SCOPE.source_review_authority(policy),'candidate-c1-default-off')
        self.assertTrue(SCOPE.portable_binding_policy(policy))
        self.assertEqual(SCOPE.compiler_source_origin(SCOPE.C1_SOURCE_COMMIT,policy,'candidate-c1-default-off'),SCOPE.C1_SOURCE_COMMIT)
        recipe={'schema':'troop_dds_source_build_recipe/2','scopeAdmission':policy,'sourceFiles':{'runtime/source.cs':'a'*64}}
        self.assertEqual(TX.source_build_recipe_profile(recipe),'portable-candidate-c1-default-off')
        self.assertIn('runtime/source.cs',TX.loader_source_paths('owning-source',recipe))
        with self.assertRaises(ValueError):
            SCOPE.compiler_source_origin(SCOPE.SIX_D_SOURCE_COMMIT,policy,'candidate-c1-default-off')

    def test_c1_requires_exact_correction_and_all_four_evidence_refs(self):
        changes=[lambda p:p.update(sourceCommit=SCOPE.SIX_D_SOURCE_COMMIT),
                 lambda p:p.update(bindingProfile='portable-candidate-6d/1'),
                 lambda p:p.pop('sourceCorrection'),
                 lambda p:p['sourceCorrection'].update(schema='any-default-off'),
                 lambda p:p['sourceCorrection']['sourceFiles'].update({'runtime/units/src/UnitsPlugin.cs':'0'*64}),
                 lambda p:p['sourceEvidence'].pop(),
                 lambda p:p['sourceEvidence'].__setitem__(1,copy.deepcopy(p['sourceEvidence'][0]))]
        for change in changes:
            p=self.policy();change(p)
            with self.subTest(policy=p),self.assertRaises(ValueError):SCOPE.source_review_authority(p)

    def test_c1_fixed_rsp_keeps_default_and_requires_units_query(self):
        helper=FixedCurrentOwnerGlobalsTests()
        for provider,owner in [('ByzantineTeamHeraldry','heraldry'),('ByzantinePreview','preview'),
                               ('ByzantineUnits','units'),('ByzantineIconBearerController','icon'),
                               ('ByzantineBorderRiderActions','border')]:
            s=helper.fixture(provider,owner);s['canonical']['sourceCommit']=SCOPE.C1_SOURCE_COMMIT
            props=[x.replace(SCOPE.SIX_D_SOURCE_COMMIT,SCOPE.C1_SOURCE_COMMIT) for x in s['properties']]
            helper.response(s,props)
            if owner=='units':
                for p in s['originals']:p['argv'][-1]+=',EnableExperimentalSelectionBar'
                s['canonical']['argv'][-1]+=',EnableExperimentalSelectionBar'
            self.assertIn('-p:SourceRevisionId='+SCOPE.C1_SOURCE_COMMIT,helper.invoke(s))
            if owner=='units':
                s['canonical']['argv'][-1]=s['canonical']['argv'][-1].replace(',EnableExperimentalSelectionBar','')
                with self.assertRaises(ValueError):helper.invoke(s)
                s['canonical']['argv'][-1]+=',EnableExperimentalSelectionBar'
                helper.response(s,props+['-p:EnableExperimentalSelectionBar=false'])
                with self.assertRaises(ValueError):helper.invoke(s)

    def compiler_model(self):
        documents={};bundle={'schema':'troop_dds_compiler_sidecar_bytes/1','artifacts':[]}
        args=['/noconfig','/define:TRACE;UNIT_LOADER','src\\UnitsPlugin.cs']
        def put(name,value):
            ref={'source':'c1-model/'+name+'.json','sha256':SCOPE.digest(value),'bytes':len(json.dumps(value).encode())}
            documents[ref['source']]=(ref,value);return ref
        phases=[]
        for tag in ('capture','build1','build2'):
            phase={'tag':tag}
            for role,lines in [('arguments',args),('files',[r'X:\source\runtime\units\src\SelectionBar.cs',r'X:\source\runtime\units\src\UnitsPlugin.cs'])]:
                raw=''.join(base64.b64encode(line.encode()).decode()+'\n' for line in lines).encode()
                ref={'source':'c1-model/'+tag+'.'+role+'.b64','sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
                bundle['artifacts'].append({'binding':ref,'base64':base64.b64encode(raw).decode()});phase[role]=ref
            phases.append(phase)
        bundle_ref=put('sidecars',bundle)
        closure={'capture':put('capture',phases[0]),'informationalVersionEvidence':put('info',{'sidecars':bundle_ref})}
        row={'provider':'ByzantineUnits','project':'runtime/units/ByzantineUnits.csproj','builds':[put('build1',phases[1]),put('build2',phases[2])]}
        wanted={'sourceFiles':dict(SCOPE.C1_SOURCE_CORRECTION['sourceFiles'])}
        bindings={p:{'blobSHA256':sha,'exportSHA256':sha} for p,sha in wanted['sourceFiles'].items()}
        actual={'evaluatedProperties':{'EnableExperimentalSelectionBar':'false'},
                'capturedEvaluatedItems':{'Compile':[{'FullPath':r'X:\source\runtime\units\src\UnitsPlugin.cs'}]},
                'actualCompilerArguments':list(args),
                'fileUnion':[r'X:\source\runtime\units\src\SelectionBar.cs'],
                'configuredDependencyFiles':[r'X:\source\runtime\units\src\SelectionBarPolicy.cs']}
        def document(ref):
            saved,value=documents[ref['source']];self.assertEqual(saved,ref);return value
        return row,wanted,closure,actual,bindings,document,bundle,phases

    def test_c1_inline_msbuild_arguments_are_refused(self):
        helper=FixedCurrentOwnerGlobalsTests()
        state=helper.fixture('ByzantineUnits','units')
        state['canonical']['sourceCommit']=SCOPE.C1_SOURCE_COMMIT
        state['canonical']['argv']=[word for word in state['canonical']['argv'] if not word.startswith('@')]
        with self.assertRaisesRegex(ValueError,'C1 requires its fixed actual MSBuild response'):
            helper.invoke(state)
        # This successor changes only C1. Existing six-d inline records still
        # take their original early return; their caller guards remain separate.
        state['canonical']['sourceCommit']=SCOPE.SIX_D_SOURCE_COMMIT
        self.assertEqual(helper.invoke(state),state['canonical']['argv'])

    def set_csc_arguments(self,state,args,tags=('capture','build1','build2')):
        for phase in state[-1]:
            if phase['tag'] not in tags:continue
            item=next(x for x in state[-2]['artifacts'] if x['binding']==phase['arguments'])
            raw=''.join(base64.b64encode(x.encode()).decode()+'\n' for x in args).encode()
            item['binding'].update(sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw));item['base64']=base64.b64encode(raw).decode()

    def test_c1_actual_source_roles_allow_held_uncompiled_feature_files(self):
        state=self.compiler_model()
        SCOPE.c1_default_off_compiler(*state[:6])

    def test_c1_refuses_actual_evaluated_compile_and_property(self):
        for change in [lambda s:s[3]['evaluatedProperties'].update(EnableExperimentalSelectionBar='true'),
                       lambda s:s[3]['evaluatedProperties'].pop('EnableExperimentalSelectionBar'),
                       lambda s:s[3]['capturedEvaluatedItems']['Compile'].append({'FullPath':r'X:\source\runtime\units\src\SelectionBarPolicy.cs'}),
                       lambda s:s[1]['sourceFiles'].update({'runtime/units/src/SelectionBar.cs':'a'*64}),
                       lambda s:s[4]['runtime/units/src/UnitsPlugin.cs'].update(exportSHA256='0'*64)]:
            s=self.compiler_model();change(s)
            with self.assertRaises(ValueError):SCOPE.c1_default_off_compiler(*s[:6])

    def test_c1_refuses_actual_csc_source_symbol_or_one_phase_drift(self):
        for extra in ('src\\SelectionBar.cs','/define:BYZANTINE_EXPERIMENTAL_SELECTION_BAR','/embed:src\\SelectionBarPolicy.cs'):
            s=self.compiler_model();s[3]['actualCompilerArguments'].append(extra)
            self.set_csc_arguments(s,s[3]['actualCompilerArguments'])
            with self.subTest(argument=extra),self.assertRaises(ValueError):SCOPE.c1_default_off_compiler(*s[:6])
        s=self.compiler_model();self.set_csc_arguments(s,s[3]['actualCompilerArguments']+['src\\SelectionBar.cs'],('build2',))
        with self.assertRaisesRegex(ValueError,'argument lists agree'):SCOPE.c1_default_off_compiler(*s[:6])

    def clean_inventory(self):
        return {'types':{'T:ByzantineUnits.UnitsPlugin':{'members':{self.START:{'kind':'method','body':['ret']}}}}}

    def test_c1_emitted_absence_requires_all_exact_types_field_and_start(self):
        SCOPE.c1_default_off_inventory(self.clean_inventory())
        for name in sorted(SCOPE.C1_SELECTION_TYPES):
            i=self.clean_inventory();i['types'][name]={}
            with self.subTest(type=name),self.assertRaisesRegex(ValueError,'twelve'):SCOPE.c1_default_off_inventory(i)
        i=self.clean_inventory();i['types']['T:ByzantineUnits.SelectionBar/Unexpected']={}
        with self.assertRaisesRegex(ValueError,'nested type'):SCOPE.c1_default_off_inventory(i)
        i=self.clean_inventory();i['types']['T:ByzantineUnits.UnitsPlugin']['members']['F:ByzantineUnits.SelectionBar ByzantineUnits.UnitsPlugin::selectionBar']={}
        with self.assertRaisesRegex(ValueError,'field'):SCOPE.c1_default_off_inventory(i)
        i=self.clean_inventory();i['types']['T:ByzantineUnits.UnitsPlugin']['members'][self.START]['body'].insert(0,'newobj ByzantineUnits.SelectionBar::.ctor()')
        with self.assertRaisesRegex(ValueError,'startup still references'):SCOPE.c1_default_off_inventory(i)

    def c1_scope_model(self,keep_nops=False,units=False):
        # Existing complete caller model retains explicit compiler/history/tool
        # transport stubs. C1 authority/portable routing/final caller code run.
        helper=PortableRecipeBindingTests();state=list(helper.scope_model(SCOPE,keep_nops))
        scope,row,wanted,recipe,bindings,document,qualification,actual=state
        policy=recipe['scopeAdmission'];oldrefs=policy['sourceEvidence']
        c1=self.policy();c1['sourceEvidence']=[*oldrefs,{'source':'scope-model/c1-root.json','sha256':'32d6bca7ebeb055f20287d82edc3c8e8d24cd4fd4c1bbe26665efbee698f1ada','bytes':836}]
        policy.update(c1);scope['sourceCommit']=SCOPE.C1_SOURCE_COMMIT
        review=document(scope['review']);review['sourceCommit']=SCOPE.C1_SOURCE_COMMIT;review['sourceEvidence']=policy['sourceEvidence']
        if units:
            # Finite real inventory/caller routing, with the same explicit
            # compiler/transport authority stubs as the original full model.
            target='BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll'
            wanted.update(provider='ByzantineUnits',target=target)
            row.update(provider='ByzantineUnits',target=target)
            scope['provider']=review['provider']='ByzantineUnits'
            full=document(scope['fullInventory']);raw=document(scope['rawParity'])
            plugin={'desc':[],'attrs':[],'members':{self.START:{'kind':'method','desc':[],
                'attrs':[],'body':['ret']}}}
            for side in ('baselineInventory','candidateInventory'):
                full[side].update(types={'T:ByzantineUnits.UnitsPlugin':copy.deepcopy(plugin)},
                    typeOrder=['T:ByzantineUnits.UnitsPlugin'],methodCount=1,bodyCount=1)
            for side in ('baseline','candidate'):
                for field in ('Types','TypeDefs','Methods','Bodies'):raw['stats'][side+field]=1
            review['rawStats']=raw['stats']
            review['invariants']={name:{'baselineSHA256':SCOPE.digest(value),
                'candidateSHA256':SCOPE.digest(value),'mode':'equal','sourceSpans':[0],
                'reason':'Constructed identical retained startup body; no production authority'}
                for name,value in SCOPE.projections(full['baselineInventory']).items()}
        def c1_document(ref):
            if ref==c1['sourceEvidence'][-1]:return {'declared':'fixed Root receipt transport boundary; no actual source authority claimed'}
            return document(ref)
        state[5]=c1_document;return tuple(state)

    def test_complete_c1_scope_caller_uses_current_profile_and_both_keep_nops_routes(self):
        for flag in (False,True):
            state=self.c1_scope_model(flag)
            with patch.object(SCOPE,'current_compiler_input_closure',return_value=SCOPE.C1_SOURCE_COMMIT), \
                 patch.object(SCOPE,'historical_qualification',return_value=state[6]), \
                 patch.object(SCOPE,'producer_source_domain',return_value={'declared':'producer source boundary'}), \
                 patch.object(SCOPE,'portable_comparison_refs',return_value=[r'X:\constructed\refs']), \
                 patch.object(SCOPE,'validate_tool_build',return_value={'declared':'tool build boundary'}):
                facts=SCOPE.validate_owning_source_scope(*state[:6])
            self.assertEqual(facts['actualCompilerSourceCommit'],SCOPE.C1_SOURCE_COMMIT)
            self.assertEqual(facts['sourceAuthorityProfile'],'candidate-c1-default-off/1')
            self.assertEqual(facts['priorSourceBasisCommit'],SCOPE.SIX_D_SOURCE_COMMIT)

    def test_complete_c1_units_scope_caller_reaches_emitted_absence_guard(self):
        for retained_reference in (False,True):
            state=self.c1_scope_model(units=True)
            if retained_reference:
                full=state[5](state[0]['fullInventory'])
                full['candidateInventory']['types']['T:ByzantineUnits.UnitsPlugin']['members'][self.START]['body'].insert(0,'newobj ByzantineUnits.SelectionBar::.ctor()')
            with patch.object(SCOPE,'current_compiler_input_closure',return_value=SCOPE.C1_SOURCE_COMMIT), \
                 patch.object(SCOPE,'historical_qualification',return_value=state[6]), \
                 patch.object(SCOPE,'producer_source_domain',return_value={'declared':'producer source boundary'}), \
                 patch.object(SCOPE,'portable_comparison_refs',return_value=[r'X:\constructed\refs']), \
                 patch.object(SCOPE,'validate_tool_build',return_value={'declared':'tool build boundary'}):
                if retained_reference:
                    with self.assertRaisesRegex(ValueError,'startup still references'):
                        SCOPE.validate_owning_source_scope(*state[:6])
                else:
                    facts=SCOPE.validate_owning_source_scope(*state[:6])
                    self.assertEqual(facts['selectionBarTypesAbsent'],sorted(SCOPE.C1_SELECTION_TYPES))


if __name__ == "__main__":
    unittest.main(testRunner=unittest.TextTestRunner(stream=sys.stdout))
