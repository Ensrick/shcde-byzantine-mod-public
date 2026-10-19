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


def invoke(command, log, *, cwd=None, failure_label="Corpus"):
    with log.open("wb") as output:
        result = subprocess.run(command, cwd=cwd, creationflags=subprocess.CREATE_NO_WINDOW,
                                stdout=output, stderr=subprocess.STDOUT)
    result.stdout = log.read_text(encoding="utf-8", errors="replace")
    result.stderr = ""
    if result.returncode:
        raise RuntimeError(f"{failure_label} exit {result.returncode}; see {log}")


def source_inventory(source):
    return {path.relative_to(source).as_posix(): sha(path) for path in sorted(source.rglob("*")) if path.is_file()}


def input_helper():
    import importlib.util
    helper_path = Path(__file__).resolve().with_name("owning_source_inputs.py")
    spec = importlib.util.spec_from_file_location("_exact_owning_source_inputs", helper_path)
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    return helper


def source_corpus_asset_path(root, name):
    from pathlib import PurePosixPath
    if (type(name) is not str or not name or "\\" in name or ":" in name
            or any(p in ("", ".", "..") for p in name.split("/"))
            or PurePosixPath(name).is_absolute() or PurePosixPath(name).as_posix() != name):
        raise RuntimeError("Noncanonical corpus asset path.")
    path = root / name
    if not path.resolve().is_relative_to(root.resolve()) or not path.is_file():
        raise RuntimeError("Corpus asset escapes the accepted root or is not a file.")
    return path


def source_corpus_asset_authority(mapping, index):
    """Derive /2 identities from the bound accepted map and immutable art index."""
    import re
    from pathlib import PurePosixPath
    if mapping.get("schema") != "troop_dds_conversion/1" or mapping.get("complete") is not True:
        raise RuntimeError("Accepted complete DDS conversion mapping required.")
    if index.get("schema") != "troop_dds_baseline/1" or index.get("complete") is not True:
        raise RuntimeError("Authenticated complete historical art index required.")
    frozen = {r["source"]: r for r in index["records"] if r["copy"].startswith("art/")}
    authority, folded = {}, set()
    def add(name, digest, length, kind):
        if (type(name) is not str or not name or "\\" in name or ":" in name
                or any(p in ("", ".", "..") for p in name.split("/"))
                or PurePosixPath(name).is_absolute() or PurePosixPath(name).as_posix() != name
                or name.casefold() in folded or type(digest) is not str
                or not re.fullmatch("[0-9a-fA-F]{64}", digest)
                or (length is not None and (type(length) is not int or length < 0))):
            raise RuntimeError("Ambiguous or malformed accepted corpus asset identity.")
        folded.add(name.casefold()); authority[name] = {"sha256": digest.lower(), "bytes": length, "kind": kind}
    for row in mapping["files"]:
        dds = row["dds"]; header, payload = dds["headerBytes"], dds["payloadBytes"]
        if (not row["target"].endswith(".dds") or type(header) is not int or header not in (128, 148)
                or type(payload) is not int or payload <= 0
                or ("payloadBytes" in row and row["payloadBytes"] != payload)):
            raise RuntimeError("Accepted DDS payload length identity differs.")
        add(row["target"], row["newSHA256"], header + payload, "converted-dds")
    for row in mapping["metadata"]:
        add(row["target"], row["newSHA256"], None, "regenerated-metadata")
    for name, digest in mapping["preserved"].items():
        original = frozen.get(name)
        if original is None or original["sha256"].lower() != digest.lower():
            raise RuntimeError("Preserved corpus metadata lacks its historical identity.")
        add(name, digest, original["bytes"], "preserved")
    return authority


