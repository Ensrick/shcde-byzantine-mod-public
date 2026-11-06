"""Finite CPU production-C# comparison of two fixed phase96 color cases.

No Blender/game/GPU/assets are loaded. The unchanged comparator receives two
complete640-packet manifests; companions and fresh coverage are explicit.
Only the reviewed fixed Python supervisor role may release this worker.
"""
import argparse
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = ROOT / "_work/cataphract-fast-export-20261102"
sys.path.insert(0, str(HERE))
import quality_case_recipe
assert Path(quality_case_recipe.__file__).resolve() == HERE/"quality_case_recipe.py"
QualityCaseRecipe = quality_case_recipe.QualityCaseRecipe
MAX_JOB_BYTES = RESIDENT_BYTES = 2**29
MAX_SECONDS, MAX_REPORT_BYTES, MAX_OUTPUT_BYTES = 75., 2**20, 64*2**20
ACTION, PHASE = "lance_walk", 96
SCENARIOS = [dict(action=ACTION, phases=[PHASE], width=384, height=384, groundY=240)]
CORES = tuple("core_"+s+"_"+f+b for s in ("lamellar", "scale")
    for f in ("fire_gilded", "steel") for b in ("", "_black"))
FRESH = tuple((7, p) for p in CORES) + tuple((0, p) for p in CORES[:3])
PRODUCTION_SOURCE = "b3b3269eddacc85091784d0eda7616125e156d7b"
PRODUCTION_HASHES = dict(
    **{"NativeLayer.cs": "9b6c8352512b09078f789847b6c603517484b13027b65e9223c0e415bb17463b",
       "NativeAssets.cs": "3c9083e78e8c5259beb858c13566295a59df05c1ba156574d5852677b2db45a0",
       "AppearanceState.cs": "1a049db7494c380338d42ecc06a121c9ea761df4d9a3c80c4c40b705552fc2c7"})
PROVIDERS = {
    "fresh": (WORK / "actor_slice_20261105T032401Z/numeric/CATALOGUE_SLICE.json", "245f843a1087f209faafaff4c80b7cd94f9dd0f89d1ce295a9c4f95224454188"),
    "baseline": (WORK / "full_cached_bookend_20261103T112801Z/numeric/MANIFEST.json", "4b028da94a8bad9846abfe50c1dc5629ace6db12cfba8c209c7f49f5a005c5fb"),
    "bank": (WORK / "bank_reference_lance_walk96_20261103/manifest.json", "6924e2031bf9aa6e647e901f976f71937cda800c96331faed45127d9e6605765"),
    "bank_receipt": (WORK / "bank_reference_lance_walk96_20261103/REFERENCE_RECEIPT.json", "fec60db9b0b107f4091233849469ea3943d38394c4f894d173ae066220f0d0e8"),
    "supervision": (WORK / "actor_slice_20261105T032401Z/SUPERVISION.json", "b0df52c44c0901e02e773a573da811ba91ccc0eb12af751280d7a2ca18b3a054")}
COMPARISON = ROOT / "runtime/cataphract-low-memory-pilot-20261029/comparison"
DLL = COMPARISON / "bin/Release/net9.0/Comparator.dll"
DOTNET = Path("C:/Program Files/dotnet/dotnet.exe")
TOOL_PINS = {DOTNET: (167208, "cbb1746f9b08dd9825129d451d99869e84e9024e62c804dede22c9fb61e0291d"),
    DLL: (109568, "6d64b96ecfd58b6e46ba0ecb18df580b78fa0f1a57a76d3048f403351949c562"),
    DLL.with_suffix(".deps.json"): (422, "3a8d541a21eb93317a393c18813e34e0575f509d23628c0f3cf08d913c81efff"),
    DLL.with_suffix(".runtimeconfig.json"): (340, "3c0bf772b95c93363a0a14e5df78e4ec408c90f04cb7103205af97b2d276fab0")}
