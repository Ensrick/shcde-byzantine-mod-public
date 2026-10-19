"""Finite input binding for the existing fixtures' actual owning-source branch."""
import base64
import hashlib
import json
from pathlib import Path

PROVIDERS = {"ByzantinePreview", "ByzantineUnits", "ByzantineBorderRiderActions",
             "ByzantineIconBearerController", "ByzantineTeamHeraldry"}
BORDER_COMMIT = "3f796398512596b4a1e601870a7e5715cfc0dade"
BORDER_BASELINE_SHA = "ccc69aa48d0866cce8f118533930a637fed0c35ce2a86ebb8e6bd3bab3a85559"
BORDER_SOURCE_MANIFEST_SHA = "105a8213ea59ca6529b77657535da97b7976587ca249ae3a12e6669fbcbf4005"


FIXTURE_PREFIX = "runtime/troop-dds-20261012/fixtures/"
FIXTURE_NAMES = frozenset(['ART_EVIDENCE_FIXTURES.md', 'AncillaryAudit.cs', 'ArtEvidenceBoundaries.cs', 'ArtEvidenceIntegration.cs', 'ArtEvidenceMain.cs', 'CaptureFixtureCompilerInputs.targets', 'Corpus.csproj', 'CorpusHost.cs', 'CorpusProgram.cs', 'CorpusTrace.cs', 'EntryHost.cs', 'Fixtures.csproj', 'Program.cs', 'README.md', 'art_evidence_entry_checks.py', 'corpus_checks.py', 'entry_checks.py', 'owning_source_inputs.py'])

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


JSON_BYTE_CAP = 8 * 1024 * 1024


def read_ref(ref, max_bytes=None):
    path = Path(ref["path"]).resolve()
    length = ref["bytes"]
    if type(length) is not int or length < 0 or (max_bytes is not None and length > max_bytes):
        raise RuntimeError("Named input descriptor exceeds its declared read bound.")
    if path.stat().st_size != length:
        raise RuntimeError(f"Named input length changed before read: {path}")
    with path.open("rb") as stream:
        raw = stream.read(length + 1)
    if len(raw) != length or hashlib.sha256(raw).hexdigest() != ref["sha256"]:
        raise RuntimeError(f"Named input changed: {path}")
    return raw


def read_json_ref(ref):
    return json.loads(read_ref(ref, JSON_BYTE_CAP))


def read_json_path(path):
    path = Path(path).resolve()
    length = path.stat().st_size
    if not 0 <= length <= JSON_BYTE_CAP:
        raise RuntimeError("Initial metadata JSON exceeds 8MiB before read/parse.")
    with path.open("rb") as stream:
        raw = stream.read(JSON_BYTE_CAP + 1)
    if len(raw) != length or len(raw) > JSON_BYTE_CAP:
        raise RuntimeError("Initial metadata JSON changed or exceeded 8MiB while reading.")
    return json.loads(raw)


