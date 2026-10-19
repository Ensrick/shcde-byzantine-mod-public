"""Stage ByzantineMountedHybrid from an exact commit for tools/abi/install_abi_migration.py.

    py -3 runtime/mounted-hybrid/stage.py --commit <sha> --game <game> --out <fresh ignored folder>
                                          [--red-base <sha of older production sources>]

Exports the commit (runtime/mounted-hybrid plus runtime/units/src/NativeGuard.cs, which the project
links) into <out>/export and builds it with the flags of tools/abi/build_plugin_from_commit.py (that tool
exports only the project folder, so it cannot build this project). Runs the checks from the same export
(--coexistence, plain, --synthetic). With --red-base, also runs the RED probe: the same checks compiled
with RED_PROBE against that commit's production sources, which must report both FWP-D2 coexistence
probes RED. Adds the commit's info.json, writes bundle/new-files.json with "replaces" naming the SHA-256
of each installed file it upgrades, runs the SE currency gate and AbiCheck (candidate and whole install,
--native) and records everything in plan.json. Reads the game folder only (the checks load
CrusaderDE.dll into their own console process); never writes into it or starts it. Nothing is deleted.
Install the bundle with the game closed, under the install lock:
    py -3 tools/abi/install_abi_migration.py --game <game> --bundle <out>/bundle [--dry-run]
"""
import argparse
import hashlib
import io
import json
import os
import shutil
import subprocess
import tarfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
FOLDER = "runtime/mounted-hybrid"
LINKED = ["runtime/units/src/NativeGuard.cs"]
PROJECT = FOLDER + "/MountedHybrid.csproj"
CHECKS = FOLDER + "/checks/HybridChecks.csproj"
TARGET = "BepInEx/plugins/ByzantineMountedHybrid/"
PRODUCTION = ["src/HybridController.cs", "src/NativeCallerRoutes.cs", "src/Plugin.cs"]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest().upper()