RUNTIME_PINS = {"host/fxr/10.0.8": (1, 379728, "4866ed8b8843d55b453d3a4d2612aadc7e93777749a545d67698e42a3f4b514e"),
    "shared/Microsoft.NETCore.App/9.0.13": (186, 77445858, "80d698521cbb3e7fe3edf36fdcd15acb8b123a5f7626e2302da2df960ef5ebd0")}


def need(value, message):
    if not value: raise RuntimeError(message)


def file_sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        while block := stream.read(2**20): h.update(block)
    return h.hexdigest()


def unique(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, "Duplicate JSON field")
        result[key] = value
    return result


def read_json(path, limit=MAX_REPORT_BYTES):
    with Path(path).open("rb") as stream: raw = stream.read(limit+1)
    need(len(raw) <= limit, "Bounded JSON extent exceeded")
    return parse_json(raw)


def parse_json(raw):
    return json.loads(raw, object_pairs_hook=unique,
        parse_constant=lambda value: (_ for _ in ()).throw(ValueError("Nonfinite JSON")))


def publish(path, value):
    raw = (json.dumps(value, indent=2, allow_nan=False)+"\n").encode()
    need(len(raw) <= MAX_REPORT_BYTES, "Bounded quality receipt exceeded")
    with Path(path).open("xb") as stream: stream.write(raw); stream.flush(); os.fsync(stream.fileno())


def checked_packet(root, row):
    name = row["file"]
    need(type(name) is str and not Path(name).is_absolute(), "Relative provider packet path required")
    reject_reparse(root/name)
    path = (root/name).resolve()
    need(path.is_relative_to(root.resolve()) and path.is_file(), "Provider path escapes/missing")
    need(type(row["bytes"]) is int and 8 <= row["bytes"] <= 256*2**10
        and path.stat().st_size == row["bytes"] and file_sha(path) == row["sha256"], "Provider packet size/SHA changed")
    return path


def reject_reparse(path):
    for item in (path, *path.parents):
        if item.exists():
            value = item.lstat()
            need(not stat.S_ISLNK(value.st_mode) and not getattr(value, "st_file_attributes", 0) & 0x400,
                "Reparse/symlink boundary forbidden for shared input/output")


class SharedPacketLinks:
    """Actual filesystem boundary; it changes no shared file attributes."""
    def link(self, source, target):
        reject_reparse(source)
        need(source.stat().st_dev == target.parent.stat().st_dev, "Hardlinks require same actual volume; no copy fallback")
        os.link(source, target)
        need(os.path.samefile(source, target) and target.stat().st_nlink >= 2, "Actual shared file ID/link proof failed")


