"""Stage ByzantineArmorerUI from an exact commit for tools/abi/install_abi_migration.py.

    py -3 runtime/economy/armorer-ui/stage.py --commit <sha> --game <game> --out <fresh ignored folder>
        --apishared-dir <APIShared.dll + APIShared.Content.dll with NativeStorage>
        [--apishared-incapable <APIShared 0.73.4 pair>]

Since 0.2.6 ByzantineArmorerUI.dll references no APIShared assembly; the shared-storage path is the satellite
ByzantineArmorerUI.SharedStorage.dll (runtime/economy/armorer-ui-shared), compiled against an APIShared pair
with NativeStorage named by --apishared-dir (SHA-256s recorded). bundle/ holds the plugin as usual;
shared-bundle/ holds the satellite, to be installed only together with an APIShared release that has
NativeStorage (its AbiCheck here binds against --apishared-dir, recorded, not a gate on today's install).
armorer-ui-checks runs the capability probe against both pairs and the assembly isolation scan on both
DLLs; armorer-ui-controller-checks runs the shared store over the pair.

Exports the commit into <out>/export (git archive), builds it with the flags of
tools/abi/build_plugin_from_commit.py (same bytes; nothing is deleted afterwards), runs
armorer-ui-checks from the same export, adds the commit's info.json, and writes bundle/new-files.json with
"replaces" naming the SHA-256 of each file it upgrades. Runs the SE currency gate and AbiCheck
(candidate and whole install, --native) and records everything in plan.json. Reads the game folder
only; never writes into it or starts it. Install the bundle with the game closed, under the install
lock: py -3 tools/abi/install_abi_migration.py --game <game> --bundle <out>/bundle [--dry-run]
"""
import argparse
import hashlib
import io
import json
import shutil
import subprocess
import tarfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
PROJECT = "runtime/economy/ByzantineArmorerUI.csproj"
SATELLITE = "runtime/economy/armorer-ui-shared/ByzantineArmorerUI.SharedStorage.csproj"
CHECKS = "runtime/economy/armorer-ui-checks/ArmorerUIChecks.csproj"
CONTROLLER = "runtime/economy/armorer-ui-controller-checks/MediumControllerChecks.csproj"
TARGET = "BepInEx/plugins/ByzantineArmorerUI/"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest().upper()


