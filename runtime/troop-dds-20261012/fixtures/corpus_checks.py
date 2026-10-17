"""Serial, declared metadata corpus measurement; no engine/game entry points."""
import argparse
import hashlib
import json
import statistics
import subprocess
import sys
from pathlib import Path


def sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for data in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(data)
    return digest.hexdigest()


def invoke(command, log):
    with log.open("wb") as output:
        result = subprocess.run(command, creationflags=subprocess.CREATE_NO_WINDOW,
                                stdout=output, stderr=subprocess.STDOUT)
    result.stdout = log.read_text(encoding="utf-8", errors="replace")
    result.stderr = ""
    if result.returncode:
        raise RuntimeError(f"Corpus exit {result.returncode}; see {log}")


def source_inventory(source):
    return {path.relative_to(source).as_posix(): sha(path) for path in sorted(source.rglob("*")) if path.is_file()}


def owning_main():
    import importlib.util
    helper_path = Path(__file__).resolve().with_name("owning_source_inputs.py")
    spec = importlib.util.spec_from_file_location("_exact_owning_source_inputs", helper_path)
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    load = helper.load
    unchanged = helper.unchanged
    new_receipt = helper.new_receipt
    read_ref = helper.read_ref
    parser = argparse.ArgumentParser(description="Actual owning-source complete Units/Preview metadata corpus")
    for name in ["source", "stack", "baseline", "converted", "owning-source-manifest", "mapping", "out"]:
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    source, stack, baseline, converted, mapping, out = (getattr(args, n).resolve() for n in
        ["source", "stack", "baseline", "converted", "mapping", "out"])
    if Path(__file__).resolve() != source / "corpus_checks.py":
        raise RuntimeError("Execute the exact private fixture source runner.")
    data, identities, existing, fixture_inputs = load(args.owning_source_manifest, stack, source)
    corpus = data["corpus"]
    read_ref(corpus["baselineIndex"], helper.JSON_BYTE_CAP); read_ref(corpus["mapping"], helper.JSON_BYTE_CAP)
    if Path(corpus["baselineIndex"]["path"]).resolve() != baseline / "index.json" or Path(corpus["mapping"]["path"]).resolve() != mapping or Path(corpus["convertedRoot"]).resolve() != converted:
        raise RuntimeError("Complete corpus roots differ from explicit bindings.")
    index = helper.read_json_ref(corpus["baselineIndex"]); final_map = helper.read_json_ref(corpus["mapping"])
    build_receipt = helper.read_json_ref(data["compilerBuilds"])
    if build_receipt["assetContractSHA256"] != corpus["mapping"]["sha256"]:
        raise RuntimeError("Final mapping is not the actual pre-QA compiler-build asset contract.")
    if not index["complete"] or not final_map["complete"]:
        raise RuntimeError("Complete immutable baseline and final conversion map required.")
    if set(corpus["banks"]) != {"ByzantinePreview", "ByzantineUnits"}:
        raise RuntimeError("This metadata corpus covers exactly Units and Preview; other three providers require separate real-cohort evidence.")
    identities[str(baseline / "index.json")] = sha(baseline / "index.json"); identities[str(mapping)] = sha(mapping)
    if any(out == root or root in out.parents for root in [source, stack, baseline, converted]):
        raise RuntimeError("Corpus output must be outside all frozen source/dependency/art roots.")
    sources = source_inventory(source); out.mkdir(parents=True, exist_ok=True); work = out / "host"
    invoke(["dotnet", "build", str(source / "Corpus.csproj"), "-c", "Release", "--nologo",
            f"-p:FixtureWork={work.as_posix()}", f"-p:ExistingFixtureSource={existing}",
            *helper.compile_capture_properties(source, work)], out / "build.log")
    compiled = helper.read_compile_capture(source, work, data, "corpus")
    host = work / "bin/TroopDdsCorpus.dll"; runs = []; reports = {}; signatures = {}
    rows = {r["provider"]: r for r in data["providers"]}
    for sample in range(4):
        for provider in ["ByzantinePreview", "ByzantineUnits"]:
            row = rows[provider]
            for label, key, art in [("original", "original", baseline / "art"), ("candidate", "candidate", converted)]:
                run = out / f"sample-{sample}" / provider / label; run.mkdir(parents=True, exist_ok=True)
                invoke(["dotnet", str(host), row[key]["path"], str(run), str(stack), str(art), "owning-source"], run / "checks.log")
                report = helper.read_json_path(run / "report.json")
                if not report["passed"] or report["provider"] != provider or report["inputKind"] != "actual-owning-source" or report["input_sha256"] != row[key]["sha256"]:
                    raise RuntimeError("Actual source corpus outcome/identity mismatch.")
                if not report["trace_observation_controls_passed"] or report["host_platform"]["captured_platform_assemblies_loaded"]:
                    raise RuntimeError("Corpus observation/platform boundary failed.")
                if any(report["native_boundary_snapshot"][k] for k in ["Textures", "Materials", "Sprites", "Decodes", "Live"]):
                    raise RuntimeError("Metadata corpus allocated art or crossed upload boundary.")
                if report["trace_totals"]["algorithms"] != ["ByzantineStartupHash.WindowsSha256"]:
                    raise RuntimeError("Actual BCrypt provider changed.")
                expected_skips = corpus["skippedCatalogEntries"].get(provider, [])
                if json.dumps(report["skipped_catalog_entries"], sort_keys=True) != json.dumps(expected_skips, sort_keys=True):
                    raise RuntimeError("Unexpected missing catalog bank; named skips must match frozen corpus.")
                banks = report["coverage"]
                expected = corpus["banks"][provider]
                if len(expected) != len(set(expected)) or sorted(v["folder"] for v in banks) != sorted(expected):
                    raise RuntimeError("Full named-bank cohort differs; a bank count alone is insufficient.")
                signature = json.dumps(banks, sort_keys=True)
                if provider in signatures and signatures[provider] != signature:
                    raise RuntimeError("Original/new/repeated bank, frame, flag or alias coverage differs.")
                signatures[provider] = signature
                trace = json.dumps({"totals": report["trace_totals"], "visits": report["file_hash_visits"]}, sort_keys=True)
                k = provider, label
                if k in reports and reports[k]["trace"] != trace:
                    raise RuntimeError("Repeated file/hash accounting differs.")
                reports[k] = {"trace": trace, "report": report}
                runs.append({"provider": provider, "outcome": label, "sample": sample,
                             "cache_request": "uncontrolled" if sample == 0 else "warm-requested",
                             "input": row[key], "target": "BepInEx/plugins/" + provider + "/" + provider + ".dll",
                             "input_sha256": row[key]["sha256"], "passed": True, "trace_totals": report["trace_totals"],
                             "report": (run / "report.json").relative_to(out).as_posix(), "report_sha256": sha(run / "report.json"),
                             "coverage_banks": len(banks), "elapsed_us": report["elapsed_us"], "memory": report["memory"]})
    # Preserve post-measurement independent full-file digest binding, never prewarm sample0.
    assets = {}; frozen = {r["source"]: r for r in index["records"] if r["copy"].startswith("art/")}
    for label, art in [("original", baseline / "art"), ("candidate", converted)]:
        paths = sorted({v["path"] for (provider, outcome), record in reports.items() if outcome == label
                        for v in record["report"]["file_hash_visits"] if not v["path"].startswith("<")})
        assets[label] = {name: {"sha256": sha(art / name), "bytes": (art / name).stat().st_size} for name in paths}
        for (provider, outcome), record in reports.items():
            if outcome != label: continue
            for visit in record["report"]["file_hash_visits"]:
                if visit["path"].startswith("<"):
                    if "ByzantineStartupHash.FastHash::Create()" not in visit["entrypoint"]: raise RuntimeError("Hash path attribution lost.")
                    continue
                actual = assets[label][visit["path"]]
                if visit["hash_calls"] and (visit["hashed_bytes"] != actual["bytes"] * visit["hash_calls"] or visit["digests"] != [actual["sha256"].upper()]):
                    raise RuntimeError("Observed full-file hash/length differs.")
        if label == "original":
            for name, actual in assets[label].items():
                if name not in frozen or any(frozen[name][k] != actual[k] for k in ["sha256", "bytes"]): raise RuntimeError("Original asset differs from immutable capture.")
    if source_inventory(source) != sources: raise RuntimeError("Private corpus source changed.")
    unchanged(identities)
    summary = []
    for provider in ["ByzantinePreview", "ByzantineUnits"]:
        medians = {label: statistics.median(r["elapsed_us"] for r in runs if r["provider"] == provider and r["outcome"] == label and r["sample"] > 0) for label in ["original", "candidate"]}
        summary.append({"provider": provider, "warm_requested_median_us": medians, "original_over_candidate_time_ratio": medians["original"] / medians["candidate"]})
    receipt = new_receipt(data, runs, fixture_inputs, sources)
    receipt.update(schema="troop_dds_owning_source_metadata_corpus_checks/1", passed=True,
                   host_dll_sha256=sha(host), fixture_compiler_inputs=compiled, asset_inputs=assets, summary=summary,
                   baseline_index_sha256=corpus["baselineIndex"]["sha256"], mapping_sha256=corpus["mapping"]["sha256"],
                   full_file_hash_length_and_independent_digest_checks_passed=True,
                   ancillaryRealCorpusAccepted=False, limits="Actual full named Units/Preview metadata banks and real BCrypt; fixture process memory/API reads only, no native/physical IO/GPU/live-startup or five-provider full-corpus claim.")
    (out / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": True, "runs": len(runs), "receipt": str(out / "receipt.json")}, indent=2))


def main():
    if "--owning-source-manifest" in sys.argv:
        return owning_main()
    parser = argparse.ArgumentParser()
    parser.add_argument("--dotnet-host", type=Path, required=True)
    parser.add_argument("--offline-config", type=Path, required=True)
    parser.add_argument("--nuget-packages", type=Path, required=True)
    parser.add_argument("--sdk-version", required=True)
    parser.add_argument("--runtime-version", required=True)
    for name in ["source", "stack", "baseline", "converted", "candidates", "mapping", "out"]:
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    source, stack, baseline, converted, candidates, mapping, out = (
        getattr(args, name).resolve() for name in ["source", "stack", "baseline", "converted", "candidates", "mapping", "out"])
    if Path(__file__).resolve() != source / "corpus_checks.py":
        raise RuntimeError("Execute the runner from the exact exported fixture source directory")
    index = baseline / "index.json"
    baseline_index = json.loads(index.read_text())
    if not baseline_index["complete"]:
        raise RuntimeError("Baseline capture is incomplete")
    if not mapping.is_file() or not converted.is_dir():
        raise RuntimeError("Complete final conversion map/art required")
    index_identity, mapping_identity = sha(index), sha(mapping)
    args.dotnet_host, args.offline_config, args.nuget_packages = (value.resolve() for value in
        [args.dotnet_host, args.offline_config, args.nuget_packages])
    if not args.dotnet_host.is_file() or not args.offline_config.is_file() or not args.nuget_packages.is_dir():
        raise RuntimeError("Explicit existing offline host/config/cache required")
    if any(len(value.split(".")) != 3 or not all(part.isdecimal() for part in value.split("."))
           for value in [args.sdk_version, args.runtime_version]):
        raise RuntimeError("Exact stable SDK/runtime versions required")
    if out.exists() or any(out == root or root in out.parents for root in [source, stack, baseline, converted, candidates]):
        raise RuntimeError("Fresh isolated fixture output outside frozen inputs required")
    out.mkdir(parents=True, exist_ok=False)
    (out / "global.json").write_text(json.dumps({"sdk": {"version": args.sdk_version,
        "rollForward": "disable", "allowPrerelease": False}}, indent=2) + "\n", encoding="utf-8")
    source_inputs = source_inventory(source)
    host_work = out / "host"
    capture = host_work / "compile-capture"
    capture.mkdir(parents=True, exist_ok=False)
    common = ["-p:ImportDirectoryBuildProps=false", "-p:ImportDirectoryBuildTargets=false",
              "-p:UseSharedCompilation=false", "-p:BuildInParallel=false", "-p:TreatWarningsAsErrors=true",
              "-p:NuGetAudit=false", "-p:RestoreFallbackFolders=", "-p:RestoreUseStaticGraphEvaluation=false",
              "-p:FixtureWork=" + host_work.as_posix(), "-p:ExistingFixtureSource=" + source.as_posix(),
              "-p:RuntimeFrameworkVersion=" + args.runtime_version, "-p:TargetLatestRuntimePatch=true"]
    restore = [str(args.dotnet_host), "restore", str(source / "Corpus.csproj"), "--disable-parallel", "--no-cache",
               "--configfile", str(args.offline_config), "--packages", str(args.nuget_packages), *common]
    compile = [str(args.dotnet_host), "build", str(source / "Corpus.csproj"), "-c", "Release", "--nologo", "-v", "q",
               "--no-restore", "--disable-build-servers", "-m:1", "-nr:false", *common,
               "-p:CustomAfterMicrosoftCSharpTargets=" + str(source / "CaptureFixtureCompilerInputs.targets"),
               "-p:ProvideCommandLineArgs=true", "-p:SkipCompilerExecution=false",
               "-p:FixtureCaptureRoot=" + capture.as_posix()]
    for command, log in [(restore, host_work / "restore.log"), (compile, out / "build.log")]:
        with log.open("wb") as output:
            result = subprocess.run(command, cwd=out, creationflags=subprocess.CREATE_NO_WINDOW,
                                    stdout=output, stderr=subprocess.STDOUT)
        result.stdout = log.read_text(encoding="utf-8", errors="replace")
        result.stderr = ""
        if result.returncode:
            raise RuntimeError(f"Offline fixture build exit {result.returncode}; see {log}")
    compiler_capture = {}
    for name in ["files.b64", "args.b64"]:
        sidecar = capture / name
        if not sidecar.is_file() or not 0 < sidecar.stat().st_size <= 2 * 1024 * 1024:
            raise RuntimeError("Actual bounded Csc source/argument capture required")
        compiler_capture[name] = {"path": str(sidecar), "sha256": sha(sidecar), "bytes": sidecar.stat().st_size}
    host = host_work / "bin/TroopDdsCorpus.dll"
    runs, reports, signatures, module_inputs = [], {}, {}, {}
    # No forced cache clearing or OS cache inspection. Each run is a fresh serial
    # process; the three repetitions merely request warmth from preceding reads.
    for sample in range(4):
        cache = "uncontrolled" if sample == 0 else "warm-requested"
        for provider in ["ByzantinePreview", "ByzantineUnits"]:
            originals = list(stack.rglob(provider + ".dll"))
            if len(originals) != 1:
                raise RuntimeError("Ambiguous frozen provider: " + provider)
            original = originals[0]
            candidate = candidates / provider / "candidate" / (provider + ".dll")
            for label, module, art in [("original", original, baseline / "art"), ("candidate", candidate, converted)]:
                module_identity = sha(module)
                module_key = provider, label
                if module_key in module_inputs and module_inputs[module_key] != (module, module_identity):
                    raise RuntimeError("Original/candidate module changed between serial samples")
                module_inputs[module_key] = module, module_identity
                work = out / f"sample-{sample}" / provider / label
                work.mkdir(parents=True, exist_ok=True)
                invoke([str(args.dotnet_host), str(host), str(module), str(work), str(stack), str(art)], work / "checks.log")
                report_path = work / "report.json"
                report = json.loads(report_path.read_text())
                if not report["passed"] or report["input_sha256"] != module_identity or sha(module) != module_identity:
                    raise RuntimeError("Corpus failed or provider identity changed: " + str(work))
                if not report["trace_observation_controls_passed"]:
                    raise RuntimeError("File/hash observation controls did not pass")
                native = report["native_boundary_snapshot"]
                if any(native[field] for field in ["Textures", "Materials", "Sprites", "Decodes", "Live"]):
                    raise RuntimeError("Metadata corpus crossed an art allocation/upload boundary")
                if report["host_platform"]["captured_platform_assemblies_loaded"]:
                    raise RuntimeError("Captured Mono corelib entered fixture host")
                if report["trace_totals"]["algorithms"] != ["ByzantineStartupHash.WindowsSha256"]:
                    raise RuntimeError("Actual BCrypt hashing was not the sole observed provider")
                required = 123 if provider == "ByzantinePreview" else 34
                if len(report["coverage"]) != required:
                    raise RuntimeError("Declared complete metadata bank count changed")
                signature = json.dumps(report["coverage"], sort_keys=True)
                if provider in signatures and signatures[provider] != signature:
                    raise RuntimeError("Original/candidate or repeated metadata coverage/count/alias identity differs")
                signatures[provider] = signature
                stable_trace = json.dumps({"totals": report["trace_totals"], "visits": report["file_hash_visits"]}, sort_keys=True)
                key = provider, label
                if key in reports and reports[key]["trace_signature"] != stable_trace:
                    raise RuntimeError("Repeated source read/hash accounting differs")
                reports[key] = {"trace_signature": stable_trace, "report": report}
                runs.append({"provider": provider, "outcome": label, "sample": sample, "cache_request": cache,
                             "passed": True, "target": original.relative_to(stack).as_posix(),
                             "input_sha256": module_identity, "report": report_path.relative_to(out).as_posix(),
                             "report_sha256": sha(report_path), "elapsed_us": report["elapsed_us"],
                             "coverage_banks": required, "trace_totals": report["trace_totals"], "memory": report["memory"]})
    # Bind every observed real asset after measurements. These independent reads
    # do not prewarm the first measurement. Full manifests/map are separately
    # bound to the committed conversion gate; no mutable live installation read.
    asset_inputs = {}
    for label, art in [("original", baseline / "art"), ("candidate", converted)]:
        paths = sorted({visit["path"] for (provider, outcome), record in reports.items() if outcome == label
                        for visit in record["report"]["file_hash_visits"] if not visit["path"].startswith("<")})
        asset_inputs[label] = {path: {"sha256": sha(art / path), "bytes": (art / path).stat().st_size} for path in paths}
        for (provider, outcome), record in reports.items():
            if outcome != label:
                continue
            for visit in record["report"]["file_hash_visits"]:
                if visit["path"].startswith("<"):
                    if "ByzantineStartupHash.FastHash::Create()" not in visit["entrypoint"]:
                        raise RuntimeError("An actual asset hash lost its path attribution")
                    continue
                identity = asset_inputs[label][visit["path"]]
                if visit["hash_calls"] and (visit["hashed_bytes"] != identity["bytes"] * visit["hash_calls"]
                                            or visit["digests"] != [identity["sha256"].upper()]):
                    raise RuntimeError("Observed real hash differs from full file length/independent digest")
    if sha(index) != index_identity or sha(mapping) != mapping_identity:
        raise RuntimeError("Frozen baseline index or final conversion map changed during the corpus run")
    if source_inventory(source) != source_inputs:
        raise RuntimeError("Exported fixture source inventory changed after build or during corpus execution")
    if any(sha(module) != identity for module, identity in module_inputs.values()):
        raise RuntimeError("Original/candidate module changed after its measured execution")
    frozen_art = {record["source"]: record for record in baseline_index["records"]
                  if record["copy"].startswith("art/")}
    for path, identity in asset_inputs["original"].items():
        frozen = frozen_art.get(path)
        if frozen is None or frozen["sha256"] != identity["sha256"] or frozen["bytes"] != identity["bytes"]:
            raise RuntimeError("Measured original asset differs from immutable baseline capture")
    summaries = []
    for provider in ["ByzantinePreview", "ByzantineUnits"]:
        medians = {label: statistics.median(run["elapsed_us"] for run in runs
                                           if run["provider"] == provider and run["outcome"] == label and run["sample"] > 0)
                   for label in ["original", "candidate"]}
        summaries.append({"provider": provider, "warm_requested_median_us": medians,
                          "original_over_candidate_time_ratio": medians["original"] / medians["candidate"]})
    receipt = {"schema": "troop_dds_metadata_corpus_checks/1", "passed": True, "runs": runs,
               "source_inputs": source_inputs,
               "host_dll_sha256": sha(host), "fixture_compiler_capture": compiler_capture, "baseline_index_sha256": index_identity, "mapping_sha256": mapping_identity,
               "asset_inputs": asset_inputs, "summary": summaries,
               "full_file_hash_length_and_independent_digest_checks_passed": True,
               "source_and_module_identities_stable": True,
               "declared_call_order": "Per fresh serial process: Preview real HopliteAppearanceArt.Load including outer inventory hash,14 ordered appearance preflights and112 internal banks; seven explicit root private Hoplite tracks; available actual Preview catalog entries with declared Lord/Border completeness flags. Units eight actual UnitCatalog.Variants in catalog order, then all other Cataphract and Vanguard manifest banks in ordinal path order. Only missing captured Preview catalog banks are explicitly skipped.",
               "flags_order": ["requireCompleteAlert", "requireCompleteRest", "requireCompleteDig", "requireCompleteLadder", "requireCompleteLord", "requireCompleteBorderHorse", "requireCompleteBorderRider"],
               "cache_policy": "One uncontrolled then three warm-requested repetitions; fresh processes, serial provider/original/candidate ordering; no OS cache eviction or assertion that requested warmth was achieved. Asset integrity binding reads run after all measurements.",
               "limits": "Managed .NET fixture with actual preserved provider bodies and real BCrypt hashing through named observation seams. Returned bytes are host API bytes, not physical disk IO. Memory is fixture process memory. No Unity/Mono engine, GPU pixels/upload, game, native hooks, observed startup subset or live startup-time claim."}
    (out / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": True, "runs": len(runs), "summary": summaries, "receipt": str(out / "receipt.json")}, indent=2))


if __name__ == "__main__":
    main()