class PacketOverlay:
    """Detached complete domain; data providers are fixed by production main."""
    def __init__(self, providers=PROVIDERS, *, links=None, recipe=None):
        self.recipe = recipe
        self.providers = dict(providers) if recipe is None else recipe.providers(providers)
        self.proofs, self.files, self.left, self.right = {}, {}, {}, {}
        self.receipt_sizes = {}
        self.links = SharedPacketLinks() if links is None else links

    @property
    def coverage(self):
        if self.recipe is not None: return self.recipe.coverage
        return dict(fresh_color_packets=11, reused_color_packets=581, reused_shadow_packets=48,
            reused_companions=629, fresh_faces=[0, 7], fresh_shadow_packets=0, total_packet_pairs=640,
            total_compositions=13248, fresh_influenced_compositions=2346, companion_only_compositions=10902)

    def load(self, checkpoint=lambda: None):
        data = {}
        if self.recipe is not None:
            self.recipe.bookend(); self.proofs[str(self.recipe.recipe_path)] = self.recipe.recipe_sha256
        for name, (path, digest) in self.providers.items():
            checkpoint(); reject_reparse(path)
            limit = 2*MAX_REPORT_BYTES if name == "fresh" and self.recipe is not None and self.recipe.full_color else MAX_REPORT_BYTES
            with path.open("rb") as stream: raw = stream.read(limit+1)
            need(0 < len(raw) <= limit and hashlib.sha256(raw).hexdigest() == digest, "Pinned input receipt changed: "+name)
            data[name] = parse_json(raw); self.receipt_sizes[str(path)] = len(raw)
            self.proofs[str(path)] = digest
        fresh, baseline, bank, receipt, supervision = (data[k] for k in
            ("fresh", "baseline", "bank", "bank_receipt", "supervision"))
        need(self.recipe is not None or (fresh["schema"] == "cat-catalogue-single-film/1" and fresh["complete"] is True
            and fresh["experiment_complete"] is True and fresh["quality_equivalence_verified"] is False
            and fresh["complete_phase"] is False and fresh["phase"] == PHASE
            and fresh["selected_plan_indices"] == [0] and fresh["render_calls"] == 1),
            "Closed first-film diagnostic required")
        need(all(fresh[k]["complete"] is True for k in ("backend", "pool_cleanup", "source_cleanup"))
            and fresh["pool_cleanup"]["remaining_owned_ids"] == 0
            and fresh["source_cleanup"]["native_owner"]["all_main_ids_users_and_incoming_exact"] is True
            and fresh["source_cleanup"]["native_owner"]["original_context_exact"] is True,
            "Fresh renderer/source ownership proof incomplete")
        need(supervision["schema"] == "cat-fast-pilot-supervision/1" and supervision["exitCode"] == 0
            and supervision["ownedJobCloseCompleted"] is True and supervision["cleanupErrors"] == []
            and supervision["reason"] is None and supervision["error"] is None, "Fresh native supervision not closed")
        need(baseline["schema"] == "cat-native-bounded-pool-probe/1" and baseline["complete"] is True
            and baseline["phase"] == PHASE and baseline["action"] == ACTION,
            "Pinned original full color bookend required")
        need(bank["schema"] == "cat-low-memory-packets/1" and bank["synthetic"] is False
            and bank["scenarios"] == SCENARIOS and receipt["complete"] is True
            and receipt["inputs_exact"] is True and receipt["packet_count"] == 640
            and receipt["manifest_sha256"] == self.providers["bank"][1], "Closed full reference shadow provenance required")
        fresh_rows, old_rows, bank_rows = fresh["packets"], baseline["passes"][0]["packets"], bank["packets"]
        need(self.recipe is not None or (len(fresh_rows) == fresh["expected_views"] == 11
            and tuple((r["face"], r["case"]) for r in fresh_rows) == FRESH), "Exact original eleven first-film views required")
        need(len(old_rows) == 592 and len(bank_rows) == 640, "Complete592 color /640 bank domains required")
        bank_index = {(r["face"], r["part"]): r for r in bank_rows}
        old_index = {(r["face"], r["case"]): r for r in old_rows}
        shadows = {key for key in bank_index if key[1].startswith("shadow_")}
        need(len(bank_index) == 640 and len(old_index) == 592 and len(shadows) == 48
            and set(old_index) == set(bank_index)-shadows
            and all(len({p for f, p in bank_index if f == face}) == 80 for face in range(8)), "Exact80-part/all8 domain required")
        if self.recipe is not None: self.recipe.validate(fresh, supervision, set(old_index), FRESH)
        for key, record in bank_index.items():
            checkpoint()
            need(record["action"] == ACTION and record["phase"] == PHASE and type(key[0]) is int
                and 0 <= key[0] < 8, "Bank scenario/identity differs")
            source = record if key in shadows else old_index[key]
            provider = "bank" if key in shadows else "baseline"
            need(source["phase"] == PHASE, "Reference color phase differs")
            path = checked_packet(self.providers[provider][0].parent, source)
            self.files[str(path)] = (source["bytes"], source["sha256"])
            self.left[key] = (path, dict(action=ACTION, phase=PHASE, face=key[0], part=key[1],
                file=f"p96_f{key[0]}_{key[1]}"+(".csh" if key in shadows else ".cly"),
                bytes=source["bytes"], sha256=source["sha256"]))
        self.right = dict(self.left)
        for record in fresh_rows:
            checkpoint(); key = record["face"], record["case"]
            path = checked_packet(self.providers["fresh"][0].parent, record)
            self.files[str(path)] = (record["bytes"], record["sha256"])
            row = dict(self.left[key][1], bytes=record["bytes"], sha256=record["sha256"])
            self.right[key] = (path, row)
        return self

    def bookend(self, checkpoint=lambda: None):
        if self.recipe is not None: self.recipe.bookend()
        for path, digest in self.proofs.items():
            if self.recipe is not None and path == str(self.recipe.recipe_path): continue
            checkpoint(); need(Path(path).stat().st_size == self.receipt_sizes[path] and file_sha(path) == digest,
                "Provider receipt bookend changed")
        for path, (size, digest) in self.files.items():
            checkpoint(); need(Path(path).stat().st_size == size and file_sha(path) == digest,
                "Immutable linked provider packet bookend changed")

    def materialize(self, output, checkpoint=lambda: None):
        reject_reparse(output)
        manifests = []
        links = 0
        for label, records in (("left", self.left), ("right", self.right)):
            arm = output/label; arm.mkdir()
            for source, row in records.values():
                checkpoint(); target = arm/row["file"]
                self.links.link(source, target)
                links += 1
            manifest = dict(schema="cat-low-memory-packets/1", synthetic=False, directory=str(arm.resolve()),
                scenarios=SCENARIOS, packets=[row for _, row in records.values()],
                provenance=dict(scope=self.recipe.recipe_id if self.recipe is not None else "first-film11-overlay",
                    recipe=self.recipe.identity if self.recipe is not None else None,
                    fresh_packets=self.coverage["fresh_color_packets"] if label == "right" else 0,
                    reused_companions=self.coverage["reused_companions"] if label == "right" else 640, complete_fresh_phase=False))
            path = arm/"manifest.json"; publish(path, manifest); manifests.append(path)
        self.link_receipt = dict(owned_link_names=links, shared_file_ids_verified=True, same_actual_volume=True,
            packet_payload_bytes_copied=0, source_attributes_changed=False,
            accounting="64MiB conservative sum of every linked name rounded to4KiB; shared payload counted twice, NTFS metadata not claimed zero. Launcher reserves256MiB.",
            cleanup="Unlink only these owned arm names after verified evidence delivery; preserve providers.")
        return manifests


