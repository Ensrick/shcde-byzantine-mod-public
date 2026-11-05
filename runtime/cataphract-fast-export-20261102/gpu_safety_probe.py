"""Fixed asset-free OptiX API/resource-stage worker; never an actor quality gate.

Root must separately authorize this worker in a reviewed work envelope. The
current CPU-only envelope refuses it before START inspection or bpy import.
The existing stock-EXR/direct-reader comparison and cleanup remain unchanged.
"""
import argparse
import ctypes
import hashlib
import math
import os
from pathlib import Path
import re
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = ROOT / "_work/cataphract-fast-export-20261102"
sys.path.insert(0, str(HERE))

import resource_safety as safety
from cycles_readback_probe import (ReadbackFixture, FILMS, STATES, pin_sources,
    differences, official_signature, need, save)

need(Path(safety.__file__).resolve() == HERE / "resource_safety.py", "Exact resource guard required")
MAX_JOB_BYTES = 4 * 2**30
RESIDENT_ESTIMATE_BYTES = 5 * 2**28
MAX_SECONDS = 45.
MAX_OUTPUT_BYTES = 8 * 2**20
MAX_LOG_BYTES = 2 * 2**20
MAX_REPORT_BYTES = 512 * 2**10
GPU_NAME = "NVIDIA GeForce RTX 3080 Ti"
WORKER = Path(__file__).relative_to(ROOT).as_posix()


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ("out", "start-token"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--source-ref", required=True)
    return parser.parse_args(argv)


def authorize():
    """Fresh exact worker authority; no permissive legacy/test production seam."""
    hold = safety.require_released_hold()
    authority = safety.load_work_envelope(hold)
    authority.validate_pilot(WORKER, hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        budget=MAX_JOB_BYTES, resident=RESIDENT_ESTIMATE_BYTES, timeout=MAX_SECONDS,
        blender_threads=2, bank_capability=None, cycles_allocation_log=True,
        physical_prestart_credit=False)
    return hold["workEnvelope"]



def gpu_scheduling_sources(hold):
    selected = hold.get("gpuScheduling")
    if selected is None: return ()
    helper = HERE/"gpu_process_priority.py"
    need(type(selected) is dict and set(selected) == {"schema", "priorityClass", "helperSha256"}
        and selected["schema"] == "cat-owned-gpu-scheduling/1" and type(selected["priorityClass"]) is int
        and selected["priorityClass"] == 1 and type(selected["helperSha256"]) is str
        and re.fullmatch("[0-9a-f]{64}", selected["helperSha256"]) is not None,
        "Exact owned GPU-scheduling authority required")
    need(helper.is_file() and not helper.is_symlink(), "Fixed owned GPU-priority helper required")
    with helper.open("rb") as stream: raw = stream.read(65537)
    need(len(raw) <= 65536 and hashlib.sha256(raw).hexdigest() == selected["helperSha256"],
        "Owned GPU-priority helper hash differs")
    return (helper,)


def native_contract(argv):
    expected = ["--background", "--factory-startup", "-t", "2", "--python-exit-code", "1",
        "--debug-cycles", "--verbose", "3", "--python", str(Path(__file__).resolve())]
    need(len(argv) == len(expected) + 1 and argv[1:] == expected,
        "Exact factory-startup/two-thread/logged native command required; no scene or optional native flags")
    need(os.environ.get("CYCLES_CONCURRENT_STATES_FACTOR") is None,
        "Unmodified stock default Cycles queue required")


def validate_budget(budget):
    need(type(budget) is int and 0 < budget <= MAX_JOB_BYTES, "Tiny GPU hard Job must be <=4GiB")
    return budget


def allocation_unit(path):
    """Read the owned C: volume's actual cluster size; no filesystem mutation."""
    path = Path(path).resolve()
    need(path.drive.casefold() == "c:", "Owned C: numeric output required")
    from ctypes import wintypes as W
    query = ctypes.WinDLL("kernel32.dll", winmode=0x800).GetDiskFreeSpaceW
    query.argtypes = [W.LPCWSTR, *([ctypes.POINTER(W.DWORD)] * 4)]
    query.restype = W.BOOL
    values = [W.DWORD() for _ in range(4)]
    need(query(path.anchor, *[ctypes.byref(value) for value in values]), "Output allocation-unit query failed")
    result = values[0].value * values[1].value
    need(0 < result <= 2**20, "Finite actual output allocation unit required")
    return result


def output_allocation(out, unit):
    """Account for this worker's numeric directory and its two owned logs."""
    need(type(unit) is int and 0 < unit <= 2**20, "Actual bounded allocation unit required")
    out = Path(out)
    files = list(out.iterdir()) if out.exists() else []
    need(len(files) <= 12 and all(path.is_file() and not path.is_symlink() for path in files),
        "Tiny numeric output must remain a bounded flat file set")
    for name in ("stdout.log", "stderr.log"):
        path = out.parent / name
        if path.exists():
            need(path.is_file() and not path.is_symlink() and path.stat().st_size <= MAX_LOG_BYTES,
                "Owned native log exceeds2MiB or changed kind")
            files.append(path)
    return sum(((path.stat().st_size + unit - 1) // unit) * unit for path in files)


def check_output(out, unit, *, extra=0):
    allocated = output_allocation(out, unit)
    need(allocated + extra <= MAX_OUTPUT_BYTES, "Tiny GPU output allocation exceeds8MiB")
    return allocated


def parse_native_log(raw, device_id, nonce):
    """Require actual per-render OptiX device lines, not preference intent."""
    need(type(raw) is bytes and 0 < len(raw) <= MAX_LOG_BYTES, "Bounded nonempty owned Cycles log required")
    text = raw.decode("utf-8", errors="replace")
    need(type(nonce) is str and re.fullmatch(r"[0-9]+-[0-9]+", nonce), "Exact worker log nonce required")
    begin, end = "CAT_GPU_SAFETY_BEGIN " + nonce, "CAT_GPU_SAFETY_END " + nonce
    lines = text.splitlines()
    need(lines.count(begin) == lines.count(end) == 1 and lines.index(begin) < lines.index(end),
        "Exact current-worker native-log scope missing or repeated")
    text = "\n".join(lines[lines.index(begin)+1:lines.index(end)])
    events = re.findall(r"^Path tracing on: ([^\r\n]+)\r?$|^Rendered (\d+) samples in ([0-9.eE+-]+) seconds\s*$",
        text, re.MULTILINE)
    expected = GPU_NAME + " (OptiX) [" + device_id + "]"
    pending, jobs = None, []
    for device, count, elapsed in events:
        if device:
            need(pending is None and device == expected, "Unexpected/overlapping actual tracing device")
            pending = device
        else:
            seconds = float(elapsed)
            need(pending == expected and count == "64" and math.isfinite(seconds)
                and 0 < seconds <= MAX_SECONDS, "Unmatched or nonfixed native sampling receipt")
            jobs.append(dict(index=len(jobs), device=pending, samples=64, sampling_seconds=seconds))
            pending = None
    need(pending is None and len(jobs) == 6, "Exactly six completed actual OptiX64-sample renders required")
    need("All OptiX knobs on default." in text and "Buffer allocate: __sbt," in text,
        "Actual OptiX pipeline/device allocation evidence missing")
    return dict(verified=True, nonce=nonce, log_sha256=hashlib.sha256(raw).hexdigest(), log_bytes=len(raw), jobs=jobs,
        scope="Per-render named native device/backend and64-sample timing; not VRAM/responsiveness or actor quality")


class GpuSafetyFixture(ReadbackFixture):
    """Only a fixed GPU/sampling-policy adapter; base oracle/guards are inherited."""
    def __init__(self, *args, unit):
        super().__init__(*args)
        self.unit, self.started, self.gpu_saved = unit, time.monotonic(), None
        self.log_nonce = str(os.getpid()) + "-" + str(time.monotonic_ns())
        self.result.update(mode="tiny-optix-safety-api", source_assets_loaded=False, actor_loaded=False,
            graphics_qualification="NOT_COVERED", resource_qualification="PENDING_SUPERVISOR_READBACK",
            gpu_execution_verified=False, render_policy_receipts=[], fixed=dict(films=[list(f) for f in FILMS],
                logical_films=[[w//2, h//2] for w, h in FILMS], supersampling=2, samples=64,
                threads=2, states=list(STATES), jobs=6, maximum_seconds=MAX_SECONDS,
                output_cap_bytes=MAX_OUTPUT_BYTES, device="OPTIX", gpu_name=GPU_NAME,
                filter_width=.75, pixel_filter_type="BLACKMAN_HARRIS"),
            limits=["Synthetic stock Principled quad/two area lights; no project model/material/texture input",
                "Stock Combined EXR oracle and analytic interior scalar checks use the unchanged base API gate",
                "No production CLY/native-half/uint8/team/depth/origin/compositor qualification is inferred",
                "Supervisor must separately qualify global RAM/commit/VRAM reserves, cancellation and deadline"])

    def build(self):
        super().build()
        need(len(self.owned["meshes"]) == len(self.owned["materials"]) == 1
            and len(self.owned["lights"]) == 2 and not self.owned["images"]
            and len(self.owned["meshes"][0].vertices) == 4, "Exact asset-free synthetic fixture required")
        scene = self.scene
        scene.cycles.filter_width, scene.cycles.pixel_filter_type = .75, "BLACKMAN_HARRIS"
        prefs = self.bpy.context.preferences.addons["cycles"].preferences
        self.gpu_saved = dict(backend=prefs.compute_device_type, devices=None)
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
        self.gpu_saved["devices"] = [(d.id, d.type, bool(d.use)) for d in prefs.devices]
        selected = [d for d in prefs.devices if d.type == "OPTIX" and d.name == GPU_NAME]
        need(len(selected) == 1, "Exactly one RTX3080Ti OptiX device required")
        self.device_id = selected[0].id
        for device in prefs.devices:
            device.use = device == selected[0]
        scene.cycles.device = "GPU"
        with self.bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
            self.bpy.context.view_layer.update()
        self.result["gpu_selection"] = self.policy()
        print("CAT_GPU_SAFETY_BEGIN " + self.log_nonce, file=sys.stderr, flush=True)

    def policy(self):
        s = self.scene
        p = self.bpy.context.preferences.addons["cycles"].preferences
        active = [d for d in p.devices if d.use]
        need(s.cycles.device == "GPU" and s.cycles.samples == 64 and s.cycles.seed == 0
            and not s.cycles.use_animated_seed and not s.cycles.use_adaptive_sampling
            and not s.cycles.use_denoising and not s.cycles.shading_system
            and s.cycles.filter_width == .75 and s.cycles.pixel_filter_type == "BLACKMAN_HARRIS"
            and s.render.threads_mode == "FIXED" and s.render.threads == 2
            and not s.render.use_motion_blur and s.render.resolution_percentage == 100
            and not s.render.use_border and not s.render.use_crop_to_border
            and not s.render.use_compositing and not s.render.use_sequencer
            and p.compute_device_type == "OPTIX" and len(active) == 1
            and active[0].type == "OPTIX" and active[0].name == GPU_NAME and active[0].id == self.device_id,
            "Fixed stock64sample/2x/two-thread/one-OptiX policy changed")
        need((s.render.resolution_x, s.render.resolution_y) in (*FILMS, (32, 32)), "Tiny fixed film changed")
        return dict(backend=p.compute_device_type, active_device=dict(id=active[0].id,
            name=active[0].name, type=active[0].type), cpu_enabled=any(d.use and d.type == "CPU" for d in p.devices),
            sampling=dict(samples=64, seed=0, filter_width=.75, pixel_filter_type="BLACKMAN_HARRIS"),
            actual_execution_requires_named_native_log=True)

    def at(self, stage):
        need(time.monotonic() - self.started <= MAX_SECONDS, "Tiny GPU worker deadline reached")
        check_output(self.out, self.unit, extra=MAX_REPORT_BYTES + 2**20)
        super().at(stage)

    def stock_combined_variable(self, index):
        before, began = self.policy(), time.monotonic()
        value, receipt = super().stock_combined_variable(index)
        need(self.policy() == before, "Stock render changed GPU policy")
        self.result["render_policy_receipts"].append(dict(kind="stock", index=index,
            policy=before, seconds=time.monotonic()-began, finished=True))
        return value, receipt

    def stage_readback(self, name, **details):
        if name == "readback.before_job":
            self._direct_policy = self.policy()
        if name == "readback.after_job":
            need(self.policy() == self._direct_policy, "Direct render changed GPU policy")
            self.result["render_policy_receipts"].append(dict(kind="direct", index=details["sequence"]-1,
                policy=self._direct_policy, seconds=details["seconds"], finished=True))
        super().stage_readback(name, **details)

    def run(self):
        super().run()
        need(len(self.result["render_policy_receipts"]) == 6, "Exact six-job GPU policy coverage required")
        raw = differences(self.arrays["direct_0"], self.arrays["direct_2"], self.np)
        self.result["raw_repeat"] = dict(exact=all(row["bit_changes"] == 0 for row in raw.values()),
            fields=raw, verdict_scope="Diagnostic raw-bit result; unchanged base1e-5 API repeat gate still applies")
        self.result["native_jobs"] = 6
        print("CAT_GPU_SAFETY_END " + self.log_nonce, file=sys.stderr, flush=True)

    def close(self):
        errors = []
        try:
            super().close()
        except BaseException as error:
            errors.append(error)
        try:
            if self.gpu_saved is not None:
                prefs = self.bpy.context.preferences.addons["cycles"].preferences
                saved = self.gpu_saved["devices"]
                inventory_exact = True
                if saved is not None:
                    flags = {(key, typ): use for key, typ, use in saved}
                    inventory_exact = {(d.id, d.type) for d in prefs.devices} == set(flags)
                    for device in prefs.devices:
                        if (device.id, device.type) in flags:
                            device.use = flags[(device.id, device.type)]
                prefs.compute_device_type = self.gpu_saved["backend"]
                need(inventory_exact and prefs.compute_device_type == self.gpu_saved["backend"] and (saved is None
                    or {(d.id, d.type): bool(d.use) for d in prefs.devices} == flags), "GPU preferences failed restoration")
                self.result["gpu_preferences_restored"] = True
        except BaseException as error:
            errors.append(error)
        if len(errors) == 1:
            raise errors[0]
        if errors:
            raise BaseExceptionGroup("Fixture cleanup and GPU preference restoration failed", errors)


def main():
    need("--" in sys.argv, "Explicit fixed worker arguments required")
    split = sys.argv.index("--")
    args = parse_args(sys.argv[split+1:])
    authorize()  # Active/current CPU-only authority refuses before native/asset imports.
    native_contract(sys.argv[:split])
    source_paths = (Path(__file__), HERE/"test_gpu_safety_probe.py", HERE/"resource_safety.py", HERE/"work_envelope.py")
    sources = pin_sources(args.source_ref, source_paths)
    from assembly_probe import await_budget
    budget = validate_budget(await_budget(args.start_token))
    authorize()  # Renew after the bounded START/native Job inspection.
    hold = safety.require_released_hold()
    priority_sources = gpu_scheduling_sources(hold)
    if priority_sources:
        source_paths += priority_sources
        sources = pin_sources(args.source_ref, source_paths)
    out = args.out.resolve()
    need(out != WORK.resolve() and out.is_relative_to(WORK.resolve()) and out.name == "numeric",
        "Empty owned run/numeric output required")
    need(not out.exists() or out.is_dir() and not any(out.iterdir()), "Preserve prior output")
    unit = allocation_unit(out)
    out.mkdir(parents=True, exist_ok=True)
    import bpy
    import numpy as np
    import cycles
    official = official_signature(bpy, cycles)
    fixture = GpuSafetyFixture(bpy, np, cycles, out, unit=unit)
    try:
        fixture.run()
        if priority_sources:
            need(safety.require_released_hold().get("gpuScheduling") == hold["gpuScheduling"]
                and gpu_scheduling_sources(hold) == priority_sources, "GPU-scheduling authority changed after contexts")
            import gpu_process_priority as priority
            need(Path(priority.__file__).resolve() == priority_sources[0].resolve(), "Exact GPU-priority module required")
            api = priority.NativeApi()
            observed = api.query(api.k.GetCurrentProcess())
            need(type(observed) is int and observed == 1, "Owned GPU priority changed after native contexts")
            fixture.result["gpu_scheduling_after_context"] = dict(schema="cat-gpu-priority-after-context/1",
                priority_class=observed, read_only=True, helper_sha256=hold["gpuScheduling"]["helperSha256"],
                scope="Process setting readback only; CUDA/OptiX scheduling effect and desktop latency unqualified")
    except BaseException as error:
        fixture.result["errors"].append(dict(stage=fixture.result["stage"], error=repr(error),
            traceback=traceback.format_exc()[-8192:]))
    finally:
        try:
            fixture.close()
        except BaseException as error:
            fixture.result["cleanup_errors"].append(dict(error=repr(error), traceback=traceback.format_exc()[-8192:]))
    result = fixture.result
    try:
        need(pin_sources(args.source_ref, source_paths) == sources, "Committed source bookend changed")
        log = out.parent / "stderr.log"
        with log.open("rb") as stream:
            result["native_gpu_execution"] = parse_native_log(stream.read(MAX_LOG_BYTES+1), fixture.device_id, fixture.log_nonce)
        result["gpu_execution_verified"] = True
        result["output_allocated_bytes_before_report"] = check_output(out, unit, extra=MAX_REPORT_BYTES)
    except BaseException as error:
        result["errors"].append(dict(stage="final_evidence", error=repr(error)))
    result.update(source_ref=args.source_ref, source_files=sources, official_cycles=official,
        hard_job_bytes=budget, resident_estimate_bytes=RESIDENT_ESTIMATE_BYTES,
        quality_equivalence_verified=False, complete_bank=False, installed=False,
        complete=bool(result["api_supported"] and result.get("cleanup", {}).get("complete")
            and result.get("gpu_preferences_restored") and result["gpu_execution_verified"]
            and not result["errors"] and not result["cleanup_errors"]))
    save(out/"API_PROBE.json", result)
    check_output(out, unit)
    need(result["complete"], "Tiny GPU API control incomplete; preserve diagnostics")


if __name__ == "__main__":
    main()