def load(path, stack, source):
    path, stack, source = Path(path).resolve(), Path(stack).resolve(), Path(source).resolve()
    data = read_json_path(path)
    if data.get("schema") not in {"current5_owning_source_qa_inputs/1", "current5_owning_source_qa_inputs/2"} or data.get("kind") != "actual-owning-source" or data.get("loaderBuildKind") != "owning-source":
        raise RuntimeError("Actual owning-source manifest required.")
    if Path(data["dependencyRoot"]).resolve() != stack:
        raise RuntimeError("Frozen dependency root differs from the explicit manifest.")
    rows = data["providers"]
    if len(rows) != 5 or {r["provider"] for r in rows} != PROVIDERS:
        raise RuntimeError("Exactly five distinct owning providers are required.")
    build_ref = data["compilerBuilds"]
    logical = build_ref["source"]
    if (not isinstance(logical, str) or not logical or "\\" in logical or ":" in logical or
            logical.startswith("/") or any(part in ["", ".", ".."] for part in logical.split("/"))):
        raise RuntimeError("Compiler proof source must be its exact canonical relative artifact name.")
    build = read_json_ref(build_ref)
    if (build.get("schema") != "troop_dds_source_compiler_builds/1" or
            build.get("mode") != "source-build" or build.get("loaderBuildKind") != "owning-source" or
            any(k in build for k in ["deployable", "finalQA", "qa", "compilerBuilds", "entrypoints", "corpus", "sourceBuildReceipt", "sourceBuildReceiptSHA256"])):
        raise RuntimeError("A pre-QA actual compiler/build closure record is required; release/design/graft receipts are not accepted.")
    roles2 = data["schema"] == "current5_owning_source_qa_inputs/2"
    if roles2 != ("candidateStackContext" in build):
        raise RuntimeError("Candidate context requires its explicit successor QA profile.")
    built = {r["target"].replace("\\", "/").rsplit("/", 1)[-1].removesuffix(".dll"): r
             for r in build["providers"]}
    if len(build["providers"]) != 5 or len(built) != 5 or set(built) != PROVIDERS:
        raise RuntimeError("Compiler/build record does not bind the exact five providers.")
    for name, row in built.items():
        if (row["provider"] != name or len(row["builds"]) != 2 or
                not all(row[k] for k in ["project", "recipe", "recipeSHA256", "sourceScope", "sourceScopeSHA256", "compilerClosure"])):
            raise RuntimeError("Actual two-build compiler/source-closure controls are incomplete.")
    # One global static ABI control precedes lifecycle QA. The release validator
    # separately checks its raw report/execution facts; no raw `passed` is assumed.
    static_ref = data["staticABI"]
    if not isinstance(static_ref, dict) or set(static_ref) != {"path", "source", "sha256", "bytes"}:
        raise RuntimeError("Exact physical/logical global static ABI binding required.")
    def logical_document(ref):
        if not isinstance(ref, dict) or set(ref) != {"source", "sha256", "bytes"}:
            raise RuntimeError("Exact canonical static ABI document descriptor required.")
        name, fingerprint, length = ref["source"], ref["sha256"], ref["bytes"]
        if (not isinstance(name, str) or not name or "\\" in name or ":" in name or
                name.startswith("/") or any(part in ["", ".", ".."] for part in name.split("/")) or
                not isinstance(fingerprint, str) or len(fingerprint) != 64 or
                any(c not in "0123456789abcdef" for c in fingerprint) or
                type(length) is not int or not 0 <= length <= 8 * 1024 * 1024):
            raise RuntimeError("Canonical bounded static ABI document identity required.")
        if build["artifacts"].count(ref) != 1:
            raise RuntimeError("Static ABI document must be declared once in pre-QA artifacts.")
        return ref
    declared_static = logical_document(build["staticABI"])
    if {k: static_ref[k] for k in ["source", "sha256", "bytes"]} != declared_static:
        raise RuntimeError("Physical static ABI input differs from the pre-QA logical binding.")
    if Path(static_ref["path"]).stat().st_size != declared_static["bytes"]:
        raise RuntimeError("Static ABI document length differs before read.")
    control = read_json_ref(static_ref)
    static_keys = {"schema", "evidenceKind", "installationStackIndexSHA256",
                   "adapterSourceSHA256", "validatorSourceSHA256", "rawReport", "execution", "facts"}
    static_schema = "troop_dds_source_static_abi_control/1"
    if not isinstance(control, dict):
        raise RuntimeError("Exact source/stack-bound global static ABI control required.")
    selected_context_sha = build["installationStackBaseline"]["indexSHA256"]
    if "candidateStackContext" in build:
        context_ref = logical_document(build["candidateStackContext"])
        selected_context_sha = context_ref["sha256"]
        static_keys.add("candidateStackContextSHA256")
        static_schema = "troop_dds_source_static_abi_control/2"
        if (control.get("candidateStackContextSHA256") != selected_context_sha or
                data.get("dependencyContextSHA256") != selected_context_sha):
            raise RuntimeError("Selected candidate/static ABI/dependency context hashes differ.")
    elif "dependencyContextSHA256" in data and data["dependencyContextSHA256"] != selected_context_sha:
        raise RuntimeError("Installed static ABI/dependency parent context hashes differ.")
    if (not isinstance(control, dict) or set(control) != static_keys or
            control["schema"] != static_schema or
            control["evidenceKind"] != "actual-closed-AbiCheck-report" or
            control["installationStackIndexSHA256"] != build["installationStackBaseline"]["indexSHA256"] or
            control["adapterSourceSHA256"] != build["sourceHashes"]["runtime/troop-dds-20261012/release/source_build_abi_adapter.py"] or
            control["validatorSourceSHA256"] != build["sourceHashes"]["runtime/troop-dds-20261012/release/transaction.py"] or
            not isinstance(control["facts"], dict)):
        raise RuntimeError("Exact source/stack-bound global static ABI control required.")
    logical_document(control["rawReport"])
    logical_document(control["execution"])
    identities = {str(path): sha(path), str(Path(build_ref["path"]).resolve()): build_ref["sha256"],
                  str(Path(static_ref["path"]).resolve()): static_ref["sha256"]}
    if roles2:
        candidate_selection(data, build, identities)
        actual_roles = module_roles(data, built, build, identities)
        if actual_roles != data["_candidateModuleRoles"]:
            raise RuntimeError("Module roles differ from authenticated original/current/candidate bytes.")
    else:
        module_paths = set()
        for row in rows:
            if row["provider"] == "ByzantineBorderRiderActions" and row["original"]["sha256"] != BORDER_BASELINE_SHA:
                raise RuntimeError("Border original must be the exact installed3f baseline, not future variants.")
            for label, key in [("original", "beforeSHA256"), ("candidate", "afterSHA256")]:
                ref = row[label]
                read_ref(ref)
                module = str(Path(ref["path"]).resolve())
                if module in module_paths or ref["sha256"] != built[row["provider"]][key]:
                    raise RuntimeError("Source-build original/candidate identity or path uniqueness mismatch.")
                module_paths.add(module)
                identities[module] = ref["sha256"]
    border = data["borderProfile"]
    if border != {"sourceCommit": BORDER_COMMIT, "actions": 29, "phases": 2, "rowsPerLayer": 16,
                  "variants": False}:
        raise RuntimeError("Only the historical installed3f Border profile is supported.")
    border_source = data["borderHistoricalSourceManifest"]
    if border_source["sha256"] != BORDER_SOURCE_MANIFEST_SHA:
        raise RuntimeError("Border historical source identity differs from the exact installed3f manifest.")
    read_ref(border_source)
    identities[str(Path(border_source["path"]).resolve())] = border_source["sha256"]
    # Independent frozen fixture-name union plus committed recipe/compiler map.
    # A caller cannot shrink the exact domain by omitting unused fixture sources.
    expected = {p[len(FIXTURE_PREFIX):]: h for p, h in build["sourceHashes"].items() if p.startswith(FIXTURE_PREFIX)}
    if set(expected) != FIXTURE_NAMES:
        raise RuntimeError("Complete committed fixture source union differs from the reviewed existing fixture domain.")
    refs = data["fixtureSourceInputs"]
    named = {ref["relative"]: ref for ref in refs}
    if len(named) != len(refs) or set(named) != FIXTURE_NAMES or len({n.casefold() for n in named}) != len(named):
        raise RuntimeError("Missing, extra or duplicate canonical fixture source name.")
    existing = Path(data["linkedSharedFixtureRoot"]).resolve()
    for name, ref in sorted(named.items()):
        read_ref(ref)
        if ref["sha256"] != expected[name]:
            raise RuntimeError("Named fixture bytes differ from committed recipe/compiler source inputs.")
        identities[str(Path(ref["path"]).resolve())] = ref["sha256"]
    direct = {"entry_checks.py", "corpus_checks.py", "EntryHost.cs", "AncillaryAudit.cs", "Program.cs", "CorpusHost.cs", "CorpusProgram.cs", "Fixtures.csproj", "Corpus.csproj", "owning_source_inputs.py", "CaptureFixtureCompilerInputs.targets"}
    for name in direct:
        if Path(named[name]["path"]).resolve() != source / name:
            raise RuntimeError("The executed private fixture source does not match its canonical source pin.")
    for name in ["ArtEvidenceIntegration.cs", "ArtEvidenceBoundaries.cs", "CorpusTrace.cs"]:
        if Path(named[name]["path"]).resolve() != existing / name:
            raise RuntimeError("Linked shared fixture source does not match its exact canonical source pin.")
    if not roles2:
        for ref in data["dependencyFiles"]:
            dependency = Path(ref["path"]).resolve()
            if not dependency.is_relative_to(stack):
                raise RuntimeError("Dependency pin escapes the frozen stack.")
            read_ref(ref)
            identities[str(dependency)] = ref["sha256"]
        required = {"SHCDESE.dll", "BepInEx.dll", "mscorlib.dll", "UnityEngine.CoreModule.dll"}
        if not required <= {Path(r["path"]).name for r in data["dependencyFiles"]}:
            raise RuntimeError("Explicit current SE/BepInEx/corelib/Unity bindings are required.")
    return data, identities, existing, dict(sorted(expected.items()))