def run(command, cwd=REPO):
    result = subprocess.run([str(c) for c in command], cwd=cwd, capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
    if result.returncode:
        raise SystemExit("Gate failed: " + " ".join(str(c) for c in command[:4]) + "\n"
                         + result.stdout[-5000:] + result.stderr[-2000:])
    return result.stdout.strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--game", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--apishared-dir", required=True)
    parser.add_argument("--apishared-incapable")
    args = parser.parse_args()
    game, out = Path(args.game).resolve(), Path(args.out).resolve()
    apishared = Path(args.apishared_dir).resolve()
    incapable = Path(args.apishared_incapable).resolve() if args.apishared_incapable else game / "BepInEx/plugins/APIShared_Serp"
    reference = {str(d / n): sha(d / n) for d in (apishared, incapable) for n in ("APIShared.dll", "APIShared.Content.dll")}
    if out.exists():
        raise SystemExit("Use a fresh staging directory; keep earlier stages.")
    commit = run(["git", "rev-parse", args.commit])
    out.mkdir(parents=True)
    bundle = out / "bundle"
    targets = [TARGET + "ByzantineArmorerUI.dll", TARGET + "info.json"]
    before = {t: sha(game / t) for t in targets if (game / t).exists()}
    run(["pwsh", "-NoProfile", "-File", REPO / "tools/dependencies/check_script_extender.ps1",
         "-GamePath", game, "-OutputPath", out / "currency.json"])
    # Building inside this checkout would let the SDK's SourceLink embed the checkout's current HEAD
    # and remote in the PDB, whose ID is in the DLL, so the bytes would depend on the HEAD at build
    # time. SourceLink is off; the result equals tools/abi/build_plugin_from_commit.py output.
    export = out / "export"
    archive = subprocess.run(["git", "archive", commit, "runtime/economy"], cwd=REPO,
                             capture_output=True, check=True).stdout
    tarfile.open(fileobj=io.BytesIO(archive)).extractall(export, filter="data")
    built = run(["dotnet", "build", export / PROJECT, "-c", "Release", "-nologo", "-v", "q", "--no-incremental",
                 "-p:SourceRevisionId=" + commit, "-p:ContinuousIntegrationBuild=true",
                 "-p:EnableSourceLink=false", "-p:EnableSourceControlManagerQueries=false",
                 "-p:PathMap=" + str(export) + "=/_/", "-p:GameDir=" + game.as_posix()])
    main_dll = export / "runtime/economy/bin/Release/net481/ByzantineArmorerUI.dll"
    run(["dotnet", "build", export / SATELLITE, "-c", "Release", "-nologo", "-v", "q", "--no-incremental",
         "-p:SourceRevisionId=" + commit, "-p:ContinuousIntegrationBuild=true",
         "-p:EnableSourceLink=false", "-p:EnableSourceControlManagerQueries=false",
         "-p:PathMap=" + str(export) + "=/_/", "-p:GameDir=" + game.as_posix(),
         "-p:ApiSharedDir=" + str(apishared), "-p:ArmorerDll=" + str(main_dll)])
    bundle.mkdir()
    shutil.copy2(main_dll, bundle / "ByzantineArmorerUI.dll")
    shared_bundle = out / "shared-bundle"
    shared_bundle.mkdir()
    satellite = shared_bundle / "ByzantineArmorerUI.SharedStorage.dll"
    shutil.copy2(export / "runtime/economy/armorer-ui-shared/bin/Release/net481/ByzantineArmorerUI.SharedStorage.dll", satellite)
    info = subprocess.run(["git", "show", commit + ":runtime/economy/armorer-ui/info.json"], cwd=REPO,
                          capture_output=True, check=True).stdout
    (bundle / "info.json").write_bytes(info)
    version = json.loads(info.decode("utf-8"))["Version"]
    checks = run(["dotnet", "run", "-c", "Release", "--project", export / CHECKS, "--",
                  "--plugin", bundle / "ByzantineArmorerUI.dll", "--satellite", satellite,
                  "--apishared-capable", apishared, "--apishared-incapable", incapable])
    run(["dotnet", "build", export / CONTROLLER, "-c", "Release", "-nologo", "-v", "q", "-p:ApiSharedDir=" + str(apishared)])
    controller = run(["dotnet", export / "runtime/economy/armorer-ui-controller-checks/bin/Release/net9.0/APISharedTests.dll"])
    checks = checks + "\n" + controller
    rows = []
    for target in targets:
        name = target[len(TARGET):]
        row = {"target": target, "source": name, "sha256": sha(bundle / name), "sourceCommit": commit, "version": version}
        if target in before:
            row["replaces"] = before[target]
        rows.append(row)
    (bundle / "new-files.json").write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    shared_target = TARGET + satellite.name
    shared_rows = [{"target": shared_target, "source": satellite.name, "sha256": sha(satellite), "sourceCommit": commit, "version": version}]
    if (game / shared_target).exists():
        shared_rows[0]["replaces"] = sha(game / shared_target)
    (shared_bundle / "new-files.json").write_text(json.dumps(shared_rows, indent=2) + "\n", encoding="utf-8")
    abicheck = REPO / "tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll"
    dll = bundle / "ByzantineArmorerUI.dll"
    candidate_abi = run(["dotnet", abicheck, "--game", game, "--env", dll, "--plugin", dll, "--native", "--quiet"])
    whole_abi = run(["dotnet", abicheck, "--game", game, "--env", dll, "--native", "--quiet"])
    satellite_abi = run(["dotnet", abicheck, "--game", game, "--env", dll, "--env", satellite, "--env", apishared / "APIShared.dll",
                         "--env", apishared / "APIShared.Content.dll", "--plugin", satellite, "--quiet"])
    if before != {t: sha(game / t) for t in targets if (game / t).exists()}:
        raise SystemExit("The installed Armorer changed during staging; keep this stage and restage.")
    (out / "plan.json").write_text(json.dumps({
        "schema": "armorer_ui_stage/1", "state": "PROPOSED", "plugin": "ByzantineArmorerUI", "version": version,
        "sourceCommit": commit, "replaces": before, "files": rows, "apisharedReferences": reference,
        "sharedBundle": {"files": shared_rows, "abiWithReferencePair": satellite_abi.splitlines()[-1],
                         "install": "only together with an APIShared release that provides NativeStorage"},
        "currency": json.loads((out / "currency.json").read_text(encoding="utf-8-sig")),
        "checks": checks.splitlines(), "candidateAbi": candidate_abi.splitlines()[-1],
        "wholeInstallAbi": whole_abi.splitlines()[-1], "gameWritten": False,
        "install": "game closed, install lock: py -3 tools/abi/install_abi_migration.py --game <game> --bundle <this>/bundle",
        "liveAcceptance": "pending: the author confirms the Armorer panel and Medium market in game",
    }, indent=2) + "\n", encoding="utf-8")
    print("BUILT ByzantineArmorerUI " + version + " from " + commit[:12] + ": " + rows[0]["sha256"])
    print(checks.splitlines()[-1])
    print(candidate_abi.splitlines()[-1])
    print(whole_abi.splitlines()[-1])
    print("PROPOSED " + version + " staged from " + commit[:12] + "; no game writes.")


if __name__ == "__main__":
    main()
