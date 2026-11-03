"""Finite same-DLL PNG/DDS observation; existing tools own installs and games.

Default: materialize metadata only. --execute requires this committed recipe.
No target is written directly here. A finally restores missing approved DDS
files through the maintained installer, including after a refused PNG run.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time

REPO = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
PREFIX = "BepInEx/plugins/ByzantineCataphractTest/art_dds/"


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def save(path, value):
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


def require(condition, detail):
    if not condition:
        raise RuntimeError(detail)


def exception_template(text):
    text = text.replace("\r\n", "\n")
    text = re.sub(r"\bline \d+", "line <observed>", text)
    return re.sub(r"\butc=\S+", "utc=<observed>", text)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", type=Path, required=True)
    parser.add_argument("--pwsh", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--claim", required=True)
    parser.add_argument("--ref", help="Committed recipe revision; mandatory with --execute")
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    game, out = args.game.resolve(), args.out.resolve()
    require(out.is_relative_to(REPO / "_work") and not out.exists(), "Fresh owned _work output required")
    out.mkdir()
    recipe = read(HERE / "bank_20261103.json")
    receipt_path = REPO / recipe["authority"]["receipt"]["path"]
    bundle = REPO / recipe["authority"]["bundle"]
    for row in recipe["authority"]["pins"]:
        require(sha(REPO / row["path"]) == row["sha256"], "Authority/control changed: " + row["path"])
    receipt = read(receipt_path)
    require(Path(receipt["game"]).resolve() == game, "Actual receipt names a different game")
    bank = recipe["withdrawalProjection"]["newFiles"]
    require(len(bank) == 233 and len({r["target"] for r in bank}) == 233, "Wrong bank domain")
    require(all(r["target"].startswith(PREFIX) and not r["inputSha256"] for r in bank), "Non-bank/replacement target")
    require(bank == [r for r in receipt["newFiles"] if r["target"].startswith(PREFIX)], "Projection differs from real receipt")
    original_rows = [r for r in read(bundle / "new-files.json") if r["target"].startswith(PREFIX)]
    require(recipe["restorationManifest"] == [{k: r[k] for k in ("target", "source", "sha256", "sourceCommit", "version")}
                                               for r in original_rows], "Restoration manifest differs from sealed bundle")
    require({r["target"]: (r["sha256"].lower(), r["sourceCommit"], r["version"]) for r in bank}
            == {r["target"]: (r["sha256"].lower(), r["sourceCommit"], r["version"]) for r in original_rows},
            "Restoration domain/identity differs from withdrawal")
    projection = dict(recipe["withdrawalProjection"], game=str(game))
    save(out / "DERIVED_WITHDRAWAL_NOT_HISTORICAL_RECEIPT.json", projection)
    restore_rows = [dict(row, source=str(bundle / row["source"])) for row in recipe["restorationManifest"]]
    restore = out / "restore-bundle"
    restore.mkdir()
    save(restore / "new-files.json", restore_rows)
    expected = {"Game": str(game), "Rows": [{"Target": str(game / r["target"]), "Before": None,
                                              "Candidate": r["sha256"].upper()} for r in restore_rows]}
    save(out / "RESTORE_EXPECTED_TARGETS.json", expected)
    record = {"state": "PREPARED_NOT_EXECUTED", "launchesRequested": 0, "trials": [],
              "runtimeSource": recipe["runtimeSource"], "derivedProjection": True,
              "measurementsClaimed": False, "restoration": None, "errors": []}
    save(out / "RESULT.json", record)
    if not args.execute:
        print("Metadata prepared only; no game, installer, ABI build or live write executed.")
        return
    require(args.ref and re.fullmatch(r"[0-9a-f]{40}", args.ref), "--execute requires a full committed --ref")
    family = "runtime/cataphract-test/benchmark"
    for command in (["git", "diff", "--quiet", args.ref, "--", family],
                    ["git", "diff", "--quiet", "--cached", args.ref, "--", family]):
        require(subprocess.run(command, cwd=REPO).returncode == 0, "Recipe differs from selected commit")
    # The existing ABI helpers build incrementally. Keep their settings in children.
    env = dict(os.environ, DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_GENERATE_ASPNET_CERTIFICATE="false")
    env["PATH"] = str(args.pwsh.resolve().parent) + os.pathsep + env.get("PATH", "")
    sys.path.insert(0, str(REPO / "tools/abi"))
    import install_abi_migration as installer
    harness = game / recipe["harness"]["directory"]
    require(sha(harness / "ByzantineSelfTest.dll") == recipe["harness"]["sha256"], "Harness changed")
    require(sha(harness / "info.json") == recipe["harness"]["infoSha256"], "Harness info changed")
    require(sha(game / "BepInEx/plugins/000shcdese/SHCDESE.dll") == recipe["seSha256"], "SE changed")
    installer.game_closed()
    installer.no_other_installer()
    baseline = installer.inventory(game, {r["target"] for r in bank})
    save(out / "PROTECTED_BEFORE.json", baseline)
    for row in recipe["protectedCatFiles"]:
        require(sha(game / row["target"]) == row["sha256"], "Protected Cat file changed")
    def frozen_dependencies():
        for rel, expected_hash in recipe["installedBaseline"]["dependencyPins"].items():
            if rel == "BepInEx/plugins/ByzantineCataphractTest/ByzantineCataphractTest.dll":
                expected_hash = recipe["runtimeDll"]
            require(sha(game / rel) == expected_hash.lower(), "Installed dependency changed: " + rel)
        for rel, expected_hash in recipe["installedBaseline"]["configs"].items():
            require(sha(game / "BepInEx/config" / rel) == expected_hash.lower(), "Installed config changed: " + rel)
    frozen_dependencies()

    def command(argv, name):
        with (out / (name + ".log")).open("xb") as log:
            process = subprocess.Popen([str(x) for x in argv], cwd=REPO, env=env,
                                       stdout=log, stderr=subprocess.STDOUT,
                                       creationflags=subprocess.CREATE_NO_WINDOW)
            record["activeHelper"] = {"pid": process.pid, "name": name, "argv": [str(x) for x in argv]}
            save(out / "RESULT.json", record)
            # Never kill an installer during a file operation. On timeout retain
            # its PID; recovery refuses the competing installer/lock and reports pending.
            result = process.wait(timeout=300)
            record["activeHelper"] = None
        return result

    def protected():
        installer.game_closed()
        installer.no_other_installer()
        require(not installer.install_lock.paths(str(game))[0].exists(), "Install lock held; no competing operation")
        require(installer.inventory(game, {r["target"] for r in bank}) == baseline, "Protected cohort changed")
        frozen_dependencies()

    def missing():
        absent = []
        root = game / PREFIX
        parents = {game, game / "BepInEx", game / "BepInEx/plugins", root.parent, root}
        for row in bank:
            path = game / row["target"]
            require(path.resolve().is_relative_to(root.resolve()), "Target resolves outside exact bank")
            parents.update(p for p in path.parents if p.is_relative_to(root))
        for parent in parents:
            if os.path.lexists(parent):
                attributes = parent.lstat().st_file_attributes
                require(parent.is_dir() and not attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT,
                        "Nonordinary/reparse bank parent refused")
        for path in root.rglob("*"):
            require(not path.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT, "Reparse bank entry refused")
        actual = {p.relative_to(game).as_posix() for p in root.rglob("*") if p.is_file()}
        require(actual <= {r["target"] for r in bank}, "Unexpected bank file; preserve foreign data")
        for row in bank:
            path = game / row["target"]
            require(not path.is_symlink() and not path.is_junction(), "Linked bank target refused")
            if not path.exists():
                absent.append(row["target"])
            else:
                require(path.is_file() and sha(path) == row["sha256"].lower(), "Foreign bank bytes; recovery blocked")
        return set(absent)

    def storage(name):
        tool = REPO.parent / ".storage-maintenance/Invoke-AIStorageMaintenance.ps1"
        require(command([args.pwsh, "-NoProfile", "-NonInteractive", "-File", tool, "-Mode", "FreeSpace",
                         "-ProtectPath", out, "-RequiredGiB", "2"], name) == 0, "200 GiB plus peak storage guard refused")

    def runner_argv(kind, evidence):
        argv = [args.pwsh, "-NoProfile", "-NonInteractive", "-File", REPO / "tools/selftest/run_headless.ps1",
                "-GamePath", game, "-PluginBuild", harness, "-Scenario", "S0" if kind == "g0" else "S1",
                "-TimeoutSeconds", "480", "-MinFreeDiskGB", "202", "-WorkLogClaim", args.claim,
                "-Session", "cat-paired-png-dds", "-EvidenceRoot", evidence]
        return argv + (["-GraphicsStartup"] if kind == "g0" else [])

    def wait_closed(evidence):
        deadline = time.monotonic() + 900
        while time.monotonic() < deadline:
            folders = list(evidence.glob("run-*"))
            require(len(folders) <= 1, "Ambiguous trial directory")
            if folders and (folders[0] / "overall.txt").exists():
                try:
                    state = read(folders[0] / "run-state.json")
                except (FileNotFoundError, json.JSONDecodeError):
                    state = None
                if state and state["Phase"] == "done":
                    return folders[0], state
            time.sleep(1)
        raise RuntimeError("Runner closure deadline; preserve state, no process termination or next trial")

    def trial(route, kind):
        protected()
        require(len(missing()) == (233 if route == "png" else 0), "Wrong bank route")
        evidence = out / (route + "_" + kind)
        argv = runner_argv(kind, evidence)
        # No game starts on refusal. In particular, never wait in PNG for S1 RAM.
        require(command(argv + ["-DryRun"], route + "_" + kind + "_preflight") == 0,
                route + " " + kind + " preflight refused; restore DDS immediately")
        observer = None
        stream = None
        try:
            if kind == "g0":
                evidence.mkdir()
                collector = [args.pwsh, "-NoProfile", "-NonInteractive", "-File", REPO / "tools/selftest/collect_memory.ps1",
                             "-Repo", REPO, "-GamePath", game, "-EvidenceRoot", evidence, "-Phase",
                             "before" if route == "png" else "after", "-Ordinal", "1", "-Mode", "G0",
                             "-MaxWaitSeconds", "900", "-ExpectedSeSHA256", recipe["seSha256"], "-HarnessPath",
                             harness / "ByzantineSelfTest.dll", "-ExpectedHarnessSHA256", recipe["harness"]["sha256"]]
                stream = (out / (route + "_collector.log")).open("xb")
                observer = subprocess.Popen([str(x) for x in collector], cwd=REPO, env=env, stdout=stream,
                                            stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
                deadline = time.monotonic() + 30
                while not (evidence / "measurement/source-before.json").exists():
                    require(observer.poll() is None and time.monotonic() < deadline, "Collector failed before launch")
                    time.sleep(.2)
            require(record["launchesRequested"] < 4, "Four-launch limit")
            record["launchesRequested"] += 1
            save(out / "RESULT.json", record)
            require(command(argv + ["-Detach"], route + "_" + kind + "_dispatch") == 0, "Runner dispatch refused")
            run, state = wait_closed(evidence)
            overall = (run / "overall.txt").read_text(encoding="utf-8-sig").splitlines()[0]
            record["trials"].append({"route": route, "kind": kind, "run": str(run), "overall": overall,
                                     "peakWs": state["PeakWs"], "peakJobWs": state["PeakJobWs"], "peakCommit": state["Peak"]})
            save(out / "RESULT.json", record)
            require(state["GameExitCode"] == 0 and state["MemoryFloor"] is None and state["Verified"]
                    and state["LockReleased"] and len(state["StepsDone"]) == 6 and state["WindowHits"] == 0,
                    "Incomplete/unsafe runner lifecycle; raw verdict retained")
            for key in ("StepFailures", "StepsSkipped", "Outside", "OutsideRels", "HashDiff", "ListDiff", "CrashFailed"):
                require(state[key] == [], "Runner restoration failed: " + key)
            require(all(a["Ok"] and not a["Outside"] for a in state["RestoreActions"]), "Restore action failed")
            if kind == "g0":
                capture = read(run / "graphics-capture.json")
                require(capture["GraphicsErrors"] == [], "Graphics errors; stop observations")
                require([exception_template(r["Text"]) for r in capture["UnityExceptionBlocks"]]
                        == recipe["knownG0ExceptionTemplates"], "Changed Unity exception evidence; stop observations")
            allowed_runner_failures = ("No exception with a Byzantine frame in unity.log:",
                                       "No Unity exception block during G0:") if kind == "g0" else ()
            require(all(not r.startswith("FAIL [runner]") or any(r.startswith("FAIL [runner] " + name)
                        for name in allowed_runner_failures) for r in state["Runner"]), "New runner failure; stop observations")
            # Raw Animals/PERF/known BR failures remain FAIL, never converted to QA PASS.
            rows = [json.loads(line) for line in (run / "result.jsonl").read_text(encoding="utf-8").splitlines()]
            ends = [r for r in rows if r.get("type") == "end"]
            require(len(ends) == 1 and ends[0]["required_skip"] == 0 and not ends[0]["incomplete"], "Incomplete driver END")
            for row in rows:
                if row.get("type") == "check" and row.get("status") == "FAIL":
                    allowed = row.get("name") == "S1 PERF-02 placement stall [batch-mode subset]"
                    if row.get("name") == "Byzantine/companion sources logged no Error/Fatal line":
                        allowed = row.get("detail", "").startswith("1 line(s), verbatim:") and "ANIMALS_REFUSED unreviewed SE binary" in row["detail"]
                    require(allowed, "New driver failure; preserve and stop")
            if observer:
                require(observer.wait(timeout=60) in (0, 3), "Collector failed")
                data = read(evidence / "measurement/MEASUREMENT.json")
                require(data["measurementDataComplete"] and data["sourceStable"] and data["error"] is None,
                        "Incomplete G0 measurement")
            protected()
        finally:
            if observer:
                if observer.poll() is None:
                    # Read-only observer only; never stop the maintained runner/game here.
                    observer.terminate()
                    observer.wait(timeout=10)
                observer.__exit__(None, None, None)
            if stream:
                stream.close()

    def restore_dds():
        protected()
        absent = missing()
        if absent:
            storage("restore_storage")
            # Subset only handles a partially completed withdrawal. Never replace extant bytes.
            rows = [r for r in restore_rows if r["target"] in absent]
            save(restore / "new-files.json", rows)
            save(out / "RESTORE_EXPECTED_TARGETS.json", {"Game": str(game), "Rows": [r for r in expected["Rows"]
                                                        if Path(r["Target"]).relative_to(game).as_posix() in absent]})
            require(command([sys.executable, "-E", "-s", "-B", REPO / "tools/abi/install_abi_migration.py", "--game", game,
                             "--bundle", restore, "--expected-targets", out / "RESTORE_EXPECTED_TARGETS.json",
                             "--receipt-dir", out / "restore-receipts"], "restore_install") == 0, "DDS restoration installer failed")
        require(not missing(), "DDS bank restoration incomplete")
        protected()
        record["restoration"] = "EXACT_233_DDS_PRESENT_PROTECTED_COHORT_UNCHANGED"

    primary = None
    try:
        require(not missing(), "Start requires exact full DDS bank")
        storage("initial_storage")
        # Prove both modes eligible before withdrawal; runner repeats before each real dispatch.
        for kind in ("g0", "s1"):
            require(command(runner_argv(kind, out / ("initial_" + kind)) + ["-DryRun"], "initial_" + kind) == 0,
                    "Initial runner admission refused; no bank withdrawal")
        for row in restore_rows:
            require(sha(row["source"]) == row["sha256"].lower(), "Sealed restoration asset changed")
        require(command([sys.executable, "-E", "-s", "-B", REPO / "tools/abi/rollback_abi_migration.py", "--receipt",
                         out / "DERIVED_WITHDRAWAL_NOT_HISTORICAL_RECEIPT.json"], "withdraw") == 0, "Bank withdrawal failed")
        require(len(missing()) == 233, "Whole bank was not withdrawn")
        trial("png", "g0")
        trial("png", "s1")
    except BaseException as error:
        primary = error
        record["errors"].append(repr(error))
    finally:
        try:
            restore_dds()
        except BaseException as recovery:
            record["errors"].append("RECOVERY_BLOCKED: " + repr(recovery))
            record["restoration"] = "PENDING_DO_NOT_HAND_BACK"
            primary = primary or recovery
        record["state"] = "STOPPED" if primary else "PNG_OBSERVATIONS_CLOSED_DDS_RESTORED"
        save(out / "RESULT.json", record)
    if primary:
        raise SystemExit("Stopped; inspect RESULT.json and preserved tool receipts. " + repr(primary))
    try:
        trial("dds", "g0")
        trial("dds", "s1")
        record["state"] = "OBSERVATIONS_CLOSED_RAW_QA_VERDICTS_RETAINED"
    except BaseException as error:
        record["state"] = "DDS_OBSERVATIONS_STOPPED"
        record["errors"].append(repr(error))
        raise
    finally:
        # DDS already restored before these trials; repeat exact final-state verification.
        try:
            restore_dds()
        except BaseException as recovery:
            record["state"] = "RECOVERY_PENDING_DO_NOT_HAND_BACK"
            record["errors"].append(repr(recovery))
            raise
        finally:
            save(out / "RESULT.json", record)


if __name__ == "__main__":
    main()