def verify_tools(checkpoint=lambda: None):
    pins = {}
    for path, (size, digest) in TOOL_PINS.items():
        checkpoint(); need(path.stat().st_size == size and file_sha(path) == digest, "Fixed comparator/tool bytes changed")
        pins[str(path)] = digest
    need({p.name for p in DOTNET.parent.joinpath("host/fxr").iterdir() if p.is_dir()} ==
        {"10.0.8", "6.0.16", "6.0.36", "7.0.20", "8.0.21", "8.0.8", "9.0.1", "9.0.13"}, "HostFXR selection changed")
    need({p.name for p in DOTNET.parent.joinpath("shared/Microsoft.NETCore.App").iterdir()
        if p.is_dir() and p.name.startswith("9.")} == {"9.0.1", "9.0.13"}, "LatestPatch runtime selection changed")
    for rel, (count, size, digest) in RUNTIME_PINS.items():
        base = DOTNET.parent/rel; paths = sorted(base.rglob("*")); rows = []
        need(len(paths) <= 256, "Fixed runtime inventory grew")
        for path in paths:
            checkpoint(); need(path.is_file() and not path.is_symlink(), "Unexpected fixed runtime entry")
            rows.append([path.relative_to(base).as_posix(), path.stat().st_size, file_sha(path)])
        actual = hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest()
        need((len(rows), sum(r[1] for r in rows), actual) == (count, size, digest), "Fixed runtime inventory changed")
        pins[str(base)] = digest
    return pins