def module_roles(data, built, build, identities):
    """Join /2 roles to an exact pre-QA record and indexed historical baseline.

    This fixture input join is not a compiler/baseline issuer. The existing
    final source-build consumer independently authenticates the pre-QA proof.
    """
    ref = data["historicalBaselineIndex"]
    original = build["originalArtBaseline"]
    if (ref["sha256"] != original["indexSHA256"] or
            ref["sha256"] != build["baselineIndexSHA256"] or
            Path(ref["path"]).resolve() != Path(original["path"]).resolve() / "index.json"):
        raise RuntimeError("Historical PNG index differs from the actual pre-QA original baseline.")
    index = read_json_ref(ref)
    if index.get("schema") != "troop_dds_baseline/1" or index.get("complete") is not True:
        raise RuntimeError("Complete indexed historical PNG baseline required.")
    records = {r["source"]: r for r in index["records"]}
    if len(records) != len(index["records"]):
        raise RuntimeError("Duplicate historical baseline source record.")
    identities[str(Path(ref["path"]).resolve())] = ref["sha256"]
    paths = set()
    result = {}
    for row in data["providers"]:
        if set(row) != {"provider", "historicalPng", "currentDds", "candidateDds"}:
            raise RuntimeError("Explicit historical PNG/current DDS/candidate DDS roles required.")
        name = row["provider"]
        target = "BepInEx/plugins/" + name + "/" + name + ".dll"
        captured = records.get(target)
        if not captured or captured["copy"] != "stack/" + target:
            raise RuntimeError("Historical provider is absent from the indexed stack role.")
        expected = {"historicalPng": captured["sha256"],
                    "currentDds": built[name]["beforeSHA256"],
                    "candidateDds": built[name]["afterSHA256"]}
        if name == "ByzantineBorderRiderActions" and expected["historicalPng"] != BORDER_BASELINE_SHA:
            raise RuntimeError("Historical Border control must remain the exact installed3f PNG baseline.")
        result[name] = {}
        for role in ("historicalPng", "currentDds", "candidateDds"):
            binding = row[role]
            module = str(Path(binding["path"]).resolve())
            folded = module.casefold()
            if folded in paths or binding["sha256"] != expected[role]:
                raise RuntimeError("Source-build module role identity or unique path mismatch.")
            if role == "historicalPng" and (binding["bytes"] != captured["bytes"] or
                    Path(module) != Path(original["path"]).resolve() / captured["copy"]):
                raise RuntimeError("Historical PNG module path/length differs from its indexed copy.")
            if Path(module) != Path(data["_candidateModulePaths"][name][role]):
                raise RuntimeError("Module input path differs from authenticated selected role.")
            read_ref(binding)
            paths.add(folded)
            identities[module] = binding["sha256"]
            result[name][role] = {k: binding[k] for k in ("sha256", "bytes")}
    return result


