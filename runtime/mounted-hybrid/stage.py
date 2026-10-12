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
         "-p:PathMap=" + str(source) + "=/_/", "-p:GameDir=" + game.as_posix()], env=env)
    bundle.mkdir()
    shutil.copy2(source / FOLDER / "bin/Release/net481/ByzantineMountedHybrid.dll", bundle / "ByzantineMountedHybrid.dll")
    info = subprocess.run(["git", "show", commit + ":" + FOLDER + "/info.json"], cwd=REPO, capture_output=True, check=True).stdout
    (bundle / "info.json").write_bytes(info)
    version = json.loads(info.decode("utf-8"))["Version"]

    checks = {}
    for mode, extra in (("coexistence", [game, "--coexistence"]), ("plain", [game]), ("synthetic", ["--synthetic"])):
        result = run(["dotnet", "run", "-c", "Release", "--project", source / CHECKS, "--"] + extra, env=env)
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
    candidate_abi = run(["dotnet", abicheck, "--game", game, "--env", dll, "--plugin", dll, "--native", "--quiet"]).stdout.strip()
    whole_abi = run(["dotnet", abicheck, "--game", game, "--env", dll, "--native", "--quiet"]).stdout.strip()
    if before != {t: sha(game / t) for t in targets if (game / t).exists()}:
        raise SystemExit("The installed MountedHybrid changed during staging; keep this stage and restage.")
    write(out / "plan.json", json.dumps({
        "schema": "mounted_hybrid_stage/1", "state": "PROPOSED", "plugin": "ByzantineMountedHybrid", "version": version,
        "sourceCommit": commit, "replaces": before, "files": rows,
        "currency": json.loads((out / "currency.json").read_text(encoding="utf-8-sig")),
        "checks": checks, "redProbe": red,
        "candidateAbi": candidate_abi.splitlines(), "wholeInstallAbi": whole_abi.splitlines(), "gameWritten": False,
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