def child_environment():
    # No inherited startup hooks/profilers/runtime overrides; all changes child-local.
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("DOTNET_", "COREHOST_", "CORECLR_", "COMPLUS_"))}
    env.update(DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_GENERATE_ASPNET_CERTIFICATE="false",
        DOTNET_ROOT=str(DOTNET.parent), DOTNET_ROLL_FORWARD="LatestPatch", DOTNET_PROCESSOR_COUNT="1",
        DOTNET_EnableDiagnostics="0", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
    return env


def validate_comparison(report, manifests):
    need(report["schema"] == "cat-low-memory-comparison/1" and report["synthetic"] is False
        and report["actualProductionDecoderCompositorAndShadow"] is True
        and report["productionSourceCommit"] == PRODUCTION_SOURCE and report["productionSourceHashes"] == PRODUCTION_HASHES
        and report["scenarios"] == SCENARIOS and report["packetPairs"] == 640
        and report["compositions"] == 13248, "Actual unchanged full-domain production comparator proof required")
    for label, path in zip(("left", "right"), manifests):
        need(Path(report["manifests"][label]["path"]).resolve() == path.resolve()
            and report["manifests"][label]["sha256"] == file_sha(path), "Comparator manifest binding changed")
    exact = ("rawOriginExtentChanges", "rawAlphaChanges", "rawTeamChanges", "extentChanges",
        "changedColourAlphaBytes", "changedMaskBytes", "changedShadowBytes")
    need(all(type(report[k]) is int and report[k] == 0 for k in exact)
        and type(report["maximumColourByteDifference"]) is int and 0 <= report["maximumColourByteDifference"] <= 1
        and report["passed"] is True, "Production finite composition gates failed (includes external raw-team-zero)")
    return True


class QualityRun:
    def __init__(self, overlay, output, checkpoint, *, spawn=subprocess.Popen, tools=verify_tools, permit=lambda: None, comparison_validator=None):
        self.overlay, self.output, self.checkpoint = overlay, output, checkpoint
        self.spawn, self.tools, self.permit = spawn, tools, permit
        self.comparison_validator = validate_comparison if comparison_validator is None else comparison_validator
        need(callable(self.comparison_validator), "Explicit comparison validator required")

    def run(self):
        result = dict(schema="cat-actor-composition-quality/1", complete=False, errors=[], cleanup_errors=[],
            finite_overlay_quality_passed=False, complete_fresh_phase=False, complete_bank=False,
            quality_equivalence_verified=False, installed=False, gpu=False,
            quality_case=self.overlay.recipe.identity if self.overlay.recipe is not None else None,
            coverage=self.overlay.coverage, coverage_verified=False)
        child, started = None, time.perf_counter()
        try:
            self.checkpoint(); result["tools_before"] = self.tools(self.checkpoint)
            self.overlay.load(self.checkpoint)
            result["coverage_verified"] = True
            result["provider_receipts"] = self.overlay.proofs
            manifests = self.overlay.materialize(self.output, self.checkpoint)
            result["link_materialization"] = self.overlay.link_receipt
            self.overlay.bookend(self.checkpoint)
            self.checkpoint(); self.permit()  # Renew exact current authority at actual C# child entry.
            command = [str(DOTNET), str(DLL), "--left", str(manifests[0]), "--right", str(manifests[1]),
                "--out", str(self.output/"COMPARISON.json")]
            result["argv"] = command
            logs = [self.output/name for name in ("comparator_stdout.log", "comparator_stderr.log")]
            with logs[0].open("xb") as stdout, logs[1].open("xb") as stderr:
                child = self.spawn(command, cwd=COMPARISON, env=child_environment(), stdin=subprocess.DEVNULL,
                    stdout=stdout, stderr=stderr,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0))
                result["child_pid"] = child.pid
                while child.poll() is None:
                    self.checkpoint()
                    need(sum(p.stat().st_size for p in logs) <= 128*2**10, "Comparator logs exceed128KiB")
                    time.sleep(.05)
                result["child_exit"] = child.returncode
            self.checkpoint()
            report = read_json(self.output/"COMPARISON.json")
            result["comparison"] = report  # Preserve failed metrics; never substitute a Python composition verdict.
            need(child.returncode == 0, "C# comparator failed/refused")
            self.comparison_validator(report, manifests)
            result["finite_overlay_quality_passed"] = True
        except BaseException as error:
            result["errors"].append(repr(error))
        finally:
            if child is not None:
                try:
                    if child.poll() is None: child.kill()
                    child.wait(timeout=5)
                    result["child_closed"] = child.poll() is not None
                except BaseException as error: result["cleanup_errors"].append("owned C# child close: "+repr(error))
            try:
                self.overlay.bookend(self.checkpoint)
                result["provider_bookends_unchanged"] = True
            except BaseException as error: result["cleanup_errors"].append("provider bookend: "+repr(error))
            try:
                result["tools_after"] = self.tools(self.checkpoint)
                need(result["tools_after"] == result.get("tools_before"), "Executed tool bookend changed")
            except BaseException as error: result["cleanup_errors"].append("tool bookend: "+repr(error))
            result["seconds"] = time.perf_counter()-started
            result["complete"] = bool(result["finite_overlay_quality_passed"] and result.get("child_closed")
                and not result["errors"] and not result["cleanup_errors"])
        return result


