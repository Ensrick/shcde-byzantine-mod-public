"""Run actual transformed provider entry points using explicit managed boundaries."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

PROVIDERS = ["ByzantinePreview", "ByzantineUnits", "ByzantineBorderRiderActions",
             "ByzantineIconBearerController", "ByzantineTeamHeraldry"]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def invoke(command, log):
    result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace")
    log.write_text(result.stdout + result.stderr, encoding="utf-8")
    if result.returncode:
        raise RuntimeError(f"Fixture exit {result.returncode}; see {log}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--stack", type=Path, required=True)
    parser.add_argument("--candidates", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    source, stack, candidates, out = (value.resolve() for value in
                                    [args.source, args.stack, args.candidates, args.out])
    out.mkdir(parents=True, exist_ok=True)
    build = out / "host"
    invoke(["dotnet", "build", str(source / "Fixtures.csproj"), "-c", "Release", "--nologo",
            f"-p:FixtureWork={build}"], out / "build.log")
    host = build / "bin/TroopDdsFixtures.dll"
    runs = []
    for provider in PROVIDERS:
        originals = list(stack.rglob(provider + ".dll"))
        if len(originals) != 1:
            raise RuntimeError(f"Expected exactly one frozen {provider}; found {len(originals)}")
        original = originals[0]
        candidate = candidates / provider / "candidate" / (provider + ".dll")
        for label, module, expected_red in [("original-red", original, True),
                                             ("candidate-green", candidate, False)]:
            work = out / provider / label
            work.mkdir(parents=True, exist_ok=True)
            invoke(["dotnet", str(host), str(module), str(work), str(stack)], work / "checks.log")
            report = json.loads((work / "report.json").read_text())
            if not report["passed"] or report["expectedRed"] != expected_red or report["inputSha256"].lower() != sha(module):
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
                         "input_sha256": sha(module), "report_sha256": sha(work / "report.json"),
                         "final_live_owned_stub_resources": report["finalBoundarySnapshot"]["Live"],
                         "duplicate_destroy_requests": report["duplicateDestroyRequests"]})
        if provider == "ByzantineBorderRiderActions":
            work = out / provider / "material-order-original-red"
            work.mkdir(parents=True, exist_ok=True)
            invoke(["dotnet", str(host), str(original), str(work), str(stack), "material-red"], work / "checks.log")
            report = json.loads((work / "report.json").read_text())
            if not report["passed"] or not report["materialGapRed"] or not report["expectedRed"] or report["finalBoundarySnapshot"]["Live"] != 1:
                raise RuntimeError("Original Border material ownership regression witness changed")
            runs.append({"provider": provider, "outcome": "material-order-original-red", "passed": True,
                         "target": str(original.relative_to(stack)).replace("\\", "/"),
                         "expected_red": True, "checks": len(report["checks"]), "input_sha256": sha(original),
                         "report": str((work / "report.json").relative_to(out)).replace("\\", "/"),
                         "report_sha256": sha(work / "report.json"), "final_live_owned_stub_resources": 1,
                         "duplicate_destroy_requests": report["duplicateDestroyRequests"]})
    receipt = {"schema": "troop_dds_actual_entrypoint_checks/1", "passed": True, "runs": runs,
               "source_inputs": {str(path.relative_to(source)): sha(path) for path in source.rglob("*") if path.is_file()},
               "host_dll_sha256": sha(host),
               "boundary": "Actual input IL bodies with only explicit Unity art/SE upload/Heraldry type-reference retargets; platform framework resolution is the .NET host inventory, never captured Mono corelib.",
               "limits": "Synthetic DDS and frame-table/registry corpus; real conversion map and native GPU/Pfim/Mono/game/startup/visual acceptance remain separate gates. Native hooks and forwarding are not invoked."}
    (out / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": True, "green_checks": sum(run["checks"] for run in runs if run["outcome"] == "candidate-green"),
                      "providers": len(PROVIDERS), "receipt": str(out / "receipt.json")}, indent=2))


if __name__ == "__main__":
    main()