def unchanged(identities):
    if any(sha(path) != identity for path, identity in identities.items()):
        raise RuntimeError("Named source, module or dependency changed during execution.")


def new_receipt(data, runs, source_inputs, preparation_inputs):
    receipt = {"kind": "actual-owning-source", "sourceCompilerBuilds": {"source": data["compilerBuilds"]["source"], "sha256": data["compilerBuilds"]["sha256"], "bytes": data["compilerBuilds"]["bytes"]},
            "sourceCompilerBuildsSHA256": data["compilerBuilds"]["sha256"], "runs": runs,
            "source_inputs": source_inputs, "preparation_inputs": preparation_inputs,
            "loaderBuildKind": "owning-source", "source_and_module_identities_stable": True,
            "legacyGraftReceiptReused": False, "providerTokenPreservationClaimed": False}
    if data["schema"] == "current5_owning_source_qa_inputs/2":
        build = read_json_ref(data["compilerBuilds"])
        candidate_selection(data, build, {})
        receipt.update(**data["_candidateDependencyBinding"])
        receipt.update(moduleRoleSchema="historical-png-current-dds-candidate-dds/1",
                       historicalBaselineIndexSHA256=data["historicalBaselineIndex"]["sha256"],
                       moduleRoles=module_roles(data, {r["provider"]: r for r in build["providers"]}, build, {}))
    return receipt


# Reuse the existing SDK/Csc capture seam for the host's actual source list.
# This is a source-input observation, not a full compiler/runtime closure claim.
def compile_capture_properties(source, work):
    capture = work / "compile-capture"
    capture.mkdir(parents=True, exist_ok=False)
    return ["-p:CustomAfterMicrosoftCSharpTargets=" + str(source / "CaptureFixtureCompilerInputs.targets"),
            "-p:ProvideCommandLineArgs=true", "-p:SkipCompilerExecution=false",
            "-p:FixtureCaptureRoot=" + capture.as_posix()]


