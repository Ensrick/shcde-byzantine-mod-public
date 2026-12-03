"""Stage the Imperial Garrison (StrongholdStaticPreview) from an exact commit for install_abi_migration.py.

    py -3 runtime/garrison/stage.py --commit <sha> --game <game> --out <fresh ignored folder>
                                    [--red-pitch-base <sha>] [--red-codec-base <sha>] [--red-base <sha>]
                                    [--tools-root <checkout with built tools/abi AbiCheck and ParityGate>]

Exports runtime/garrison, runtime/sdk/src and the Units receipt contract the checks link from <commit>
into <out>/export and runs, from that export only:
  - GarrisonChecks default mode (placement/capture/carrier, Ruins and Garrison identity codecs), Pitch
    mode (recruitment bill, receipt isolation) and Receipt mode (actual store/consumer/provider
    observer checks); all three must pass;
  - RED pitch: Pitch mode with GarrisonRecruitment.cs from --red-pitch-base (default 37624b464, the
    recovered source = installed 0.5.5.3) next to the commit's Units contract; it must fail;
  - RED codec: default mode with the two identity stores from --red-codec-base (default c58db5a26, the
    last pre-codec stores); it must fail;
  - RED ruin: default mode with GarrisonPlacementAction.cs from --red-base (default a10ee8d2d, the
    installed 0.5.5.4 source); it must fail Mapper.RuinPriorOwnerIsNotCaptured;
  - RED observer: Receipt mode with GarrisonRecruitment.cs from --red-base; it must fail
    Receipt.DiagnosticFailureCannotBreakCommittedPublication.
Builds the plugin twice with tools/abi/build_plugin_from_commit.py (same commit, SDK 9.0.311) and
requires identical bytes, writes bundle/new-files.json with "replaces" naming the installed SHA-256 and
the version read from the commit's StonePreviewPlugin.cs, runs AbiCheck --native on the candidate and
ParityGate (no allowlist) against the installed DLL, and records everything in plan.json. Reads the game
folder only; never writes into it or starts it. Install with the game closed:
    py -3 tools/abi/install_abi_migration.py --game <game> --bundle <out>/bundle [--dry-run]
"""
import argparse
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
TARGET = "BepInEx/plugins/StrongholdStaticPreview/StrongholdStaticPreview.dll"
EXPORTED = ["runtime/garrison", "runtime/sdk/src", "runtime/units/src/GarrisonEquipmentContract.cs"]
CHECKS = "runtime/garrison/checks/GarrisonChecks.csproj"
PLUGIN_SOURCE = "runtime/garrison/src/StonePreviewPlugin.cs"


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


def checks(root, log, mode, codes=(0,), extra=()):
    (root / "global.json").write_text(json.dumps({"sdk": {"version": "9.0.311", "rollForward": "disable"}}), encoding="utf-8")
    cmd = ["dotnet", "run", "--project", root / CHECKS, "--configuration", "Release"]
    if mode == "pitch":
        cmd.append("-p:PitchContractChecks=true")
    elif mode == "receipt":
        cmd.append("-p:ReceiptObserverChecks=true")
    cmd += list(extra)
    r = run(cmd, root, codes)
    log.write_text(r.stdout + r.stderr, encoding="utf-8")
    if mode == "receipt":
        line = [l for l in r.stdout.splitlines() if l.startswith("RECEIPT_OBSERVER_RESULT ")][-1]
        summary = json.loads(line.split(" ", 1)[1])
        return {"exit": r.returncode, "cases": summary["count"],
                "failed": [c["name"] for c in summary["cases"] if not c["passed"]]}
    summary = json.loads([l for l in r.stdout.splitlines() if l.startswith("{")][-1])
    return {"exit": r.returncode, "cases": summary["totalCases"], "failed": summary["failedNames"]}


