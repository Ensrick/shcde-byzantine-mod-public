"""Run actual transformed provider entry points using explicit managed boundaries."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

PROVIDERS = ["ByzantinePreview", "ByzantineUnits", "ByzantineBorderRiderActions",
             "ByzantineIconBearerController", "ByzantineTeamHeraldry"]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def invoke(command, log):
    with log.open("wb") as output:
        result = subprocess.run(command, creationflags=subprocess.CREATE_NO_WINDOW,
                                stdout=output, stderr=subprocess.STDOUT)
    result.stdout = log.read_text(encoding="utf-8", errors="replace")
    result.stderr = ""
    if result.returncode:
        raise RuntimeError(f"Fixture exit {result.returncode}; see {log}")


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
    parser = argparse.ArgumentParser(description="Actual owning-source branch; no IL graft or adapters")
    for name in ["source", "stack", "owning-source-manifest", "out"]:
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    source, stack, out = args.source.resolve(), args.stack.resolve(), args.out.resolve()
    if Path(__file__).resolve() != source / "entry_checks.py":
        raise RuntimeError("Execute the exact private fixture source runner.")
    data, identities, existing, fixture_inputs = load(args.owning_source_manifest, stack, source)
    if any(out == root or root in out.parents for root in [source, stack]):
        raise RuntimeError("Isolated output must be outside frozen source/dependency roots.")
    out.mkdir(parents=True, exist_ok=True)
    sources = source_inventory(source)
    work = out / "host"
    invoke(["dotnet", "build", str(source / "Fixtures.csproj"), "-c", "Release", "--nologo",
            f"-p:FixtureWork={work.as_posix()}", f"-p:ExistingFixtureSource={existing}",
            *helper.compile_capture_properties(source, work)], out / "build.log")
    compiled = helper.read_compile_capture(source, work, data, "entrypoints")
    host = work / "bin/TroopDdsFixtures.dll"
    runs = []
    for row in data["providers"]:
        for label, key, role in [("original-red", "original", "owning-source-original"),
                                 ("candidate-green", "candidate", "owning-source-candidate")]:
            module = Path(row[key]["path"])
            run = out / row["provider"] / label
            run.mkdir(parents=True, exist_ok=True)
            invoke(["dotnet", str(host), str(module), str(run), str(stack), role], run / "checks.log")
            report = helper.read_json_path(run / "report.json")
            if (not report["passed"] or report["provider"] != row["provider"] or report["inputKind"] != role or
                    report["expectedRed"] != (key == "original") or
                    report["inputSha256"].lower() != row[key]["sha256"]):
                raise RuntimeError("Actual owning-source entry outcome/identity mismatch.")
            if report["fixtureHostPlatform"]["CapturedPlatformAssembliesLoaded"] or any(report[k] for k in
                    ["loaderBodyReplacedByFixture", "parserBodyReplacedByFixture", "getterBodyReplacedByFixture", "previewReleaseBodyReplacedByFixture"]):
                raise RuntimeError("Entry fixture crossed its declared boundary.")
            runs.append({"provider": row["provider"], "outcome": label, "input": row[key], "target": "BepInEx/plugins/" + row["provider"] + "/" + row["provider"] + ".dll",
                         "input_sha256": row[key]["sha256"], "expected_red": key == "original",
                         "final_live_owned_stub_resources": report["finalBoundarySnapshot"]["Live"],
                         "duplicate_destroy_requests": report["duplicateDestroyRequests"],
                         "report": (run / "report.json").relative_to(out).as_posix(), "report_sha256": sha(run / "report.json"),
                         "checks": len(report["checks"]), "passed": True})
        if row["provider"] == "ByzantineBorderRiderActions":
            run = out / row["provider"] / "material-order-original-red"
            run.mkdir(parents=True, exist_ok=True)
            invoke(["dotnet", str(host), row["original"]["path"], str(run), str(stack),
                    "owning-source-material-red"], run / "checks.log")
            report = helper.read_json_path(run / "report.json")
            if (not report["passed"] or report["provider"] != row["provider"] or report["inputKind"] != "owning-source-material-red" or not report["materialGapRed"] or not report["expectedRed"] or
                    report["finalBoundarySnapshot"]["Live"] != 1 or
                    report["inputSha256"].lower() != row["original"]["sha256"]):
                raise RuntimeError("Installed3f material ownership RED did not reproduce.")
            runs.append({"provider": row["provider"], "outcome": "material-order-original-red",
                         "target": "BepInEx/plugins/" + row["provider"] + "/" + row["provider"] + ".dll",
                         "input_sha256": row["original"]["sha256"], "expected_red": True,
                         "final_live_owned_stub_resources": report["finalBoundarySnapshot"]["Live"],
                         "duplicate_destroy_requests": report["duplicateDestroyRequests"],
                         "report": (run / "report.json").relative_to(out).as_posix(), "report_sha256": sha(run / "report.json"),
                         "checks": len(report["checks"]), "passed": True})
    if source_inventory(source) != sources:
        raise RuntimeError("Exact private fixture sources changed.")
    unchanged(identities)
    receipt = new_receipt(data, runs, fixture_inputs, sources)
    receipt.update(schema="troop_dds_owning_source_entrypoint_checks/1", passed=True,
                   fixture_compiler_inputs=compiled, host_dll_sha256=sha(host), boundary="Actual owning input IL with declared fixture type-reference retargets only; no provider token-preservation or native acceptance.")
    (out / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": True, "providers": 5, "receipt": str(out / "receipt.json")}, indent=2))


def main():
    if "--owning-source-manifest" in sys.argv:
        return owning_main()
    parser = argparse.ArgumentParser()
    parser.add_argument("--dotnet-host", type=Path, required=True)
    parser.add_argument("--offline-config", type=Path, required=True)
    parser.add_argument("--nuget-packages", type=Path, required=True)
    parser.add_argument("--sdk-version", required=True)
    parser.add_argument("--runtime-version", required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--stack", type=Path, required=True)
    parser.add_argument("--candidates", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    source, stack, candidates, out = (value.resolve() for value in
                                    [args.source, args.stack, args.candidates, args.out])
    if Path(__file__).resolve() != source / "entry_checks.py":
        raise RuntimeError("Execute the runner from the exact exported fixture source directory")
    args.dotnet_host, args.offline_config, args.nuget_packages = (value.resolve() for value in
        [args.dotnet_host, args.offline_config, args.nuget_packages])
    if not args.dotnet_host.is_file() or not args.offline_config.is_file() or not args.nuget_packages.is_dir():
        raise RuntimeError("Explicit existing offline host/config/cache required")
    if any(len(value.split(".")) != 3 or not all(part.isdecimal() for part in value.split("."))
           for value in [args.sdk_version, args.runtime_version]):
        raise RuntimeError("Exact stable SDK/runtime versions required")
    if out.exists() or any(out == root or root in out.parents for root in [source, stack, candidates]):
        raise RuntimeError("Fresh isolated fixture output outside frozen inputs required")
    out.mkdir(parents=True, exist_ok=False)
    (out / "global.json").write_text(json.dumps({"sdk": {"version": args.sdk_version,
        "rollForward": "disable", "allowPrerelease": False}}, indent=2) + "\n", encoding="utf-8")
    source_inputs = source_inventory(source)
    build = out / "host"
    capture = build / "compile-capture"
    capture.mkdir(parents=True, exist_ok=False)
    common = ["-p:ImportDirectoryBuildProps=false", "-p:ImportDirectoryBuildTargets=false",
              "-p:UseSharedCompilation=false", "-p:BuildInParallel=false", "-p:TreatWarningsAsErrors=true",
              "-p:NuGetAudit=false", "-p:RestoreFallbackFolders=", "-p:RestoreUseStaticGraphEvaluation=false",
              "-p:FixtureWork=" + build.as_posix(), "-p:ExistingFixtureSource=" + source.as_posix(),
              "-p:RuntimeFrameworkVersion=" + args.runtime_version, "-p:TargetLatestRuntimePatch=true"]
    restore = [str(args.dotnet_host), "restore", str(source / "Fixtures.csproj"), "--disable-parallel", "--no-cache",
               "--configfile", str(args.offline_config), "--packages", str(args.nuget_packages), *common]
    compile = [str(args.dotnet_host), "build", str(source / "Fixtures.csproj"), "-c", "Release", "--nologo", "-v", "q",
               "--no-restore", "--disable-build-servers", "-m:1", "-nr:false", *common,
               "-p:CustomAfterMicrosoftCSharpTargets=" + str(source / "CaptureFixtureCompilerInputs.targets"),
               "-p:ProvideCommandLineArgs=true", "-p:SkipCompilerExecution=false",
               "-p:FixtureCaptureRoot=" + capture.as_posix()]
    for command, log in [(restore, build / "restore.log"), (compile, out / "build.log")]:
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
    host = build / "bin/TroopDdsFixtures.dll"
    runs, module_inputs = [], {}
    for provider in PROVIDERS:
        originals = list(stack.rglob(provider + ".dll"))
        if len(originals) != 1:
            raise RuntimeError(f"Expected exactly one frozen {provider}; found {len(originals)}")
        original = originals[0]
        candidate = candidates / provider / "candidate" / (provider + ".dll")
        for label, module, expected_red in [("original-red", original, True),
                                             ("candidate-green", candidate, False)]:
            module_identity = sha(module)
            module_inputs[module] = module_identity
            work = out / provider / label
            work.mkdir(parents=True, exist_ok=True)
            invoke([str(args.dotnet_host), str(host), str(module), str(work), str(stack)], work / "checks.log")
            report = json.loads((work / "report.json").read_text())
            if (not report["passed"] or report["expectedRed"] != expected_red
                    or report["inputSha256"].lower() != module_identity or sha(module) != module_identity):
                raise RuntimeError(f"Fixture outcome/source identity mismatch: {work}")
            if report["fixtureHostPlatform"]["CapturedPlatformAssembliesLoaded"]:
                raise RuntimeError("Captured Mono BCL entered the declared .NET fixture boundary")
            for key in ["loaderBodyReplacedByFixture", "parserBodyReplacedByFixture", "getterBodyReplacedByFixture", "previewReleaseBodyReplacedByFixture"]:
                if report[key]:
                    raise RuntimeError(f"Unexpected production body replacement: {key}")
            runs.append({"provider": provider, "outcome": label, "passed": True, "expected_red": expected_red,
                         "target": str(original.relative_to(stack)).replace("\\", "/"),
                         "candidate_target": str(candidate.relative_to(candidates)).replace("\\", "/"),
                         "report": str((work / "report.json").relative_to(out)).replace("\\", "/"), "checks": len(report["checks"]),
                         "input_sha256": module_identity, "report_sha256": sha(work / "report.json"),
                         "final_live_owned_stub_resources": report["finalBoundarySnapshot"]["Live"],
                         "duplicate_destroy_requests": report["duplicateDestroyRequests"]})
        if provider == "ByzantineBorderRiderActions":
            module_identity = sha(original)
            if module_inputs[original] != module_identity:
                raise RuntimeError("Original Border module changed before material-order control")
            work = out / provider / "material-order-original-red"
            work.mkdir(parents=True, exist_ok=True)
            invoke([str(args.dotnet_host), str(host), str(original), str(work), str(stack), "material-red"], work / "checks.log")
            report = json.loads((work / "report.json").read_text())
            if (not report["passed"] or not report["materialGapRed"] or not report["expectedRed"]
                    or report["finalBoundarySnapshot"]["Live"] != 1 or report["inputSha256"].lower() != module_identity
                    or sha(original) != module_identity):
                raise RuntimeError("Original Border material ownership regression witness changed")
            runs.append({"provider": provider, "outcome": "material-order-original-red", "passed": True,
                         "target": str(original.relative_to(stack)).replace("\\", "/"),
                         "expected_red": True, "checks": len(report["checks"]), "input_sha256": module_identity,
                         "report": str((work / "report.json").relative_to(out)).replace("\\", "/"),
                         "report_sha256": sha(work / "report.json"), "final_live_owned_stub_resources": 1,
                         "duplicate_destroy_requests": report["duplicateDestroyRequests"]})
    if source_inventory(source) != source_inputs:
        raise RuntimeError("Exported fixture source inventory changed after build or during execution")
    if any(sha(module) != identity for module, identity in module_inputs.items()):
        raise RuntimeError("Original/candidate module changed after its fixture execution")
    receipt = {"schema": "troop_dds_actual_entrypoint_checks/1", "passed": True, "runs": runs,
               "source_inputs": source_inputs, "source_and_module_identities_stable": True,
               "host_dll_sha256": sha(host), "fixture_compiler_capture": compiler_capture,
               "boundary": "Actual input IL bodies with only explicit Unity art/SE upload/Heraldry type-reference retargets; platform framework resolution is the .NET host inventory, never captured Mono corelib.",
               "limits": "Synthetic DDS and frame-table/registry corpus; real conversion map and native GPU/Pfim/Mono/game/startup/visual acceptance remain separate gates. Native hooks and forwarding are not invoked."}
    (out / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": True, "green_checks": sum(run["checks"] for run in runs if run["outcome"] == "candidate-green"),
                      "providers": len(PROVIDERS), "receipt": str(out / "receipt.json")}, indent=2))


if __name__ == "__main__":
    main()
