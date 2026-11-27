"""Stage the Imperial Garrison (StrongholdStaticPreview) from an exact commit for install_abi_migration.py.

    py -3 runtime/garrison/stage.py --commit <sha> --game <game> --out <fresh ignored folder>
                                    [--red-pitch-base <sha>] [--red-codec-base <sha>]

Exports runtime/garrison, runtime/sdk/src and the Units receipt contract the checks link from <commit>
into <out>/export and runs, from that export only:
  - GarrisonChecks default mode (placement/capture/carrier, Ruins and Garrison identity codecs) and
    Pitch mode (recruitment bill, receipt isolation); both must pass;
  - RED pitch: Pitch mode with GarrisonRecruitment.cs from --red-pitch-base (default 37624b464, the
    recovered source = installed 0.5.5.3) next to the commit's Units contract, i.e. the installed
    Garrison/Units pair; it must fail;
  - RED codec: default mode with the two identity stores from --red-codec-base; it must fail.
Builds the plugin with tools/abi/build_plugin_from_commit.py (same commit, SDK 9.0.311), writes
bundle/new-files.json with "replaces" naming the installed SHA-256, runs AbiCheck --native on the
candidate and records everything in plan.json. Reads the game folder only; never writes into it or
starts it. Install with the game closed:
    py -3 tools/abi/install_abi_migration.py --game <game> --bundle <out>/bundle [--dry-run]
"""
import argparse
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
TARGET = "BepInEx/plugins/StrongholdStaticPreview/StrongholdStaticPreview.dll"
EXPORTED = ["runtime/garrison", "runtime/sdk/src", "runtime/units/src/GarrisonEquipmentContract.cs"]
CHECKS = "runtime/garrison/checks/GarrisonChecks.csproj"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest().upper()


def env():
    e = dict(os.environ)
    e.update({"DOTNET_ADD_GLOBAL_TOOLS_TO_PATH": "false", "DOTNET_GENERATE_ASPNET_CERTIFICATE": "false",
              "DOTNET_CLI_TELEMETRY_OPTOUT": "1", "DOTNET_NOLOGO": "1"})
    return e


def run(command, cwd, codes=(0,)):
    r = subprocess.run([str(c) for c in command], cwd=cwd, env=env(), capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if r.returncode not in codes:
        raise SystemExit("Gate failed (exit %d): %s\n%s%s" % (r.returncode, " ".join(str(c) for c in command[:6]),
                                                             r.stdout[-5000:], r.stderr[-2000:]))
    return r


def export(commit, paths, dest):
    data = subprocess.run(["git", "archive", commit] + paths, cwd=REPO, capture_output=True, check=True).stdout
    tarfile.open(fileobj=io.BytesIO(data)).extractall(dest, filter="data")


def blob(commit, path):
    return subprocess.run(["git", "show", commit + ":" + path], cwd=REPO, capture_output=True, check=True).stdout


def checks(root, log, pitch, codes=(0,), extra=()):
    (root / "global.json").write_text(json.dumps({"sdk": {"version": "9.0.311", "rollForward": "disable"}}), encoding="utf-8")
    cmd = ["dotnet", "run", "--project", root / CHECKS, "--configuration", "Release"]
    if pitch:
        cmd.append("-p:PitchContractChecks=true")
    cmd += list(extra)
    r = run(cmd, root, codes)
    log.write_text(r.stdout + r.stderr, encoding="utf-8")
    summary = json.loads([l for l in r.stdout.splitlines() if l.startswith("{")][-1])
    return {"exit": r.returncode, "cases": summary["totalCases"], "failed": summary["failedNames"]}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--commit", required=True)
    ap.add_argument("--game", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--red-pitch-base", default="37624b464")
    ap.add_argument("--red-codec-base")
    a = ap.parse_args()
    commit = run(["git", "rev-parse", a.commit + "^{commit}"], REPO).stdout.strip()
    red_codec = a.red_codec_base or run(["git", "rev-parse", commit + "^"], REPO).stdout.strip()
    game, out = a.game.resolve(), a.out.resolve()
    if out.exists() and any(out.iterdir()):
        raise SystemExit("Output folder is not empty; use a fresh folder.")
    installed = game / TARGET
    before = sha(installed)
    out.mkdir(parents=True, exist_ok=True)
    plan = {"sourceCommit": commit, "installedBefore": before, "redPitchBase": a.red_pitch_base,
            "redCodecBase": red_codec, "gameStarted": False}

    ex = out / "export"
    export(commit, EXPORTED, ex)
    plan["checksDefault"] = checks(ex, out / "checks-default.log", False)
    plan["checksPitch"] = checks(ex, out / "checks-pitch.log", True)

    # RED pitch: the installed pair (recovered Garrison offer table + the commit's Units contract).
    red = out / "red-pitch-root"
    (red / "garrison/src").mkdir(parents=True)
    (red / "units/src").mkdir(parents=True)
    (red / "garrison/src/GarrisonRecruitment.cs").write_bytes(blob(a.red_pitch_base, "runtime/garrison/src/GarrisonRecruitment.cs"))
    shutil.copy2(ex / "runtime/units/src/GarrisonEquipmentContract.cs", red / "units/src/GarrisonEquipmentContract.cs")
    plan["redPitch"] = checks(ex, out / "red-pitch.log", True, codes=(1,), extra=["-p:PitchProductionRoot=" + str(red)])

    # RED codec: the commit's checks against the pre-codec identity stores.
    rc = out / "red-codec"
    shutil.copytree(ex, rc, ignore=shutil.ignore_patterns("bin", "obj"))
    for name in ["GarrisonIdentityStore.cs", "RuinsIdentityStore.cs"]:
        (rc / "runtime/garrison/src" / name).write_bytes(blob(red_codec, "runtime/garrison/src/" + name))
    plan["redCodec"] = checks(rc, out / "red-codec.log", False, codes=(1,))

    bundle = out / "bundle"
    run([sys.executable, REPO / "tools/abi/build_plugin_from_commit.py", "--commit", commit,
         "--project", "runtime/garrison/StrongholdStaticPreview.csproj", "--plugin-folder", "StrongholdStaticPreview",
         "--game", game, "--sdk", "9.0.311", "--out", bundle], REPO)
    rows = json.loads((bundle / "new-files.json").read_text(encoding="utf-8"))
    if [r["source"] for r in rows] != ["StrongholdStaticPreview.dll"]:
        raise SystemExit("Unexpected bundle contents: " + str([r["source"] for r in rows]))
    if sha(installed) != before:
        raise SystemExit("Installed Garrison changed during staging; restage.")
    for r in rows:
        r["replaces"] = before
        r["version"] = "0.5.5.4"
    (bundle / "new-files.json").write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    abicheck = REPO / "tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll"
    abi = run(["dotnet", abicheck, "--game", game, "--native", "--plugin", bundle / "StrongholdStaticPreview.dll"], REPO)
    plan["candidateAbiCheck"] = abi.stdout.strip().splitlines()[-1]
    plan["bundle"] = rows
    (out / "plan.json").write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(plan, indent=2))


if __name__ == "__main__":
    main()