def authorize():
    import resource_safety
    need(Path(resource_safety.__file__).resolve() == HERE/"resource_safety.py", "Expected safety helper path")
    hold = resource_safety.require_released_hold()
    resource_safety.load_work_envelope(hold).validate_pilot(Path(__file__).relative_to(ROOT).as_posix(), file_sha(__file__),
        budget=MAX_JOB_BYTES, resident=RESIDENT_BYTES, timeout=MAX_SECONDS, blender_threads=1,
        cycles_allocation_log=False, worker_runtime="python")
    return hold


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--source-ref", required=True)
    parser.add_argument("--start-token", type=Path, required=True)
    parser.add_argument("--ordinary-baseline", action="store_true")
    parser.add_argument("--actual-phase0-bank", action="store_true")
    return parser.parse_args(argv)


def validate_comparison_mode(hold, ordinary):
    mode = hold.get("ordinaryBaselineDiagnostic", False)
    need(type(mode) is bool and type(ordinary) is bool and mode is ordinary,
        "CLI comparison mode must match explicit HOLD ordinaryBaselineDiagnostic authority")


def validate_actual_phase_mode(hold, actual, ordinary):
    mode = hold.get("actualPhase0BankDiagnostic", False)
    need(type(mode) is bool and type(actual) is bool and mode is actual and not (actual and ordinary),
        "CLI phase0 mode must match exact HOLD and excludes ordinary-baseline mode")