def read_compile_capture(source, work, data, kind):
    root = work / "compile-capture"
    def read_capture(name):
        path = root / name
        if path.stat().st_size > 2 * 1024 * 1024:
            raise RuntimeError("Fixture compiler capture sidecar exceeds 2MiB.")
        values = [base64.b64decode(line, validate=True).decode("utf-8") for line in path.read_text(encoding="utf-8-sig").splitlines()]
        if not values or len(values) > 4096:
            raise RuntimeError("Fixture compiler capture is empty/oversized.")
        return values, {"sha256": sha(path), "bytes": path.stat().st_size}
    files, file_pin = read_capture("files.b64")
    arguments, argument_pin = read_capture("args.b64")
    paths = [Path(value).resolve() for value in files]
    if len({str(path).casefold() for path in paths}) != len(paths):
        raise RuntimeError("Duplicate/colliding evaluated fixture Compile inputs.")
    names = {"EntryHost.cs", "AncillaryAudit.cs", "ArtEvidenceIntegration.cs", "ArtEvidenceBoundaries.cs"}
    names |= {"Program.cs"} if kind == "entrypoints" else {"CorpusHost.cs", "CorpusProgram.cs", "CorpusTrace.cs"}
    refs = {ref["relative"]: ref for ref in data["fixtureSourceInputs"]}
    required = {Path(refs[name]["path"]).resolve() for name in names}
    generated = set(paths) - required
    if not required <= set(paths) or any(not path.is_relative_to(work / "obj") or path.suffix != ".cs" for path in generated):
        raise RuntimeError("Actual evaluated fixture Compile source set omits a linked source or adds an unreviewed source.")
    csc_sources = []
    for argument in arguments:
        value = argument.strip('"')
        if not value.startswith(("/", "-")) and value.lower().endswith(".cs"):
            path = Path(value)
            csc_sources.append((path if path.is_absolute() else source / path).resolve())
    if len(csc_sources) != len(paths) or set(csc_sources) != set(paths):
        raise RuntimeError("Actual Csc source arguments differ from evaluated Compile/linked inputs.")
    for name in names:
        read_ref(refs[name])
    return {"kind": "actual-evaluated-Csc-fixture-source-inputs", "files": file_pin, "arguments": argument_pin,
            "committed_fixture_names": sorted(names),
            "generated_sources": {str(path.relative_to(work)): {"sha256": sha(path), "bytes": path.stat().st_size} for path in sorted(generated)},
            "actual_compile_sources": {str(path): {"sha256": sha(path), "bytes": path.stat().st_size} for path in sorted(paths)},
            "fullCompilerClosureClaimed": False}


def candidate_selection(data, build, identities):
    """Revalidate /2 selection using its exact source-bound production consumer.

    Full compiler/scope admission is still independently performed by the final
    candidate consumer. This join never issues original/installed authority.
    """
    import types
    ref = data['contextValidatorSource']
    relative = 'runtime/troop-dds-20261012/release/transaction.py'
    if (set(ref) != {'path', 'source', 'sha256', 'bytes'} or ref['source'] != relative
            or ref['sha256'] != build['sourceHashes'].get(relative)):
        raise RuntimeError('Exact source-bound candidate context consumer required.')
    raw = read_ref(ref, 1024 * 1024)
    module = types.ModuleType('_bound_candidate_context_consumer')
    module.__file__ = str(Path(ref['path']).resolve())
    exec(compile(raw, module.__file__, 'exec'), module.__dict__)
    root = Path(data['compilerBuilds']['path']).resolve().parent
    artifacts = build['artifacts']
    def document(binding):
        if artifacts.count(binding) != 1:
            raise RuntimeError('Candidate context/recipe must occur once in pre-QA artifacts.')
        return module.source_build_document(root, binding)
    recipe = document(build['sourceRecipe'])
    document(build['candidateStackContext'])
    bindings = {name: {'exportSHA256': value} for name, value in build['sourceHashes'].items()}
    effective, selected = module.source_candidate_stack_context(root, build['candidateStackContext'],
        build['originalArtBaseline'], build['installationStackBaseline'], recipe, bindings)
    roles = module.source_candidate_module_roles(root, build, selected)
    by_path = {}
    for role, path in selected['physicalDependencies'].items():
        key = str(Path(path).resolve()).casefold()
        if key in by_path:
            raise RuntimeError('Ambiguous selected physical dependency role.')
        by_path[key] = role
    dependencies = {}
    for item in data['dependencyFiles']:
        path = Path(item['path']).resolve()
        role = by_path.get(str(path).casefold())
        if role is None or role in dependencies:
            raise RuntimeError('Dependency input is absent/duplicated in the actual selected physical map.')
        read_ref(item)
        dependencies[role] = {key: item[key] for key in ('path', 'sha256', 'bytes')}
        identities[str(path)] = item['sha256']
    value = {'dependencyRoot': data['dependencyRoot'],
             'dependencyContextSHA256': data['dependencyContextSHA256'],
             'dependencySelection': dependencies, 'runtimeTimeCapabilityAccepted': False}
    module.source_candidate_dependency_binding(value, selected, effective)
    identities[str(Path(ref['path']).resolve())] = ref['sha256']
    for binding in (build['candidateStackContext'], build['sourceRecipe']):
        identities[str(module.source_build_file(root, binding))] = binding['sha256']
    data['_candidateDependencyBinding'] = value
    data['_candidateModuleRoles'] = roles
    data['_candidateModulePaths'] = {name: {
        'historicalPng': str(Path(build['originalArtBaseline']['path']).resolve() / ('stack/BepInEx/plugins/' + name + '/' + name + '.dll')),
        'currentDds': selected['physicalDependencies']['BepInEx/plugins/' + name + '/' + name + '.dll'],
        'candidateDds': str(root / (name + '/candidate/' + name + '.dll'))} for name in roles}
    return selected


