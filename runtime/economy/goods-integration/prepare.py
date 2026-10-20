"""Stage issue58 from an exact committed export. No game writes or launches."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import tarfile

REPO = Path(__file__).resolve().parents[3]
FOLDER = "runtime/economy/goods-integration"
VERSION = "0.1.2"
DEPENDENCIES = [
    "BepInEx/plugins/ByzantineArmorerUI/ByzantineArmorerUI.dll",
    "BepInEx/plugins/ByzantineArmorerUI/assets/medium_armor_normal.png",
    "BepInEx/plugins/000shcdese/SHCDESE.dll",
    "BepInEx/plugins/000shcdese/R3.dll",
    "BepInEx/plugins/000shcdese/System.Memory.dll",
    "BepInEx/core/BepInEx.dll",
    "BepInEx/core/MonoMod.RuntimeDetour.dll",
    "BepInEx/core/MonoMod.Utils.dll",
    "BepInEx/core/Mono.Cecil.dll",
    "Stronghold Crusader Definitive Edition_Data/Managed/Assembly-CSharp.dll",
    "Stronghold Crusader Definitive Edition_Data/Managed/Noesis.NoesisGUI.dll",
    "Stronghold Crusader Definitive Edition_Data/Managed/UnityEngine.CoreModule.dll",
    "BepInEx/plugins/000shcdese/Override/Assets/GUI/XAMLResources/HUD_Scenario.xaml",
    "BepInEx/plugins/000shcdese/Override/Assets/GUI/XAMLResources/HUD_MissionOver.xaml",
]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(command):
    result = subprocess.run(command, cwd=REPO, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if result.returncode:
        raise SystemExit("Gate failed: " + str(command[0]) + "\n" + result.stdout[-5000:] + result.stderr[-2000:])
    return result.stdout.strip()


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--game", required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--armorer", action="append", default=[],
                        help="staged Armorer DLL that must also pass the pinned contract (repeatable)")
    args = parser.parse_args()
    game, out = Path(args.game).resolve(), Path(args.out).resolve()
    if out.exists():
        raise SystemExit("Use a fresh staging directory; preserve previous candidates.")
    commit = run(["git", "rev-parse", args.commit])
    out.mkdir(parents=True)
    currency_file = out / "currency.json"
    run(["pwsh", "-NoProfile", "-File", str(REPO / "tools/dependencies/check_script_extender.ps1"),
         "-GamePath", str(game), "-OutputPath", str(currency_file)])
    before = {name: sha(game / name) for name in DEPENDENCIES}
    archive = subprocess.run(["git", "archive", commit, FOLDER], cwd=REPO, capture_output=True, check=True).stdout
    export = out / "export"
    export.mkdir()
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(export, filter="data")
    source = export / FOLDER
    build_args = ["-c", "Release", f"-p:GameDir={game}", "-warnaserror", "-v:minimal", "--no-incremental",
                  f"-p:SourceRevisionId={commit}", "-p:ContinuousIntegrationBuild=true", f"-p:PathMap={export}=/_/",
                  # Inside this checkout SourceLink would embed the current HEAD, not the staged commit.
                  "-p:EnableSourceLink=false", "-p:EnableSourceControlManagerQueries=false"]
    checks_build = run(["dotnet", "build", str(source / "checks/GoodsChecks.csproj"), *build_args])
    checks = run([str(source / "checks/bin/Release/net481/GoodsChecks.exe"), str(game),
                  *[str(Path(a).resolve()) for a in args.armorer]])
    plugin_build = run(["dotnet", "build", str(source / "ByzantineGoodsIntegration.csproj"), *build_args])
    bundle = out / "bundle"
    bundle.mkdir()
    dll = "ByzantineGoodsIntegration.dll"
    shutil.copy2(source / "bin/Release/net481" / dll, bundle / dll)
    shutil.copy2(source / "info.json", bundle / "info.json")
    files = [{"target": f"BepInEx/plugins/ByzantineGoodsIntegration/{name}", "source": name,
              "sha256": sha(bundle / name), "sourceCommit": commit, "version": VERSION}
             for name in (dll, "info.json")]
    for row in files:
        # An upgrade names the installed file it replaces (install_abi_migration.py refuses otherwise).
        if (game / row["target"]).exists():
            row["replaces"] = sha(game / row["target"])
    (bundle / "new-files.json").write_text(json.dumps(files, indent=2) + "\n", encoding="utf-8")
    abicheck = REPO / "tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll"
    candidate_abi = run(["dotnet", str(abicheck), "--game", str(game), "--env", str(bundle / dll),
                         "--plugin", str(bundle / dll), "--native", "--quiet"])
    whole_abi = run(["dotnet", str(abicheck), "--game", str(game), "--env", str(bundle / dll), "--native", "--quiet"])
    if before != {name: sha(game / name) for name in DEPENDENCIES}:
        raise SystemExit("Shared dependency inputs changed during staging; preserve this stage and replan.")
    (out / "plan.json").write_text(json.dumps({
        "schema": "medium_goods_stage/1", "state": "PROPOSED", "sourceCommit": commit,
        "version": VERSION, "dependencies": before, "currency": json.loads(currency_file.read_text(encoding="utf-8-sig")),
        "files": files, "checks": checks, "armorerCandidates": {str(Path(a).resolve()): sha(a) for a in args.armorer}, "candidateAbi": candidate_abi.splitlines()[-1],
        "wholeInstallAbi": whole_abi.splitlines()[-1], "gameWritten": False,
        "liveAcceptance": "pending: author must verify the actual Unity/Noesis lifecycle, layout and behavior",
    }, indent=2) + "\n", encoding="utf-8")
    (out / "checks.txt").write_text(checks_build + "\n" + checks + "\n" + plugin_build + "\n", encoding="utf-8")
    print(checks.splitlines()[-1])
    print(candidate_abi.splitlines()[-1])
    print(whole_abi.splitlines()[-1])
    print("PROPOSED " + VERSION + " staged from " + commit[:12] + "; no game writes.")


if __name__ == "__main__":
    main()
