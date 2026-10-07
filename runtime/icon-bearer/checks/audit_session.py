"""Read-only installed-file/session audit. Never launch the game or send input.

Raw logs/config are copied only to ignored local out/. A matching hash is
installation evidence, never live acceptance. Importable classifier has tests.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import shutil


def classify_log(text, expected_version):
    loads = list(re.finditer(r"Loading \[Byzantine Icon Bearer controller ([^\]]+)\]", text))
    if not loads:
        return {"status": "NO_CONTROLLER_LOAD", "accepted": False}
    last = loads[-1]
    if last.group(1) != expected_version:
        return {"status": "NO_CURRENT_VERSION_SESSION", "loggedVersion": last.group(1), "accepted": False}
    session = text[last.start():]
    stages = re.findall(r"\[IBDIAG\] stage=([\w-]+)", session)
    ready = "controller-ready" in stages
    # Historical 0.1.0 had one readiness message, no structured stages.
    ready |= "Icon Bearer exact-ID fighter controller ready" in session
    rows = []
    for line in session.splitlines():
        if "[IBDIAG] stage=paint " in line:
            rows.append(dict(re.findall(r"(\w+)=([^\s]+)", line)))
    invalid = []
    for row in rows:
        if row.get("bank") not in ("walk", "run"):
            continue
        try:
            speed, crossbow, slot = (int(row[k]) for k in ("speed", "crossbow", "selectedSlot"))
            expected = "run" if speed < crossbow else "walk"
            if row["bank"] != expected or not (1472 <= slot < 1600 if expected == "run" else 0 <= slot < 128):
                invalid.append(row)
        except (KeyError, ValueError):
            invalid.append(row)
    overwritten = bool(re.search(r"stage=camera-observation\b[^\n]*finalMatches=false", session))
    status = "LOADED_NOT_READY"
    if "disabled" in stages:
        status = "DISABLED"
    elif "inactive" in stages or "Icon Bearer controller failed:" in session:
        status = "CONTROLLER_ERROR"
    elif invalid:
        status = "MOVEMENT_ROUTE_VIOLATION"
    elif overwritten:
        status = "PAINT_OVERWRITTEN"
    elif ready:
        status = "WALK_ROUTE_OBSERVED" if any(r.get("bank") == "walk" for r in rows) else \
            "SPRINT_ROUTE_OBSERVED" if any(r.get("bank") == "run" for r in rows) else "READY_NO_MOVEMENT_SAMPLE"
    return {"status": status, "accepted": False, "controllerReady": ready,
            "stages": list(dict.fromkeys(stages)), "movementSamples": rows,
            "invalidMovementSamples": invalid, "cameraObservationPresent": "camera-observation" in stages,
            "laterOverwriteObserved": overwritten}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def audit(game, receipt_path, log_path, out):
    out.mkdir(parents=True, exist_ok=True)
    receipt = json.loads(receipt_path.read_text(encoding="utf-8-sig"))
    shutil.copy2(receipt_path, out / "receipt.json")
    report = {"schema": "icon-bearer-session-audit/1", "version": receipt["version"],
              "sourceCommit": receipt["sourceCommit"], "liveAcceptance": "pending", "accepted": False}
    files = []
    target = game / receipt["target"]
    for f in receipt["files"]:
        p = target / f["name"]
        actual = sha(p) if p.is_file() else None
        files.append({"name": f["name"], "expected": f["sha256"], "actual": actual, "matches": actual == f["sha256"]})
    report["installedFiles"] = files
    cfg = game / "BepInEx/config/ByzantineIconBearerController.cfg"
    disabled = False
    if cfg.is_file():
        shutil.copy2(cfg, out / "controller.cfg")
        disabled = bool(re.search(r"^\s*Enabled\s*=\s*false\s*$", cfg.read_text(encoding="utf-8-sig"), re.M | re.I))
    report["enabledSetting"] = not disabled
    if log_path.is_file():
        shutil.copy2(log_path, out / "session.log")
        report["logSha256"] = sha(out / "session.log")
        session = classify_log((out / "session.log").read_text(encoding="utf-8-sig", errors="replace"), receipt["version"])
        installed = dt.datetime.fromisoformat(receipt["installed"]).timestamp()
        if log_path.stat().st_mtime < installed:
            session["status"] = "NO_POST_INSTALL_SESSION"
        report["session"] = session
    else:
        report["session"] = {"status": "NO_LOG", "accepted": False}
    report["status"] = "INSTALLED_HASH_MISMATCH" if any(not f["matches"] for f in files) else \
        "DISABLED_BY_CONFIG" if disabled else report["session"]["status"]
    (out / "audit.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", type=Path, default=os.environ.get("SHCDE_GAME"))
    parser.add_argument("--receipt", type=Path, default=Path(__file__).resolve().parents[1] / "installed.json")
    parser.add_argument("--log", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if not args.game:
        parser.error("Supply --game or SHCDE_GAME.")
    output = args.out or Path(__file__).resolve().parents[1] / "out/audits" / dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    report = audit(args.game, args.receipt, args.log or args.game / "BepInEx/LogOutput.log", output)
    print(json.dumps({"status": report["status"], "version": report["version"], "accepted": False, "filesMatch": all(f["matches"] for f in report["installedFiles"])}))
    return 0 if report["status"] in ("WALK_ROUTE_OBSERVED", "SPRINT_ROUTE_OBSERVED") else 2


if __name__ == "__main__":
    raise SystemExit(main())