def add_offline_arguments(parser):
    parser.add_argument("--dotnet-host", type=Path, required=True)
    parser.add_argument("--offline-config", type=Path, required=True)
    parser.add_argument("--nuget-packages", type=Path, required=True)
    parser.add_argument("--sdk-version", required=True)
    parser.add_argument("--runtime-version", required=True)


def validate_offline_arguments(args):
    args.dotnet_host, args.offline_config, args.nuget_packages = (value.resolve() for value in
        [args.dotnet_host, args.offline_config, args.nuget_packages])
    if not args.dotnet_host.is_file() or not args.offline_config.is_file() or not args.nuget_packages.is_dir():
        raise RuntimeError("Explicit existing offline host/config/cache required")
    if any(len(value.split(".")) != 3 or not all(part.isdecimal() for part in value.split("."))
           for value in [args.sdk_version, args.runtime_version]):
        raise RuntimeError("Exact stable SDK/runtime versions required")


def prepare_offline_output(args, out):
    # Intentional correction: owning QA must refuse an existing output tree,
    # matching the maintained classic runners rather than reusing prior results.
    if out.exists():
        raise RuntimeError("Fresh isolated fixture output outside frozen inputs required")
    out.mkdir(parents=True, exist_ok=False)
    (out / "global.json").write_text(json.dumps({"sdk": {"version": args.sdk_version,
        "rollForward": "disable", "allowPrerelease": False}}, indent=2) + "\n", encoding="utf-8")


def build_offline_host(args, source, existing, work, out, project, invoke):
    capture = work / "compile-capture"
    capture_properties = compile_capture_properties(source, work)
    common = ["-p:ImportDirectoryBuildProps=false", "-p:ImportDirectoryBuildTargets=false",
              "-p:UseSharedCompilation=false", "-p:BuildInParallel=false", "-p:TreatWarningsAsErrors=true",
              "-p:NuGetAudit=false", "-p:RestoreFallbackFolders=", "-p:RestoreUseStaticGraphEvaluation=false",
              "-p:FixtureWork=" + work.as_posix(), "-p:ExistingFixtureSource=" + existing.as_posix(),
              "-p:RuntimeFrameworkVersion=" + args.runtime_version, "-p:TargetLatestRuntimePatch=true"]
    restore = [str(args.dotnet_host), "restore", str(source / project), "--disable-parallel", "--no-cache",
               "--configfile", str(args.offline_config), "--packages", str(args.nuget_packages), *common]
    compile = [str(args.dotnet_host), "build", str(source / project), "-c", "Release", "--nologo", "-v", "q",
               "--no-restore", "--disable-build-servers", "-m:1", "-nr:false", *common, *capture_properties]
    invoke(restore, work / "restore.log", cwd=out, failure_label="Offline fixture build")
    invoke(compile, out / "build.log", cwd=out, failure_label="Offline fixture build")
    return capture