def owning_main():
    helper = input_helper()
    load = helper.load
    unchanged = helper.unchanged
    new_receipt = helper.new_receipt
    read_ref = helper.read_ref
    parser = argparse.ArgumentParser(description="Actual owning-source complete Units/Preview metadata corpus")
    for name in ["source", "stack", "baseline", "converted", "owning-source-manifest", "mapping", "out"]:
        parser.add_argument("--" + name, type=Path, required=True)
    helper.add_offline_arguments(parser)
    args = parser.parse_args()
    helper.validate_offline_arguments(args)
    source, stack, baseline, converted, mapping, out = (getattr(args, n).resolve() for n in
        ["source", "stack", "baseline", "converted", "mapping", "out"])
    if Path(__file__).resolve() != source / "corpus_checks.py":
        raise RuntimeError("Execute the exact private fixture source runner.")
    data, identities, existing, fixture_inputs = load(args.owning_source_manifest, stack, source)
    successor = data["schema"] == "current5_owning_source_qa_inputs/2"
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
    authority = source_corpus_asset_authority(final_map, index) if successor else None
    if set(corpus["banks"]) != {"ByzantinePreview", "ByzantineUnits"}:
        raise RuntimeError("This metadata corpus covers exactly Units and Preview; other three providers require separate real-cohort evidence.")
    if successor and any(len(corpus["banks"][p]) != count or len(set(corpus["banks"][p])) != count
            for p, count in [("ByzantinePreview", 123), ("ByzantineUnits", 34)]):
        raise RuntimeError("Complete named DDS bank declarations require Preview123 and Units34.")
    identities[str(baseline / "index.json")] = sha(baseline / "index.json"); identities[str(mapping)] = sha(mapping)
    if any(out == root or root in out.parents for root in [source, stack, baseline, converted]):
        raise RuntimeError("Corpus output must be outside all frozen source/dependency/art roots.")
    helper.prepare_offline_output(args, out)
    sources = source_inventory(source); work = out / "host"
    helper.build_offline_host(args, source, existing, work, out, "Corpus.csproj", invoke)
    compiled = helper.read_compile_capture(source, work, data, "corpus")
    host = work / "bin/TroopDdsCorpus.dll"; runs = []; reports = {}; signatures = {}
    host_sha = sha(host); identities[str(host)] = host_sha
    host_binary = {"source": host.relative_to(out).as_posix(), "sha256": host_sha, "bytes": host.stat().st_size}
    rows = {r["provider"]: r for r in data["providers"]}
    for sample in range(4):
        for provider in ["ByzantinePreview", "ByzantineUnits"]:
            row = rows[provider]
            modules = ([("current-dds", "currentDds", converted), ("candidate-dds", "candidateDds", converted)]
                       if successor else [("original", "original", baseline / "art"), ("candidate", "candidate", converted)])
            for label, key, art in modules:
                run = out / f"sample-{sample}" / provider / label; run.mkdir(parents=True, exist_ok=True)
                role = ("owning-source-current-dds" if key == "currentDds" else "owning-source-candidate-dds") if successor else "owning-source"
                invoke([str(args.dotnet_host), str(host), row[key]["path"], str(run), str(stack), str(art), role], run / "checks.log")
                report = helper.read_json_path(run / "report.json")
                if not report["passed"] or report["provider"] != provider or report["inputKind"] != "actual-owning-source" or report["input_sha256"] != row[key]["sha256"]:
                    raise RuntimeError("Actual source corpus outcome/identity mismatch.")
                if successor and (report.get("schema") != "troop_dds_owning_source_metadata_corpus_run/1"
                        or report.get("moduleRole") != key):
                    raise RuntimeError("Detailed DDS corpus schema/module role differs.")
                rewritten_fixture = None
                if successor:
                    fixture_path = run / "NONDEPLOYABLE-CORPUS.dll"
                    rewritten_fixture = {"source": fixture_path.relative_to(out).as_posix(),
                                         "sha256": sha(fixture_path), "bytes": fixture_path.stat().st_size}
                    if report.get("host_sha256") != host_sha or report.get("fixture_sha256") != rewritten_fixture["sha256"]:
                        raise RuntimeError("Corpus host/rewritten-copy identities differ from their distinct physical binaries.")
                    identities[str(fixture_path)] = rewritten_fixture["sha256"]
                    owner_boundary = ({"kind": "relocated-corpus-generated-owner-root-only",
                        "method": "System.String ByzantineTroopDds.TrustedPageIndexData::OwnerRoot()",
                        "original": "dirname(executing assembly.Location)",
                        "replacement": str((art / "BepInEx" / "plugins" / provider).resolve()),
                        "productionRowsLookupDimensionsAndCctorUnchanged": True,
                        "productionArtCopiedOrModified": False}
                        if provider == "ByzantinePreview" and key == "candidateDds" else None)
                    if report.get("trusted_owner_root_boundary") != owner_boundary:
                        raise RuntimeError("Corpus generated owner-root boundary differs from the explicit DDS role and accepted root.")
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
                if successor and ([v.get("order") for v in banks] != list(range(len(banks)))
                        or any(v.get("provider") != provider for v in banks)):
                    raise RuntimeError("DDS named-bank provider/order differs.")
                signature = json.dumps(banks, sort_keys=True)
                if provider in signatures and signatures[provider] != signature:
                    raise RuntimeError("Original/new/repeated bank, frame, flag or alias coverage differs.")
                signatures[provider] = signature
                trace = json.dumps({"totals": report["trace_totals"], "visits": report["file_hash_visits"]}, sort_keys=True)
                k = provider, label
                if k in reports and reports[k]["trace"] != trace:
                    raise RuntimeError("Repeated file/hash accounting differs.")
                reports[k] = {"trace": trace, "report": report}
                run_record = {"provider": provider, "outcome": label, "sample": sample,
                             "cache_request": "uncontrolled" if sample == 0 else "warm-requested",
                             "input": row[key], "target": "BepInEx/plugins/" + provider + "/" + provider + ".dll",
                             "input_sha256": row[key]["sha256"], "passed": True, "trace_totals": report["trace_totals"],
                             "report": (run / "report.json").relative_to(out).as_posix(), "report_sha256": sha(run / "report.json"),
                              "coverage_banks": len(banks), "elapsed_us": report["elapsed_us"], "memory": report["memory"]}
                if successor:
                    run_record.update(moduleRole=key, report_bytes=(run / "report.json").stat().st_size,
                                      dependencyRoot=str(stack), dependencyContextSHA256=data["dependencyContextSHA256"],
                                      runtimeTimeCapabilityAccepted=False, rewrittenFixture=rewritten_fixture,
                                      trustedOwnerRootBoundary=report["trusted_owner_root_boundary"])
                runs.append(run_record)
    # Preserve post-measurement independent full-file digest binding, never prewarm sample0.
    assets = {}; frozen = {r["source"]: r for r in index["records"] if r["copy"].startswith("art/")}
    asset_roots = ([("current-dds", converted), ("candidate-dds", converted)] if successor
                   else [("original", baseline / "art"), ("candidate", converted)])
    for label, art in asset_roots:
        paths = sorted({v["path"] for (provider, outcome), record in reports.items() if outcome == label
                        for v in record["report"]["file_hash_visits"] if not v["path"].startswith("<")})
        if successor:
            if not any(name.endswith(".dds") for name in paths):
                raise RuntimeError("Each DDS corpus role must visit accepted DDS assets.")
            assets[label] = {}
            for name in paths:
                path = source_corpus_asset_path(art, name)
                actual = {"sha256": sha(path), "bytes": path.stat().st_size}
                accepted = authority.get(name)
                if (accepted is None or accepted["sha256"] != actual["sha256"]
                        or (accepted["bytes"] is not None and accepted["bytes"] != actual["bytes"])
                        or (name.endswith(".dds") and accepted["kind"] != "converted-dds")):
                    raise RuntimeError("Visited DDS/metadata differs from accepted conversion authority.")
                assets[label][name] = actual
                identities[str(path)] = actual["sha256"]
        else:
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
    if successor:
        read_ref(corpus["baselineIndex"], helper.JSON_BYTE_CAP); read_ref(corpus["mapping"], helper.JSON_BYTE_CAP)
        if len(runs) != 16:
            raise RuntimeError("Exactly sixteen current/candidate DDS corpus runs required.")
    summary = []
    for provider in ["ByzantinePreview", "ByzantineUnits"]:
        labels = ["current-dds", "candidate-dds"] if successor else ["original", "candidate"]
        medians = {label: statistics.median(r["elapsed_us"] for r in runs if r["provider"] == provider and r["outcome"] == label and r["sample"] > 0) for label in labels}
        ratio = "currentDDS_over_candidateDDS" if successor else "original_over_candidate_time_ratio"
        summary.append({"provider": provider, "warm_requested_median_us": medians, ratio: medians[labels[0]] / medians[labels[1]]})
    receipt = new_receipt(data, runs, fixture_inputs, sources)
    receipt.update(schema=("troop_dds_owning_source_metadata_corpus_checks/2" if successor else "troop_dds_owning_source_metadata_corpus_checks/1"), passed=True,
                   host_dll_sha256=sha(host), fixture_compiler_inputs=compiled, asset_inputs=assets, summary=summary,
                   baseline_index_sha256=corpus["baselineIndex"]["sha256"], mapping_sha256=corpus["mapping"]["sha256"],
                   full_file_hash_length_and_independent_digest_checks_passed=True,
                   ancillaryRealCorpusAccepted=False, limits="Actual full named Units/Preview metadata banks and real BCrypt; fixture process memory/API reads only, no native/physical IO/GPU/live-startup or five-provider full-corpus claim.")
    if successor:
        receipt.update(hostBinary=host_binary, convertedRoot=str(converted), corpusBinding=corpus, dependencyRoot=str(stack),
                       dependencyContextSHA256=data["dependencyContextSHA256"], runtimeTimeCapabilityAccepted=False)
    (out / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": True, "runs": len(runs), "receipt": str(out / "receipt.json")}, indent=2))


def main():
    if "--owning-source-manifest" in sys.argv:
        return owning_main()
    helper = input_helper()
    parser = argparse.ArgumentParser()
    helper.add_offline_arguments(parser)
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
    helper.validate_offline_arguments(args)
    if out.exists() or any(out == root or root in out.parents for root in [source, stack, baseline, converted, candidates]):
        raise RuntimeError("Fresh isolated fixture output outside frozen inputs required")
    helper.prepare_offline_output(args, out)
    source_inputs = source_inventory(source)
    host_work = out / "host"
    capture = helper.build_offline_host(args, source, source, host_work, out, "Corpus.csproj", invoke)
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