def main():
    args = parse_args()
    hold = authorize()  # No START/input/native/output activity under another stage or an active HOLD.
    validate_comparison_mode(hold, args.ordinary_baseline)
    validate_actual_phase_mode(hold, args.actual_phase0_bank, args.ordinary_baseline)
    recipe = None if args.actual_phase0_bank else QualityCaseRecipe.from_hold(hold)
    need(sys.flags.isolated == 1 and sys.dont_write_bytecode, "Fixed Python -I -B supervisor runtime required")
    from hybrid_batch_probe import pin_sources, current_memory_sampler
    from material_probe import await_start
    paths = [HERE/name for name in ("composition_quality_probe.py", "resource_safety.py", "work_envelope.py",
        "hybrid_batch_probe.py", "material_probe.py", "quality_case_recipe.py")]
    if args.ordinary_baseline: paths.append(HERE/"comparison_ordinary.py")
    if args.actual_phase0_bank:
        paths += [HERE/name for name in ("actual_phase_quality.py", "bank_reference.py", "native_packet_read.py",
            "action_pilot.py", "action_export.py")]
        paths.append(HERE.parent/"cataphract-low-memory-pilot-20261029/reference.py")
    paths += [HERE.parent/"cataphract-export-speed-20261029/system_probe.py",
        HERE.parent/"cataphract-low-memory-pilot-20261029/supervise.py"]
    await_start(args.start_token)
    token = read_json(args.start_token, 4096)
    need(token["pid"] == os.getpid() and token["supervisorPid"] == os.getppid()
        and token["jobCommitLimitBytes"] == MAX_JOB_BYTES and token["blenderThreads"] == 1
        and token["workerRuntime"] == "python", "Exact fixed Python/CPU1/512MiB START required")
    sample, startup = current_memory_sampler()
    need(sample()["job_limit_bytes"] == MAX_JOB_BYTES, "Actual inherited512MiB wholeJob required")
    pins = pin_sources(args.source_ref, paths=paths)  # Every git child is after assigned-Job START.
    if args.actual_phase0_bank:
        import actual_phase_quality
        need(Path(actual_phase_quality.__file__).resolve() == HERE/"actual_phase_quality.py", "Expected actual phase0 adapter")
        recipe = actual_phase_quality.ActualPhaseCase.from_hold(hold)
    def renew():
        current = authorize()
        validate_comparison_mode(current, args.ordinary_baseline)
        validate_actual_phase_mode(current, args.actual_phase0_bank, args.ordinary_baseline)
        recipe.renew(current)
    renew()
    output = args.out.resolve()
    need(output.name == "numeric" and output.parent.parent == WORK.resolve()
        and re.fullmatch(r"composition_quality_\d{8}T\d{6}Z", output.parent.name)
        and args.start_token.resolve() == output.parent/"START"
        and not output.exists(), "Fresh owned composition_quality run/numeric output required")
    reject_reparse(output)
    output.mkdir()
    began, peak_job, last_observation = time.perf_counter(), 0, -1.
    def checkpoint():
        nonlocal peak_job, last_observation
        elapsed = time.perf_counter()-began
        need(elapsed < MAX_SECONDS, "Composition quality finite deadline")
        if elapsed-last_observation < .25: return
        last_observation = elapsed
        usage = sample(); need(usage["job_limit_bytes"] == MAX_JOB_BYTES, "Inherited Job cap changed")
        peak_job = max(peak_job, usage["job_peak_commit_bytes"])
        # Count linked packet lengths conservatively; no image corpus or copy fallback.
        sizes = [p.stat().st_size for p in output.rglob("*") if p.is_file()]
        need(len(sizes) <= 1290 and sum((n+4095)//4096*4096 for n in sizes) <= MAX_OUTPUT_BYTES,
            "Bounded quality output exceeds64MiB/1290 files")
    if args.actual_phase0_bank:
        import numpy as np
        run = actual_phase_quality.make_run(recipe, output, checkpoint, np=np, permit=renew, runner=QualityRun)
    elif args.ordinary_baseline:
        import comparison_ordinary
        need(Path(comparison_ordinary.__file__).resolve() == HERE/"comparison_ordinary.py", "Expected diagnostic overlay")
        run = comparison_ordinary.DiagnosticRun(comparison_ordinary.OrdinaryAgainstExact(recipe),
            output, checkpoint, permit=renew)
    else:
        run = QualityRun(PacketOverlay(recipe=recipe), output, checkpoint, permit=renew)
    result = run.run()
    try:
        loaded = [Path(m.__file__).resolve() for m in tuple(sys.modules.values())
            if isinstance(getattr(m, "__file__", None), str) and Path(m.__file__).resolve().is_relative_to(ROOT)
            and Path(m.__file__).suffix == ".py"]
        pins.update(pin_sources(args.source_ref, paths=loaded))
        need(pin_sources(args.source_ref, paths=[ROOT/p for p in pins]) == pins, "Executed quality source bookend changed")
    except BaseException as error: result["errors"].append("source bookend: "+repr(error)); result["complete"] = False
    result.update(source_ref=args.source_ref, source_files=pins, hard_job_bytes=MAX_JOB_BYTES,
        memory_startup=startup, maximum_observed_job_peak_commit_bytes=peak_job,
        limits="Finite supplied color-case comparison only;48shadows reused. No full fresh640frame/bank, rawHDR, game, full-action or author acceptance.")
    if args.actual_phase0_bank:
        result.update(actual_phase0_bank=True, actual_phase=0,
            limits="Actual fresh lance_walk phase0 only: all592colour+48freshshadow packets. Finite production comparison; no full-action/bank/game/author acceptance.")
    publish(output/"COMPOSITION_QUALITY.json", result)
    need(result["complete"], "Finite composition quality experiment incomplete; retain evidence")


if __name__ == "__main__": main()
