"""One historical Cataphract catalogue film with scoped native admission."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import run_tiny_render_stage as stage
from catalogue_slice_probe import gpu_entry_check
from frozen_packed_payload import FILM_PAYLOAD_MODES
from hybrid_batch_probe import pin_sources, source_paths

HERE, ROOT, WORK, GIB = stage.HERE, stage.ROOT, stage.WORK, stage.GIB
WORKER = HERE / "catalogue_slice_probe.py"
WORKER_SHA = "70b06cd460004fc398177849a01fb56f173c20054de6bf753382294e7dde77e5"
ARCHIVE = WORK / "full_catalogue_20261104T201802Z/numeric"
HISTORICAL = WORK / "root/LATEST_ACTOR_SLICE.json"
HISTORICAL_SHA = "ca9916b43d6fe96a608ed2154508d358db0441bdc5b9232da7fcb255a560e5c4"
HISTORICAL_FILM = WORK / "actor_slice_20261105T032401Z/numeric/CATALOGUE_SLICE.json"
HISTORICAL_FILM_SHA = "245f843a1087f209faafaff4c80b7cd94f9dd0f89d1ce295a9c4f95224454188"
TINY_RESULT = HERE / "resume_20261208/TINY_CPU_RENDER_RESULT.json"
TINY_SHA = "966e39dcfe08033d5f185bb874293af05851e7b1dabf248e40eb7a3276552d3e"
STAGE_HELPER_SHA = "819b101dfaf2092e4c1d94698b5f8466783c30aab04018f820f4e55d73dbecef"
GPU_QUERY = Path("C:/Windows/System32/nvidia-smi.exe")
GPU_QUERY_SHA = "6731036358575f3df7f74381e4e9acd35a4845025b241031fb4c5bbdc42e2488"
PYTHON_SHA = "3c48fbdcc2ed5c55290e39bef50bd6b1da76f43f3069a4a2624d0b8876a605f5"
JOB, RESIDENT, DEADLINE = 21 * GIB // 4, 3 * GIB, 300
CONTROLLER, ADMISSION_RESIDENT, ADMISSION_COMMIT = GIB // 4, 7 * GIB // 2, 11 * GIB // 2
need = stage.need


def admission(probe, windows):
    sample = probe.snapshot()
    census = windows.processes()
    need(sample["scopeProcessCount"] >= 100 and len(census) >= 100
         and abs(len(census) - sample["scopeProcessCount"]) <= 16,
         "Full host process census unavailable")
    reason, reserve = stage.supervise.resource_safety.DesktopReservePolicy().reason(
        sample, time.perf_counter(), resident=ADMISSION_RESIDENT, budget=ADMISSION_COMMIT,
        admission=True)
    return dict(memory=sample, conflicts=stage.supervise.legacy.conflicts(census),
                reason=reason, reserve=reserve)


def qualified_inputs(source):
    paths = source_paths() + [HERE / name for name in (
        "run_actor_film_stage.py", "run_tiny_render_stage.py", "catalogue_slice_probe.py",
        "output_census.py", "catalogue_gpu_probe.py", "catalogue_snapshot.py", "catalogue_pool.py",
        "catalogue_thread_role.py", "frozen_catalogue.py", "frozen_pose.py",
        "frozen_shader_fields.py", "frozen_packed_payload.py",
        "pool_readback.py", "cycles_readback.py", "cycles_callback_probe.py", "shield_frozen_render.py",
        "gpu_safety_probe.py", "resource_safety.py", "work_envelope.py", "catalogue_film_scope.py",
        "supervise.py")] + [stage.supervise.SPEED / "profile_run.py", TINY_RESULT]
    pins = {}
    for path, expected in ((WORKER, WORKER_SHA), (TINY_RESULT, TINY_SHA),
                           (HERE / "run_tiny_render_stage.py", STAGE_HELPER_SHA),
                           (HISTORICAL, HISTORICAL_SHA), (HISTORICAL_FILM, HISTORICAL_FILM_SHA),
                           (GPU_QUERY, GPU_QUERY_SHA), (Path(sys.executable), PYTHON_SHA),
                           (Path(stage.supervise.support.BLENDER), stage.BLENDER_SHA)):
        need(stage.file_sha(path) == expected, "Qualified input changed: " + str(path))
        pins[path] = expected
    historical_helpers = json.loads(HISTORICAL_FILM.read_bytes())["source_files"]
    need(len(historical_helpers) == 92, "Historical executed helper inventory changed")
    paths.extend(ROOT / relative for relative in historical_helpers)
    done = pin_sources(source, paths=sorted(set(paths)))
    pins.update({ROOT / relative: entry["sha256"] for relative, entry in done.items()})
    original = json.loads(HISTORICAL.read_bytes())
    archived = {Path(path): digest for path, digest in original["sourcePins"].items()
                if Path(path).parent == ARCHIVE}
    need(len(archived) == 12 and set(ARCHIVE.iterdir()) == set(archived),
         "Exact sealed actor archive membership changed")
    for path, expected in archived.items():
        need(path.is_file() and not path.is_symlink() and stage.file_sha(path) == expected,
             "Sealed actor input changed: " + str(path))
    pins.update(archived)
    return pins


def released_hold(source, review_hash, payload_mode):
    need(payload_mode in FILM_PAYLOAD_MODES, "Select one exact film payload policy")
    envelope = dict(schema="cat-actor-single-film-work-envelope/1", stage="actor-single-film",
        maxJobBytes=JOB, maxResidentBytes=RESIDENT, maxTimeoutSeconds=DEADLINE,
        blenderThreads=2, cyclesAllocationLog=True,
        allowedWorkers=[dict(path=WORKER.relative_to(ROOT).as_posix(), sha256=WORKER_SHA)])
    scoped = dict(schema="cat-export-resource-safety-hold/1", active=False, authoritySource=source,
        priorHoldSha256=stage.HOLD_SHA, safetyReviewSha256=review_hash, workEnvelope=envelope,
        filmPayloadVerification=payload_mode,
        reason="One original phase96 film, first 11 views, using the sealed approved snapshot.",
        recordedUtc=datetime.now(timezone.utc).isoformat())
    stage.supervise.resource_safety.load_work_envelope(scoped)
    return stage.json_bytes(scoped)


def run_stage(source, probe, windows, run, control, restrictive, scoped, pins):
    markers = {path: path.read_bytes() for path in stage.MARKERS}
    need(all(json.loads(raw)["state"] == "CLOSED" for raw in markers.values()),
         "Unclosed native owner marker")
    samples = []
    for _ in range(3):
        sample = admission(probe, windows)
        need(not sample["conflicts"] and sample["reason"] is None, "Actor admission deferred")
        samples.append(sample)
        time.sleep(.25)
    gpu = gpu_entry_check()
    need(gpu["executable"]["sha256"] == GPU_QUERY_SHA, "GPU query executable changed")

    control.mkdir(exist_ok=False)
    temporary = control / "temp"
    temporary.mkdir()
    (control / "HOLD_BEFORE.json").write_bytes(restrictive)
    (control / "HOLD_SCOPED.json").write_bytes(scoped)
    environment = dict(os.environ, TEMP=str(temporary), TMP=str(temporary),
        PYTHONDONTWRITEBYTECODE="1", OMP_NUM_THREADS="2", OPENBLAS_NUM_THREADS="1",
        MKL_NUM_THREADS="1", NUMEXPR_NUM_THREADS="1", CYCLES_CONCURRENT_STATES_FACTOR="0.25",
        DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_GENERATE_ASPNET_CERTIFICATE="false")
    command = [sys.executable, "-B", str(HERE / "supervise.py"), "--run-root", str(run),
        "--worker", str(WORKER), "--job-gib", "5.25", "--resident-gib", "3",
        "--blender-threads", "2", "--timeout", "300", "--cycles-allocation-log", "--",
        "--source-ref", source, "--out", str(run / "numeric"), "--scratch", str(control / "scratch")]
    (control / "LAUNCH.json").write_bytes(stage.json_bytes(dict(argv=command, source=source,
        admission=samples, gpu=gpu, inputPins={str(path): digest for path, digest in pins.items()})))
    marker = dict(state="ACTIVE", run=str(run), sourceRef=source, ownerPid=os.getpid(),
                  role="actor-single-film", timeoutSeconds=DEADLINE)
    lease = stage.json_bytes(marker)
    child = watchdog = None
    owns_marker = closed = restored = False
    reason = error = None
    began = time.perf_counter()
    try:
        sample = admission(probe, windows)
        need(not sample["conflicts"] and sample["reason"] is None, "Actor admission changed")
        need(all(path.read_bytes() == raw for path, raw in markers.items()),
             "Native owner markers changed at admission")
        stage.replace_exact(stage.FREEZE, markers[stage.FREEZE], lease)
        owns_marker = True
        stage.replace_exact(stage.HOLD, restrictive, scoped)
        with (control / "SUPERVISOR.log").open("xb") as log:
            child = subprocess.Popen(command, cwd=ROOT, env=environment, stdin=subprocess.DEVNULL,
                stdout=log, stderr=subprocess.STDOUT, creationflags=stage.CREATION_FLAGS)
            cancellation = stage.supervise.resource_safety.OwnedJobCancellation(child.kill)
            watchdog = stage.supervise.resource_safety.ProgressWatchdog(
                cancellation, began + 320, clock=time.perf_counter)
            watchdog.start()
            while child.poll() is None:
                sample = probe.snapshot()
                counters = windows.counters(child)
                reason, _ = stage.supervise.resource_safety.DesktopReservePolicy().reason(
                    sample, time.perf_counter())
                if child.poll() is not None:
                    break
                if (sample["scopeProcessCount"] < 100 or not counters
                        or max(counters.values()) > CONTROLLER):
                    reason = "Supervisor resource scope or usage out of bounds"
                if stage.HOLD.read_bytes() != scoped or stage.FREEZE.read_bytes() != lease:
                    reason = "Actor stage authority changed"
                if reason or watchdog.heartbeat():
                    reason = reason or watchdog.reason
                    cancellation.close()
                    break
                time.sleep(.1)
            child.wait(timeout=3)
    finally:
        try:
            if watchdog is not None:
                reason = reason or watchdog.reason
                try:
                    if not watchdog.stop():
                        error = "Outer watchdog did not stop"
                except Exception as exc:
                    error = repr(exc)
            if child is not None and child.poll() is None:
                child.kill()
                child.wait(timeout=3)
            receipt = run / "SUPERVISION.json"
            supervisor = json.loads(receipt.read_bytes()) if receipt.is_file() else None
            census = windows.processes()
            closed = child is None or (len(census) >= 100 and stage.closed_child(supervisor, census))
        except Exception as exc:
            error = " / ".join(filter(None, (error, repr(exc))))
        finally:
            if owns_marker and stage.HOLD.read_bytes() == scoped:
                stage.replace_exact(stage.HOLD, scoped, restrictive)
                restored = stage.HOLD.read_bytes() == restrictive
        if owns_marker:
            marker.update(state="CLOSED" if closed and stage.HOLD.read_bytes() == restrictive
                else "INTERRUPTED_CLOSURE_PENDING", closureVerified=closed)
            stage.replace_exact(stage.FREEZE, lease, stage.json_bytes(marker))
        if child is not None:
            child._handle.Close()
        changed = [str(path) for path, digest in pins.items() if stage.file_sha(path) != digest]
        outcome = dict(run=str(run), restored=restored, closureVerified=closed, reason=reason,
            error=error, changedInputs=changed, seconds=time.perf_counter() - began,
            supervisorExit=None if child is None else child.returncode, installed=False)
        (control / "OUTCOME.json").write_bytes(stage.json_bytes(outcome))
        print(json.dumps(outcome), flush=True)
    need(restored and closed and not changed and not reason and not error and child.returncode == 0,
         "Scoped actor film did not close successfully")
    film = json.loads((run / "numeric/CATALOGUE_SLICE.json").read_bytes())
    need(film["complete"] is True and film["phase"] == 96 and film["expected_views"] == 11
         and film["render_calls"] == 1 and film["native_sampling"]["verified"] is True
         and film["source_ref"] == source and film["complete_bank"] is False
         and film["film_payload_verification"] == json.loads(scoped)["filmPayloadVerification"],
         "One actual approved actor film did not pass")


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--preflight", action="store_true")
    parser.add_argument("--source")
    parser.add_argument("--review", type=Path)
    parser.add_argument("--payload-mode", choices=FILM_PAYLOAD_MODES)
    args = parser.parse_args()
    probe, windows = stage.supervise.MemoryProbe(), stage.supervise.legacy.Windows()
    if args.preflight:
        print(json.dumps(admission(probe, windows)))
        return
    source = args.source
    need(source is not None and len(source) == 40 and all(c in "0123456789abcdef" for c in source)
         and args.review is not None and args.payload_mode is not None,
         "Exact committed source, film payload mode and independent review required")
    review_bytes = args.review.read_bytes()
    review = json.loads(review_bytes)
    need(review.get("approved") is True and review.get("stage") == "actor-single-film"
         and review.get("filmPayloadVerification") == args.payload_mode
         and review.get("sourceRef") == source
         and review.get("launcherSha256") == stage.file_sha(Path(__file__))
         and review.get("stageHelperSha256") == STAGE_HELPER_SHA
         and review.get("workerSha256") == WORKER_SHA
         and review.get("supervisorSha256") == stage.file_sha(HERE / "supervise.py")
         and review.get("holdSha256") == stage.HOLD_SHA
         and review.get("gpuQuerySha256") == GPU_QUERY_SHA, "Independent review binding differs")
    restrictive = stage.HOLD.read_bytes()
    need(stage.sha(restrictive) == stage.HOLD_SHA and json.loads(restrictive)["active"] is True,
         "Desktop safety incident authority changed")
    pins = qualified_inputs(source)
    native_helpers = {name: pins[HERE/name] for name in (
        "frozen_packed_payload.py", "frozen_shader_fields.py", "frozen_catalogue.py", "variant_materials.py")}
    need(review.get("packedWitnessSourceSha256") == native_helpers,
         "Independent review does not bind the exact packed texture witness and its consumers")
    scoped = released_hold(source, stage.sha(review_bytes), args.payload_mode)
    run = WORK / ("actor_film_stage_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    control = WORK / "root" / run.name
    storage = ROOT.parent / ".storage-maintenance/ai_storage_maintenance.py"
    subprocess.run([sys.executable, "-B", str(storage), "--mode", "FreeSpace",
        "--protect-path", str(run), "--required-gib", "1.5"], timeout=15, check=True,
        creationflags=stage.CREATION_FLAGS)
    with stage.LOCK.open("x", encoding="utf8") as lock:
        lock.write(str(os.getpid()))
        lock.flush()
        try:
            run_stage(source, probe, windows, run, control, restrictive, scoped, pins)
        finally:
            ownership = os.fstat(lock.fileno())
            lock.close()
            live = stage.LOCK.stat()
            if (live.st_dev, live.st_ino) == (ownership.st_dev, ownership.st_ino):
                stage.LOCK.unlink()


if __name__ == "__main__":
    main()