def require_failed(result, name, label):
    if name not in result["failed"]:
        raise SystemExit(label + " did not fail " + name + ": " + json.dumps(result))
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--commit", required=True)
    ap.add_argument("--game", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--red-pitch-base", default="37624b464")
    ap.add_argument("--red-codec-base", default="c58db5a26")
    ap.add_argument("--red-base", default="a10ee8d2d")
    ap.add_argument("--tools-root", type=Path, default=REPO)
    a = ap.parse_args()
    commit = run(["git", "rev-parse", a.commit + "^{commit}"], REPO).stdout.strip()
    game, out, tools = a.game.resolve(), a.out.resolve(), a.tools_root.resolve()
    if out.exists() and any(out.iterdir()):
        raise SystemExit("Output folder is not empty; use a fresh folder.")
    version = re.search(rb'\[BepInPlugin\("StrongholdStaticPreview", "[^"]*", "([0-9.]+)"\)\]',
                        blob(commit, PLUGIN_SOURCE)).group(1).decode()
    installed = game / TARGET
    before = sha(installed)
    out.mkdir(parents=True, exist_ok=True)
    plan = {"sourceCommit": commit, "version": version, "installedBefore": before,
            "redPitchBase": a.red_pitch_base, "redCodecBase": a.red_codec_base, "redBase": a.red_base,
            "gameStarted": False}

    ex = out / "export"
    export(commit, EXPORTED, ex)
    plan["checksDefault"] = checks(ex, out / "checks-default.log", "default")
    plan["checksPitch"] = checks(ex, out / "checks-pitch.log", "pitch")
    plan["checksReceipt"] = checks(ex, out / "checks-receipt.log", "receipt")

    # RED pitch: the installed-0.5.5.3 offer table next to the commit's Units contract.
    red = out / "red-pitch-root"
    (red / "garrison/src").mkdir(parents=True)
    (red / "units/src").mkdir(parents=True)
    (red / "garrison/src/GarrisonRecruitment.cs").write_bytes(blob(a.red_pitch_base, "runtime/garrison/src/GarrisonRecruitment.cs"))
    shutil.copy2(ex / "runtime/units/src/GarrisonEquipmentContract.cs", red / "units/src/GarrisonEquipmentContract.cs")
    plan["redPitch"] = checks(ex, out / "red-pitch.log", "pitch", codes=(1,), extra=["-p:PitchProductionRoot=" + str(red)])

    # RED codec: the commit's checks against the pre-codec identity stores.
    rc = out / "red-codec"
    shutil.copytree(ex, rc, ignore=shutil.ignore_patterns("bin", "obj"))
    for name in ["GarrisonIdentityStore.cs", "RuinsIdentityStore.cs"]:
        (rc / "runtime/garrison/src" / name).write_bytes(blob(a.red_codec_base, "runtime/garrison/src/" + name))
    plan["redCodec"] = checks(rc, out / "red-codec.log", "default", codes=(1,))

    # RED ruin: the commit's checks against the base placement action (captures an owned click).
    rr = out / "red-ruin"
    shutil.copytree(ex, rr, ignore=shutil.ignore_patterns("bin", "obj"))
    (rr / "runtime/garrison/src/GarrisonPlacementAction.cs").write_bytes(
        blob(a.red_base, "runtime/garrison/src/GarrisonPlacementAction.cs"))
    plan["redRuin"] = require_failed(checks(rr, out / "red-ruin.log", "default", codes=(1,)),
                                     "Mapper.RuinPriorOwnerIsNotCaptured", "RED ruin")

    # RED observer: the base recruitment consumer next to the commit's store and provider.
    ro = out / "red-observer-root"
    (ro / "garrison/src").mkdir(parents=True)
    for name in ["GarrisonIdentityStore.cs", "GarrisonRecruitmentProviderApi.cs"]:
        shutil.copy2(ex / "runtime/garrison/src" / name, ro / "garrison/src" / name)
    (ro / "garrison/src/GarrisonRecruitment.cs").write_bytes(blob(a.red_base, "runtime/garrison/src/GarrisonRecruitment.cs"))
    plan["redObserver"] = require_failed(
        checks(ex, out / "red-observer.log", "receipt", codes=(1,), extra=["-p:PitchProductionRoot=" + str(ro)]),
        "Receipt.DiagnosticFailureCannotBreakCommittedPublication", "RED observer")

    build = [sys.executable, REPO / "tools/abi/build_plugin_from_commit.py", "--commit", commit,
             "--project", "runtime/garrison/StrongholdStaticPreview.csproj", "--plugin-folder", "StrongholdStaticPreview",
             "--game", game, "--sdk", "9.0.311", "--out"]
    bundle, repeat = out / "bundle", out / "repeat-build"
    run(build + [bundle], REPO)
    run(build + [repeat], REPO)
    first, second = sha(bundle / "StrongholdStaticPreview.dll"), sha(repeat / "StrongholdStaticPreview.dll")
    plan["repeatBuild"] = {"first": first, "second": second, "identical": first == second}
    if first != second:
        raise SystemExit("Two builds of the same commit differ: %s %s" % (first, second))
    rows = json.loads((bundle / "new-files.json").read_text(encoding="utf-8"))
    if [r["source"] for r in rows] != ["StrongholdStaticPreview.dll"]:
        raise SystemExit("Unexpected bundle contents: " + str([r["source"] for r in rows]))
    if sha(installed) != before:
        raise SystemExit("Installed Garrison changed during staging; restage.")
    for r in rows:
        r["replaces"] = before
        r["version"] = version
    (bundle / "new-files.json").write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    abicheck = tools / "tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll"
    abi = run(["dotnet", abicheck, "--game", game, "--native", "--plugin", bundle / "StrongholdStaticPreview.dll"], REPO)
    plan["candidateAbiCheck"] = abi.stdout.strip().splitlines()[-1]
    parity = tools / "tools/abi/ParityGate/bin/Release/net9.0/ParityGate.dll"
    if parity.exists():
        report = out / "parity-installed.json"
        managed = game / "Stronghold Crusader Definitive Edition_Data/Managed"
        run(["dotnet", parity, "--baseline", installed, "--baseline-sha256", before.lower(),
             "--candidate", bundle / "StrongholdStaticPreview.dll", "--refs", managed, game / "BepInEx/core",
             game / "BepInEx/plugins/000shcdese", game / "BepInEx/plugins/ByzantineSdk", "--out", report], REPO, codes=(0, 2, 3))
        p = json.loads(report.read_text(encoding="utf-8"))
        plan["parityInstalled"] = {"verdict": p["verdict"], "report": report.name,
                                   "differences": sorted({d["member"] + " " + d["kind"] for d in p["differences"]})}
    plan["bundle"] = rows
    (out / "plan.json").write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(plan, indent=2))


if __name__ == "__main__":
    main()
