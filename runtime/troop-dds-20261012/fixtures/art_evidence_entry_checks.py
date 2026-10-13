"""Bounded offline old-DDS RED -> actual transformed art evidence GREEN replay.

Only a fresh private output is written. No game, native provider callback,
production asset, installation or dependency update is performed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PROVIDERS = (
    "ByzantinePreview", "ByzantineUnits", "ByzantineBorderRiderActions",
    "ByzantineIconBearerController", "ByzantineTeamHeraldry",
)


def sha(path: Path) -> str:
    with path.open("rb") as stream:
        result = hashlib.file_digest(stream, "sha256")
    return result.hexdigest()


def existing(path: Path) -> Path:
    path = Path(os.path.abspath(path))
    if not path.exists():
        raise ValueError(f"Missing input: {path}")
    if path.is_symlink() or path.is_junction():
        raise ValueError(f"Input root may not be a link: {path}")
    return path


def provider(root: Path, name: str) -> Path:
    return existing(root / name / "candidate" / (name + ".dll"))


def inventory(paths: list[Path]) -> dict[str, dict[str, str | int]]:
    return {str(path): {"sha256": sha(path), "bytes": path.stat().st_size}
            for path in sorted(set(paths))}


def run(command: list[str], stem: Path) -> int:
    env = dict(os.environ, DOTNET_CLI_TELEMETRY_OPTOUT="1",
               DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
    with stem.with_suffix(".stdout.log").open("wb") as stdout, \
            stem.with_suffix(".stderr.log").open("wb") as stderr:
        result = subprocess.run(command, stdout=stdout, stderr=stderr, env=env,
                                timeout=120, check=False)
    return result.returncode


def write(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-root", required=True, type=Path,
                        help="Retained five-provider DDS transform without ArtEvidence")
    parser.add_argument("--candidate-root", required=True, type=Path)
    parser.add_argument("--guard-baseline-root", type=Path,
                        help="Optional retained art-evidence providers with silent outer guard catches")
    parser.add_argument("--stack", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    baseline, candidate, stack = map(existing, (args.baseline_root, args.candidate_root, args.stack))
    guard_baseline = existing(args.guard_baseline_root) if args.guard_baseline_root else None
    output = Path(os.path.abspath(args.out))
    if output.exists():
        raise ValueError("Fresh private output required; prior failure evidence is preserved.")
    for root in (HERE, baseline, candidate, stack) + ((guard_baseline,) if guard_baseline else ()):
        if output == root or output in root.parents or root in output.parents:
            raise ValueError("Output must be separate from input roots.")
    output.mkdir(parents=True)
    dotnet = existing(Path(shutil.which("dotnet") or "missing-dotnet"))
    source_files = [path for path in HERE.iterdir()
                    if path.is_file() and path.suffix in (".cs", ".csproj", ".py", ".md")]
    modules = [provider(root, name) for root in (baseline, candidate) + ((guard_baseline,) if guard_baseline else ()) for name in PROVIDERS]
    # Actual host .NET9 managed/native runtime bytes are pinned once across this
    # complete bounded replay. Captured Mono platform assemblies never execute.
    versions = subprocess.check_output([str(dotnet), "--list-runtimes"], text=True)
    choices = []
    for row in versions.splitlines():
        if row.startswith("Microsoft.NETCore.App 9."):
            _, version, folder = row.split(" ", 2)
            choices.append((tuple(map(int, version.split("."))), Path(folder.strip("[]")) / version))
    if not choices:
        raise RuntimeError(".NET9 host runtime unavailable.")
    runtime = max(choices)[1]
    runtime_files = [path for path in runtime.iterdir() if path.is_file()]
    inputs = inventory(source_files + modules + [dotnet] + runtime_files)
    write(output / "inputs-before.json", inputs)
    build = output / "fixture-build"
    build_code = run([str(dotnet), "build", str(HERE / "Fixtures.csproj"), "-c", "Release", "-nologo", "-v", "q",
                      "-p:ArtEvidenceFixtures=true", "-p:ImportDirectoryBuildProps=false",
                      "-p:ImportDirectoryBuildTargets=false", f"-p:FixtureWork={build}"], output / "build")
    if build_code:
        raise RuntimeError("Fixture build failed; preserved build logs identify the earliest error.")
    binary = build / "bin" / "TroopDdsFixtures.dll"
    executable_inputs = inventory([path for path in (build / "bin").iterdir() if path.is_file()])
    write(output / "fixture-binary-before.json", executable_inputs)
    runs = []
    for name in PROVIDERS:
        old_output, new_output = output / (name + "-old-red"), output / (name + "-candidate-green")
        old_code = run([str(dotnet), str(binary), str(provider(baseline, name)), str(old_output), str(stack)], output / (name + "-old-red"))
        old = json.loads((old_output / "report.json").read_text(encoding="utf-8"))
        if old_code != 1 or old.get("expectedArtEvidenceRed") is not True or old.get("behaviorPassed") is not True or old.get("failure") is not None:
            raise RuntimeError(f"{name}: expected missing-records RED did not reproduce; prior artifacts retained.")
        new_code = run([str(dotnet), str(binary), str(provider(candidate, name)), str(new_output), str(stack)], output / (name + "-candidate-green"))
        new = json.loads((new_output / "report.json").read_text(encoding="utf-8"))
        if new_code != 0 or new.get("passed") is not True or new.get("diagnosticHelperPresent") is not True or new.get("finalBoundarySnapshot", {}).get("Live") != 0:
            raise RuntimeError(f"{name}: actual transformed entry fixture failed; prior artifacts retained.")
        protected = lambda report: [(row["name"], row["passed"]) for row in report["checks"]
                                    if not row["name"].startswith("art-evidence/")]
        if protected(old) != protected(new) or old["stages"] != new["stages"] or old["helperStages"] != new["helperStages"]:
            raise RuntimeError(f"{name}: original behavior/counter evidence differs after diagnostic integration.")
        evidence = json.loads((new_output / "art-evidence-report.json").read_text(encoding="utf-8"))
        if evidence.get("passed") is not True:
            raise RuntimeError(f"{name}: diagnostic report incomplete.")
        guard_run = None
        if guard_baseline:
            guard_output = output / (name + "-old-guard-red")
            guard_code = run([str(dotnet), str(binary), str(provider(guard_baseline, name)), str(guard_output), str(stack), "guard-unaccounted-red"], output / (name + "-old-guard-red"))
            guard_report = json.loads((guard_output / "report.json").read_text(encoding="utf-8"))
            if guard_code != 1 or guard_report.get("expectedGuardUnaccountedRed") is not True or guard_report.get("behaviorPassed") is not True or guard_report.get("failure") is not None:
                raise RuntimeError(f"{name}: historical actual silent-guard RED did not reproduce.")
            if protected(guard_report) != protected(new) or guard_report["stages"] != new["stages"] or guard_report["helperStages"] != new["helperStages"]:
                raise RuntimeError(f"{name}: protected original art differs across guard correction.")
            guard_run = {"exit": guard_code, "moduleSHA256": sha(provider(guard_baseline, name)),
                         "report": str(guard_output / "report.json"), "reportSHA256": sha(guard_output / "report.json"),
                         "checks": len(guard_report["checks"])}
        runs.append({"provider": name, "oldExit": old_code, "newExit": new_code,
                     "oldSHA256": sha(provider(baseline, name)), "candidateSHA256": sha(provider(candidate, name)),
                     "oldReport": str(old_output / "report.json"), "oldReportSHA256": sha(old_output / "report.json"),
                     "newReport": str(new_output / "report.json"), "newReportSHA256": sha(new_output / "report.json"),
                     "artEvidenceReportSHA256": sha(new_output / "art-evidence-report.json"),
                     "bodyPreservationSHA256": sha(new_output / "fixture-body-preservation.json"),
                     "checks": len(new["checks"]), "protectedBehaviorChecks": len(protected(new)), "silentGuardBaseline": guard_run})
        print(f"PASS {name}: {len(new['checks'])} checks, original behavior preserved", flush=True)
    after = inventory([Path(path) for path in inputs])
    binary_after = inventory([Path(path) for path in executable_inputs])
    write(output / "inputs-after.json", after)
    write(output / "fixture-binary-after.json", binary_after)
    if inputs != after or executable_inputs != binary_after:
        raise RuntimeError("Source, module or runtime bytes changed during fixture replay.")
    write(output / "receipt.json", {"schema": "troop_dds_actual_art_evidence_entry_checks/1", "passed": True,
          "runs": runs, "checks": sum(row["checks"] for row in runs), "protectedBehaviorChecks": sum(row["protectedBehaviorChecks"] for row in runs),
          "fixtureBinarySHA256": sha(binary), "runtime": str(runtime), "inputsBeforeSHA256": sha(output / "inputs-before.json"),
          "inputsAfterSHA256": sha(output / "inputs-after.json"), "binaryBeforeSHA256": sha(output / "fixture-binary-before.json"),
          "binaryAfterSHA256": sha(output / "fixture-binary-after.json"), "sourceAndExecutionInputsStable": True,
          "limitations": "Offline managed boundary proof only. Actual provider art methods and merged helper execute; named Unity/upload/identity/time APIs are doubles. Controlled fixture ready tick does not prove SE readiness; actual Awake/native replay, GPU pixels, live time, startup/memory and author acceptance remain pending."})


if __name__ == "__main__":
    main()
