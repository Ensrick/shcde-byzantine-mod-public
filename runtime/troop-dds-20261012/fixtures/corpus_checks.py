"""Serial, declared metadata corpus measurement; no engine/game entry points."""
import argparse
import hashlib
import json
import statistics
import subprocess
from pathlib import Path


def sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for data in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(data)
    return digest.hexdigest()


def invoke(command, log):
    result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace")
    log.write_text(result.stdout + result.stderr, encoding="utf-8")
    if result.returncode:
        raise RuntimeError(f"Corpus exit {result.returncode}; see {log}")


def source_inventory(source):
    return {path.relative_to(source).as_posix(): sha(path) for path in sorted(source.rglob("*")) if path.is_file()}


def main():
    parser = argparse.ArgumentParser()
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
    out.mkdir(parents=True, exist_ok=True)
    source_inputs = source_inventory(source)
    host_work = out / "host"
    invoke(["dotnet", "build", str(source / "Corpus.csproj"), "-c", "Release", "--nologo",
            f"-p:FixtureWork={host_work}"], out / "build.log")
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
                invoke(["dotnet", str(host), str(module), str(work), str(stack), str(art)], work / "checks.log")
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
               "host_dll_sha256": sha(host), "baseline_index_sha256": index_identity, "mapping_sha256": mapping_identity,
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
