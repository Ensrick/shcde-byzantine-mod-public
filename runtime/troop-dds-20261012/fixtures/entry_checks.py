"""Run actual transformed provider entry points using explicit managed boundaries."""
import argparse
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
from pathlib import Path

PROVIDERS = ["ByzantinePreview", "ByzantineUnits", "ByzantineBorderRiderActions",
             "ByzantineIconBearerController", "ByzantineTeamHeraldry"]
PREVIEW_CONTRACT_ENV = "PREVIEW_TRUSTED_PAGE_CONTRACT"
PREVIEW_CONTRACT_SHA256 = "a9faac75f7bcd9c5c90c58708043ad4ef9d25e016e3e6e84b14db661dd323a57"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def invoke(command, log, *, cwd=None, failure_label="Fixture", env=None):
    with log.open("wb") as output:
        result = subprocess.run(command, cwd=cwd, env=env, creationflags=subprocess.CREATE_NO_WINDOW,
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


def add_entry_arguments(parser):
    # Keep the raw spelling until canonical/ordinary path validation below.
    parser.add_argument("--preview-trusted-page-contract")


def environment_sha(environment):
    return hashlib.sha256(json.dumps(sorted(environment.items()), ensure_ascii=False,
        separators=(",", ":")).encode("utf-8")).hexdigest()


def ordinary_contract_path(raw):
    if (not isinstance(raw, str) or not raw or raw.startswith(("\\\\", "//")) or
            any(part in ["", ".", ".."] for part in raw.replace("\\", "/").split("/"))):
        raise RuntimeError("Explicit canonical ordinary contract path required.")
    path = Path(raw)
    if not path.is_absolute():
        raise RuntimeError("Explicit absolute contract path required.")
    try:
        resolved = path.resolve(strict=True)
        if os.path.normcase(str(path)) != os.path.normcase(str(resolved)):
            raise RuntimeError("Contract aliases are not canonical input paths.")
        for component in [path, *path.parents]:
            details = component.lstat()
            if (stat.S_ISLNK(details.st_mode) or
                    getattr(details, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 1024)):
                raise RuntimeError("Contract reparse/symlink paths are not ordinary inputs.")
        if not stat.S_ISREG(path.lstat().st_mode):
            raise RuntimeError("Contract must be an ordinary file.")
    except OSError as error:
        raise RuntimeError("Explicit existing ordinary contract file required.") from error
    return resolved


def contract_identity(raw, expected_sha256, expected_bytes=None):
    path = ordinary_contract_path(raw)
    length = path.stat().st_size
    if not 0 < length <= 8 * 1024 * 1024 or (expected_bytes is not None and length != expected_bytes):
        raise RuntimeError("Contract length differs or exceeds the 8MiB bound.")
    with path.open("rb") as stream:
        content = stream.read(length + 1)
    if len(content) != length or hashlib.sha256(content).hexdigest() != expected_sha256:
        raise RuntimeError("Contract differs from its exact accepted hash/length.")
    return {"path": str(path), "sha256": expected_sha256, "bytes": length}


def prepare_entry_environment(args, source, helper, data=None):
    required = data is not None and data.get("schema") == "current5_owning_source_qa_inputs/2"
    raw = args.preview_trusted_page_contract
    if required and raw is None:
        raise RuntimeError("Current owning entry QA requires --preview-trusted-page-contract before any process.")
    environment = dict(os.environ)
    contract = None
    source_pins = {str(Path(__file__).resolve()): sha(Path(__file__).resolve())}
    recipe = None
    if raw is not None:
        entry_source = source / "EntryHost.cs"
        if not entry_source.is_file() or not 0 < entry_source.stat().st_size <= 1024 * 1024:
            raise RuntimeError("Exact bounded EntryHost.cs source required for explicit contract forwarding.")
        source_pins[str(entry_source)] = sha(entry_source)
        host_source = entry_source.read_text(encoding="utf-8-sig")
        accepted = re.findall(r'check\(Hash\(contractPath\)\.Equals\("([a-f0-9]{64})",StringComparison.OrdinalIgnoreCase\)', host_source)
        if accepted != [PREVIEW_CONTRACT_SHA256] or PREVIEW_CONTRACT_ENV not in host_source:
            raise RuntimeError("EntryHost trusted-contract authority differs from the accepted production pin.")
        descriptor = None
        if data is not None:
            descriptor = data.get("corpus", {}).get("mapping")
            if (not isinstance(descriptor, dict) or set(descriptor) != {"path", "source", "sha256", "bytes"} or
                    descriptor["sha256"] != PREVIEW_CONTRACT_SHA256 or
                    type(descriptor["bytes"]) is not int or not 0 < descriptor["bytes"] <= 8 * 1024 * 1024):
                raise RuntimeError("Exact accepted owning corpus.mapping contract descriptor required.")
            logical = descriptor["source"]
            if (not isinstance(logical, str) or not logical or "\\" in logical or ":" in logical or
                    any(part in ["", ".", ".."] for part in logical.split("/"))):
                raise RuntimeError("Canonical logical contract source required.")
            if ordinary_contract_path(raw) != ordinary_contract_path(descriptor["path"]):
                raise RuntimeError("Explicit contract path differs from owning corpus.mapping.")
            compiler = helper.read_json_ref(data["compilerBuilds"])
            if compiler.get("assetContractSHA256") != PREVIEW_CONTRACT_SHA256:
                raise RuntimeError("Compiler receipt asset contract differs from the accepted entry contract.")
            recipe = {"mapping": descriptor, "compilerBuilds": data["compilerBuilds"]}
        contract = contract_identity(raw, PREVIEW_CONTRACT_SHA256,
            descriptor["bytes"] if descriptor is not None else None)
    inherited_contract = False
    for name, value in list(environment.items()):
        if not name.upper().startswith("PREVIEW_"):
            continue
        if name.upper() != PREVIEW_CONTRACT_ENV or contract is None or value != contract["path"]:
            raise RuntimeError("Conflicting inherited PREVIEW_* override; use only the explicit accepted entry contract.")
        inherited_contract = True
        del environment[name]
    inherited_sha = environment_sha(dict(os.environ))
    if contract is not None:
        environment[PREVIEW_CONTRACT_ENV] = contract["path"]
    return {"environment": environment, "environmentSHA256": environment_sha(environment),
        "inheritedEnvironmentSHA256": inherited_sha, "sourcePins": source_pins,
        "contract": contract, "recipe": recipe, "owningInputSchema": data.get("schema") if data else None,
        "requiredByCurrentOwningInput": required, "inheritedMatchingContractPresent": inherited_contract}


def checked_entry_environment(binding):
    if environment_sha(binding["environment"]) != binding["environmentSHA256"]:
        raise RuntimeError("Explicit entry environment changed before launch.")
    if environment_sha(dict(os.environ)) != binding["inheritedEnvironmentSHA256"]:
        raise RuntimeError("Inherited environment changed during entry QA.")
    if any(sha(Path(path)) != expected for path, expected in binding["sourcePins"].items()):
        raise RuntimeError("Entry environment source authority changed during entry QA.")
    contract = binding["contract"]
    if contract is not None:
        if contract_identity(contract["path"], contract["sha256"], contract["bytes"]) != contract:
            raise RuntimeError("Entry contract changed during entry QA.")
    return dict(binding["environment"])


def entry_environment_receipt(binding):
    checked_entry_environment(binding)
    return {"schema": "entry_runtime_environment_inputs/1", "contract": binding["contract"],
        "recipe": binding["recipe"], "sourcePins": binding["sourcePins"],
        "owningInputSchema": binding["owningInputSchema"],
        "requiredByCurrentOwningInput": binding["requiredByCurrentOwningInput"],
        "environmentSHA256": binding["environmentSHA256"],
        "inheritedEnvironmentSHA256": binding["inheritedEnvironmentSHA256"],
        "inheritedMatchingContractPresent": binding["inheritedMatchingContractPresent"],
        "environmentOverrideNames": [PREVIEW_CONTRACT_ENV] if binding["contract"] else [],
        "explicitEnvironmentAndNamedInputsStable": True,
        "environmentValuesRecorded": False, "processEnvironmentMutated": False}


def owning_main():
    helper = input_helper()
    load = helper.load
    unchanged = helper.unchanged
    new_receipt = helper.new_receipt
    parser = argparse.ArgumentParser(description="Actual owning-source branch; no IL graft or adapters")
    for name in ["source", "stack", "owning-source-manifest", "out"]:
        parser.add_argument("--" + name, type=Path, required=True)
    helper.add_offline_arguments(parser)
    add_entry_arguments(parser)
    args = parser.parse_args()
    helper.validate_offline_arguments(args)
    source, stack, out = args.source.resolve(), args.stack.resolve(), args.out.resolve()
    if Path(__file__).resolve() != source / "entry_checks.py":
        raise RuntimeError("Execute the exact private fixture source runner.")
    data, identities, existing, fixture_inputs = load(args.owning_source_manifest, stack, source)
    entry_inputs = prepare_entry_environment(args, source, helper, data)
    if any(out == root or root in out.parents for root in [source, stack]):
        raise RuntimeError("Isolated output must be outside frozen source/dependency roots.")
    helper.prepare_offline_output(args, out)
    sources = source_inventory(source)
    work = out / "host"
    helper.build_offline_host(args, source, existing, work, out, "Fixtures.csproj", invoke)
    compiled = helper.read_compile_capture(source, work, data, "entrypoints")
    host = work / "bin/TroopDdsFixtures.dll"
    runs = []
    roles2 = data["schema"] == "current5_owning_source_qa_inputs/2"
    vector = ([("historical-png-red", "historicalPng", "owning-source-historical-png"),
               ("current-dds-green", "currentDds", "owning-source-current-dds"),
               ("candidate-dds-green", "candidateDds", "owning-source-candidate-dds")] if roles2 else
              [("original-red", "original", "owning-source-original"),
               ("candidate-green", "candidate", "owning-source-candidate")])
    for row in data["providers"]:
        for label, key, role in vector:
            expected_red = key in ("original", "historicalPng")
            module = Path(row[key]["path"])
            run = out / row["provider"] / label
            run.mkdir(parents=True, exist_ok=True)
            invoke([str(args.dotnet_host), str(host), str(module), str(run), str(stack), role], run / "checks.log", env=checked_entry_environment(entry_inputs))
            report = helper.read_json_path(run / "report.json")
            if (not report["passed"] or report["provider"] != row["provider"] or report["inputKind"] != role or
                    report["expectedRed"] != expected_red or
                    report["inputSha256"].lower() != row[key]["sha256"]):
                raise RuntimeError("Actual owning-source entry outcome/identity mismatch.")
            if roles2 and (report.get("schema") != "troop_dds_owning_source_entrypoint_clr_fixture/2" or
                    report.get("moduleRole") != key or report.get("artEvidenceMode") is not False or
                    not expected_red and (report.get("finalBoundarySnapshot", {}).get("Live") != 0 or
                                          not report.get("demandLoaded") or not report.get("behaviorPassed"))):
                raise RuntimeError("Successor role, managed-only boundary or actual DDS cleanup differs.")
            if report["fixtureHostPlatform"]["CapturedPlatformAssembliesLoaded"] or any(report[k] for k in
                    ["loaderBodyReplacedByFixture", "parserBodyReplacedByFixture", "getterBodyReplacedByFixture", "previewReleaseBodyReplacedByFixture"]):
                raise RuntimeError("Entry fixture crossed its declared boundary.")
            runs.append({"provider": row["provider"], "outcome": label, "input": row[key], "target": "BepInEx/plugins/" + row["provider"] + "/" + row["provider"] + ".dll",
                         "input_sha256": row[key]["sha256"], "expected_red": expected_red,
                         "final_live_owned_stub_resources": report["finalBoundarySnapshot"]["Live"],
                         "duplicate_destroy_requests": report["duplicateDestroyRequests"],
                         "report": (run / "report.json").relative_to(out).as_posix(), "report_sha256": sha(run / "report.json"),
                         "checks": len(report["checks"]), "passed": True,
                         **({"moduleRole": key, "dependencyRoot": str(stack), "dependencyContextSHA256": data["dependencyContextSHA256"], "runtimeTimeCapabilityAccepted": False, "report_bytes": (run / "report.json").stat().st_size} if roles2 else {})})
        if row["provider"] == "ByzantineBorderRiderActions":
            material_key = "historicalPng" if roles2 else "original"
            material_outcome = "historical-png-material-red" if roles2 else "material-order-original-red"
            material_role = "owning-source-historical-material-red" if roles2 else "owning-source-material-red"
            run = out / row["provider"] / material_outcome
            run.mkdir(parents=True, exist_ok=True)
            invoke([str(args.dotnet_host), str(host), row[material_key]["path"], str(run), str(stack),
                    material_role], run / "checks.log", env=checked_entry_environment(entry_inputs))
            report = helper.read_json_path(run / "report.json")
            if (not report["passed"] or report["provider"] != row["provider"] or report["inputKind"] != material_role or not report["materialGapRed"] or not report["expectedRed"] or
                    report["finalBoundarySnapshot"]["Live"] != 1 or
                    report["inputSha256"].lower() != row[material_key]["sha256"]):
                raise RuntimeError("Installed3f material ownership RED did not reproduce.")
            runs.append({"provider": row["provider"], "outcome": material_outcome,
                         "target": "BepInEx/plugins/" + row["provider"] + "/" + row["provider"] + ".dll",
                         "input_sha256": row[material_key]["sha256"], "expected_red": True,
                         "final_live_owned_stub_resources": report["finalBoundarySnapshot"]["Live"],
                         "duplicate_destroy_requests": report["duplicateDestroyRequests"],
                         "report": (run / "report.json").relative_to(out).as_posix(), "report_sha256": sha(run / "report.json"),
                         "checks": len(report["checks"]), "passed": True,
                         **({"moduleRole": material_key, "dependencyRoot": str(stack), "dependencyContextSHA256": data["dependencyContextSHA256"], "runtimeTimeCapabilityAccepted": False, "report_bytes": (run / "report.json").stat().st_size} if roles2 else {})})
    if source_inventory(source) != sources:
        raise RuntimeError("Exact private fixture sources changed.")
    unchanged(identities)
    receipt = new_receipt(data, runs, fixture_inputs, sources)
    receipt["entry_runtime_inputs"] = entry_environment_receipt(entry_inputs)
    receipt.update(schema="troop_dds_owning_source_entrypoint_checks/2" if roles2 else "troop_dds_owning_source_entrypoint_checks/1", passed=True,
                   fixture_compiler_inputs=compiled, host_dll_sha256=sha(host), boundary="Actual owning input IL with declared fixture type-reference retargets only; no provider token-preservation or native acceptance.")
    (out / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": True, "providers": 5, "receipt": str(out / "receipt.json")}, indent=2))


def main():
    if "--owning-source-manifest" in sys.argv:
        return owning_main()
    helper = input_helper()
    parser = argparse.ArgumentParser()
    helper.add_offline_arguments(parser)
    add_entry_arguments(parser)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--stack", type=Path, required=True)
    parser.add_argument("--candidates", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    source, stack, candidates, out = (value.resolve() for value in
                                    [args.source, args.stack, args.candidates, args.out])
    if Path(__file__).resolve() != source / "entry_checks.py":
        raise RuntimeError("Execute the runner from the exact exported fixture source directory")
    helper.validate_offline_arguments(args)
    entry_inputs = prepare_entry_environment(args, source, helper)
    if out.exists() or any(out == root or root in out.parents for root in [source, stack, candidates]):
        raise RuntimeError("Fresh isolated fixture output outside frozen inputs required")
    helper.prepare_offline_output(args, out)
    source_inputs = source_inventory(source)
    build = out / "host"
    capture = helper.build_offline_host(args, source, source, build, out, "Fixtures.csproj", invoke)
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
            invoke([str(args.dotnet_host), str(host), str(module), str(work), str(stack)], work / "checks.log",
                   env=checked_entry_environment(entry_inputs))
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
            invoke([str(args.dotnet_host), str(host), str(original), str(work), str(stack), "material-red"], work / "checks.log",
                   env=checked_entry_environment(entry_inputs))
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
               "entry_runtime_inputs": entry_environment_receipt(entry_inputs),
               "source_inputs": source_inputs, "source_and_module_identities_stable": True,
               "host_dll_sha256": sha(host), "fixture_compiler_capture": compiler_capture,
               "boundary": "Actual input IL bodies with only explicit Unity art/SE upload/Heraldry type-reference retargets; platform framework resolution is the .NET host inventory, never captured Mono corelib.",
               "limits": "Synthetic DDS and frame-table/registry corpus; real conversion map and native GPU/Pfim/Mono/game/startup/visual acceptance remain separate gates. Native hooks and forwarding are not invoked."}
    (out / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": True, "green_checks": sum(run["checks"] for run in runs if run["outcome"] == "candidate-green"),
                      "providers": len(PROVIDERS), "receipt": str(out / "receipt.json")}, indent=2))


if __name__ == "__main__":
    main()