def run(command, cwd=REPO, env=None, codes=(0,)):
    result = subprocess.run([str(c) for c in command], cwd=cwd, env=env, capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
    if result.returncode not in codes:
        raise SystemExit("Gate failed (exit " + str(result.returncode) + "): " + " ".join(str(c) for c in command[:5])
                         + "\n" + result.stdout[-5000:] + result.stderr[-2000:])
    return result


def export(commit, dest):
    data = subprocess.run(["git", "archive", commit, FOLDER] + LINKED, cwd=REPO, capture_output=True, check=True).stdout
    tarfile.open(fileobj=io.BytesIO(data)).extractall(dest, filter="data")


def write(path, text):
    Path(path).write_bytes(text.encode("utf-8"))



def checked_abi_targets(report, game):
    """Read the actual AbiCheck cohort, refusing stale paths, bytes or SDK identity."""
    game = Path(game).resolve()
    se_dir = game / "BepInEx/plugins/000shcdese"
    if (report["Tool"] != "AbiCheck/1" or Path(report["GamePath"]).resolve() != game
            or Path(report["SeDir"]).resolve() != se_dir
            or report["SeSha256"].upper() != sha(se_dir / "SHCDESE.dll")):
        raise SystemExit("ABI report does not describe the selected game/SE.")
    plugins = report["Plugins"]
    if not plugins or report["Summary"]["Targets"] != len(plugins):
        raise SystemExit("ABI report has an incomplete target cohort.")
    rows, seen = [], set()
    for plugin in plugins:
        path = Path(plugin["Path"])
        path = (game / path).resolve() if not path.is_absolute() else path.resolve()
        key = os.path.normcase(str(path))
        if key in seen:
            raise SystemExit("ABI report has a duplicate target: " + str(path))
        seen.add(key)
        if not path.is_file() or plugin["Sha256"].upper() != sha(path):
            raise SystemExit("ABI target changed or is missing: " + str(path))
        rows.append({"path": str(path), "sha256": sha(path), "assembly": plugin.get("Assembly")})
    return rows


def mounted_hybrid_cohort(report, game, dll, before):
    """Replace one owned preimage in AbiCheck's full default list; retain every other target.

    Default selection (SE-directory exclusion, top-level DLLs, ARM64 filtering) belongs to
    AbiCheck. --env changes its binding set but does not replace its default target list.
    """
    game, dll = Path(game).resolve(), Path(dll).resolve()
    owned = game / (TARGET + "ByzantineMountedHybrid.dll")
    plugins = game / "BepInEx/plugins"
    rows = checked_abi_targets(report, game)
    if (not owned.is_file() or not dll.is_file() or dll.is_relative_to(plugins)
            or before.get(TARGET + "ByzantineMountedHybrid.dll") != sha(owned)):
        raise SystemExit("Missing or changed MountedHybrid preimage, or candidate is in the plugin tree.")
    matches = [row for row in rows if row["path"] == str(owned)]
    identities = [row for row in rows if (row["assembly"] or "").split(" ")[0].casefold()
                  == "byzantinemountedhybrid"]
    if len(matches) != 1 or identities != matches:
        raise SystemExit("ABI cohort has an absent or ambiguous owned MountedHybrid target.")
    if any(not Path(row["path"]).is_relative_to(plugins) for row in rows):
        raise SystemExit("Default ABI cohort contains a target outside the plugin tree.")
    return [{"installed": row["path"], "installedSha256": row["sha256"],
             "target": str(dll) if row is matches[0] else row["path"],
             "sha256": sha(dll) if row is matches[0] else row["sha256"]} for row in rows]


def check_candidate_abi(abicheck, game, dll, before, out):
    """Gate the candidate and the exact complete future target cohort, without replacing files."""
    abi = ["dotnet", abicheck, "--game", game, "--env", dll, "--native", "--quiet"]
    candidate_abi = run(abi + ["--plugin", dll, "--json", out / "candidate-abi.json"]).stdout.strip()
    write(out / "candidate-abi.txt", candidate_abi + "\n")
    # Preserve the default preimage scan, including its expected old-plugin incompatibility.
    # Only the final explicit replacement cohort must pass; --env alone still targets the old DLL.
    default_abi = run(abi + ["--json", out / "default-abi.json"], codes=(0, 2))
    write(out / "default-abi.txt", default_abi.stdout + default_abi.stderr)
    default_report = json.loads((out / "default-abi.json").read_text(encoding="utf-8-sig"))
    cohort = mounted_hybrid_cohort(default_report, game, dll, before)
    write(out / "target-cohort.json", json.dumps(cohort, indent=2) + "\n")
    explicit = [arg for row in cohort for arg in ("--plugin", row["target"])]
    whole_abi = run(abi + explicit + ["--json", out / "whole-abi.json"]).stdout.strip()
    write(out / "whole-abi.txt", whole_abi + "\n")
    whole_report = json.loads((out / "whole-abi.json").read_text(encoding="utf-8-sig"))
    actual = checked_abi_targets(whole_report, game)
    if ({row["path"]: row["sha256"] for row in actual}
            != {row["target"]: row["sha256"] for row in cohort}
            or whole_report["SeSha256"] != default_report["SeSha256"]):
        raise SystemExit("Final ABI report does not match the full replacement cohort.")
    checked_abi_targets(default_report, game)  # every original preimage must still be unchanged
    return candidate_abi, whole_abi, default_abi.returncode, cohort


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--game", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--red-base")
    args = parser.parse_args()
    game, out = Path(args.game).resolve(), Path(args.out).resolve()
    if out.exists():
        raise SystemExit("Use a fresh staging directory; keep earlier stages.")
    commit = run(["git", "rev-parse", args.commit]).stdout.strip()
    out.mkdir(parents=True)
    bundle = out / "bundle"
    targets = [TARGET + "ByzantineMountedHybrid.dll", TARGET + "info.json"]
    before = {t: sha(game / t) for t in targets if (game / t).exists()}
    run(["pwsh", "-NoProfile", "-File", REPO / "tools/dependencies/check_script_extender.ps1",
         "-GamePath", game, "-OutputPath", out / "currency.json"])
    env = dict(os.environ, SHCDE_GAME=game.as_posix())

    # SourceLink off: inside this checkout it would embed the checkout's HEAD in the PDB, whose ID is
    # in the DLL, so the bytes would depend on the HEAD at build time.
    source = out / "export"
    export(commit, source)
    run(["dotnet", "build", source / PROJECT, "-c", "Release", "-nologo", "-v", "q", "--no-incremental",
         "-p:SourceRevisionId=" + commit, "-p:ContinuousIntegrationBuild=true",
         "-p:EnableSourceLink=false", "-p:EnableSourceControlManagerQueries=false",
         "-p:PathMap=" + str(source) + "=/_/", "-p:GameDir=" + game.as_posix(),
         "-bl:" + str(out / "production.binlog")], env=env)
    bundle.mkdir()
    shutil.copy2(source / FOLDER / "bin/Release/net481/ByzantineMountedHybrid.dll", bundle / "ByzantineMountedHybrid.dll")
    info = subprocess.run(["git", "show", commit + ":" + FOLDER + "/info.json"], cwd=REPO, capture_output=True, check=True).stdout
    (bundle / "info.json").write_bytes(info)
    version = json.loads(info.decode("utf-8"))["Version"]

    run(["dotnet", "build", source / CHECKS, "-c", "Release", "-nologo", "-v", "q", "--no-incremental",
         "-p:GameDir=" + game.as_posix(), "-bl:" + str(out / "checks.binlog")], env=env)
    checks = {}
    for mode, extra in (("coexistence", [game, "--coexistence"]), ("plain", [game]), ("synthetic", ["--synthetic"])):
        result = run(["dotnet", "run", "-c", "Release", "--no-build", "--project", source / CHECKS, "--"] + extra, env=env)
        write(out / ("checks-" + mode + ".txt"), result.stdout + result.stderr)
        last = result.stdout.strip().splitlines()[-1]
        if not last.startswith("RESULT PASS"):
            raise SystemExit("Checks did not pass (" + mode + "): " + last)
        checks[mode] = last

    red = None
    if args.red_base:
        red_base = run(["git", "rev-parse", args.red_base]).stdout.strip()
        probe = out / "red"
        export(commit, probe)
        for name in PRODUCTION:
            (probe / FOLDER / name).write_bytes(subprocess.run(["git", "show", red_base + ":" + FOLDER + "/" + name],
                                                               cwd=REPO, capture_output=True, check=True).stdout)
        run(["dotnet", "build", probe / CHECKS, "-c", "Release", "-nologo", "-v", "q",
             "-p:DefineConstants=RED_PROBE", "-p:TreatWarningsAsErrors=false", "-p:GameDir=" + game.as_posix()], env=env)
        result = run(["dotnet", "run", "-c", "Release", "--no-build", "--project", probe / CHECKS, "--", game, "--coexistence"],
                     env=env, codes=(3,))
        write(out / "red-probe.txt", result.stdout + result.stderr)
        lines = result.stdout.strip().splitlines()
        if not lines[-1].startswith("RESULT RED-PROBE red=2"):
            raise SystemExit("RED probe did not reproduce both refusals: " + lines[-1])
        red = {"base": red_base, "productionFiles": PRODUCTION, "result": lines[-1],
               "red": [line for line in lines if line.startswith("RED ")]}

    rows = []
    for target in targets:
        name = target[len(TARGET):]
        row = {"target": target, "source": name, "sha256": sha(bundle / name), "sourceCommit": commit, "version": version}
        if target in before:
            row["replaces"] = before[target]
        rows.append(row)
    write(bundle / "new-files.json", json.dumps(rows, indent=2) + "\n")
    abicheck = REPO / "tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll"
    dll = bundle / "ByzantineMountedHybrid.dll"
    candidate_abi, whole_abi, default_exit, cohort = check_candidate_abi(abicheck, game, dll, before, out)
    if before != {t: sha(game / t) for t in targets if (game / t).exists()}:
        raise SystemExit("The installed MountedHybrid changed during staging; keep this stage and restage.")
    write(out / "plan.json", json.dumps({
        "schema": "mounted_hybrid_stage/1", "state": "PROPOSED", "plugin": "ByzantineMountedHybrid", "version": version,
        "sourceCommit": commit, "replaces": before, "files": rows,
        "currency": json.loads((out / "currency.json").read_text(encoding="utf-8-sig")),
        "checks": checks, "redProbe": red,
        "candidateAbi": candidate_abi.splitlines(), "wholeInstallAbi": whole_abi.splitlines(),
        "defaultAbi": {"exitCode": default_exit, "report": "default-abi.json",
                       "meaning": "unchanged preimages with candidate bindings; diagnostic, not the final gate"},
        "targetCohort": cohort, "compilerEvidence": ["production.binlog", "checks.binlog"], "gameWritten": False,
        "install": "game closed, install lock: py -3 tools/abi/install_abi_migration.py --game <game> --bundle <this>/bundle",
        "liveAcceptance": "pending: a fresh log shows [HYBRID] controller-installed version=" + version +
                          " and no 'conflict at RVA'; then the author's U-BOR-05 melee-first matrix (INSTALLED.md)",
    }, indent=2) + "\n")
    print("BUILT ByzantineMountedHybrid " + version + " from " + commit[:12] + ": " + rows[0]["sha256"])
    for mode, last in checks.items():
        print(mode + ": " + last)
    if red:
        print("red probe on " + red["base"][:12] + ": " + red["result"])
    print(candidate_abi.splitlines()[-1])
    print(whole_abi.splitlines()[-1])
    print("PROPOSED " + version + " staged from " + commit[:12] + "; no game writes.")


if __name__ == "__main__":
    main()
