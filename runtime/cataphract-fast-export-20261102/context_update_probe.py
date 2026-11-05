"""Tiny factory CPU transform/context observation; no rendering or GPU API.

Three owned Empty objects receive fixed nonuniform affine matrices. Bare and
explicitly owned view-layer updates are observed, never assumed equivalent.
Completion proves bounded observation/cleanup, not a particular matrix result.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
MAX_JOB_BYTES, RESIDENT_BYTES, MAX_SECONDS = 512*2**20, 256*2**20, 30
MAX_REPORT_BYTES, MAX_OUTPUT_BYTES = 256*2**10, 4*2**20
MODES = ("XYZ", "QUATERNION", "AXIS_ANGLE")
MATRICES = (
    ((.70710677, -1.41421354, 0., 1.25), (.70710677, 1.41421354, 0., -.5),
     (0., 0., .093065612, 3.), (0., 0., 0., 1.)),
    ((.1687244, -.06442329, .003125, -.75), (.06716284, .19212709, -.04126888, 2.5),
     (-.03125, .0078125, .28125, 1.125), (0., 0., 0., 1.)),
    ((-.25, .125, .03125, 3.25), (.09375, .375, -.0625, -1.25),
     (.015625, .046875, .1875, .625), (0., 0., 0., 1.)),
)
CHANNELS = ("location", "rotation_euler", "rotation_quaternion", "rotation_axis_angle", "scale",
            "delta_location", "delta_rotation_euler", "delta_rotation_quaternion", "delta_scale")


def need(value, message):
    if not value: raise RuntimeError(message)


def pointer(value):
    return int(value.as_pointer()) if value is not None else 0


def publish(path, value):
    raw = (json.dumps(value, indent=2, allow_nan=False)+"\n").encode()
    need(len(raw) <= MAX_REPORT_BYTES, "Context receipt exceeds256KiB")
    temporary = path.with_suffix(".pending")
    with temporary.open("wb") as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())
    temporary.replace(path)


def object_values(obj):
    need(obj.type == "EMPTY" and obj.data is None and obj.parent is None
         and len(obj.constraints) == len(obj.modifiers) == 0, "Owned fixture must remain unparented Empty")
    matrix = [[float(v) for v in row] for row in obj.matrix_world]
    channels = {key:[float(v) for v in getattr(obj, key)] for key in CHANNELS}
    need(len(matrix) == 4 and all(len(row) == 4 for row in matrix)
         and all(math.isfinite(v) and abs(v) <= 64. for row in matrix for v in row)
         and all(math.isfinite(v) and abs(v) <= 64. for row in channels.values() for v in row),
         "Bounded finite fixture matrix/transform channels required")
    return dict(pointer=pointer(obj), session_uid=int(obj.session_uid), name=obj.name,
                rotation_mode=obj.rotation_mode, matrix=matrix, channels=channels)


def compare_objects(left, right):
    need(len(left) == len(right) == 3 and [v["pointer"] for v in left] == [v["pointer"] for v in right],
         "Same three actual owned objects required")
    changed_matrix, changed_channels = [], []
    for before, after in zip(left, right):
        if json.dumps(before["matrix"]) != json.dumps(after["matrix"]): changed_matrix.append(before["name"])
        if json.dumps((before["rotation_mode"], before["channels"])) != json.dumps((after["rotation_mode"], after["channels"])):
            changed_channels.append(before["name"])
    return dict(matrix_changed_objects=changed_matrix, channels_changed_objects=changed_channels,
                matrix_and_channels_equal=not (changed_matrix or changed_channels))


class ContextUpdateFixture:
    def __init__(self, bpy, checkpoint):
        from frozen_pose import _Owner
        from cycles_callback_probe import context_state, source_state
        self.bpy, self.checkpoint = bpy, checkpoint
        self.context_state, self.source_state = context_state, source_state
        self.owner = _Owner(bpy)
        self.protected_fields = source_state(self.owner.before)
        self.factory_context = context_state(bpy)
        self.scene, self.layer, self.objects = None, None, []
        self.result = dict(schema="cat-context-update-control/1", complete=False, errors=[], cleanup_errors=[],
            source_assets_loaded=False, render_calls=0, gpu_queries=0, installed=False,
            observations=[], comparisons={}, factory_context=self.factory_context,
            limits="Empty-object CPU context/cache observation only; not evaluated actor input identity, render causality or quality.")

    def at(self, label):
        need(len(self.result["observations"]) < 12, "Finite context observation count exceeded")
        row = dict(label=label, context=self.context_state(self.bpy),
            owned_scene=pointer(self.scene), owned_layer=pointer(self.layer),
            objects=[object_values(obj) for obj in self.objects])
        self.result["observations"].append(row)
        self.checkpoint(self.result)
        return row

    def outside(self):
        self.owner.preflight()
        need(self.context_state(self.bpy) == self.factory_context, "Original context did not restore")
        need(self.source_state(self.owner.before) == self.protected_fields, "Protected factory fields changed")

    def build(self):
        self.scene = self.owner.add("scenes", self.bpy.data.scenes.new("CAT_Context_Update"))
        need(len(self.scene.view_layers) == 1, "Exactly one owned view layer required")
        self.layer = self.scene.view_layers[0]
        need(pointer(self.scene) != self.factory_context["scene"]
             and pointer(self.layer) != self.factory_context["view_layer"], "Owned/factory context identities must differ")
        for index, mode in enumerate(MODES):
            obj = self.owner.add("objects", self.bpy.data.objects.new("CAT_Context_Empty_"+str(index), None))
            self.objects.append(obj)
            self.scene.collection.objects.link(obj)
            obj.rotation_mode = mode
        self.outside()

    def run(self):
        from mathutils import Matrix
        self.build()
        self.at("before_assignment")
        for obj, target in zip(self.objects, MATRICES): obj.matrix_world = Matrix(target)
        assigned = self.at("after_assignment")
        self.bpy.context.view_layer.update()
        bare = self.at("after_bare_update")
        self.outside()
        self.result["comparisons"]["assignment_to_bare"] = compare_objects(assigned["objects"], bare["objects"])
        with self.bpy.context.temp_override(scene=self.scene, view_layer=self.layer):
            inside = self.at("inside_owned_before_update")
            need(inside["context"]["scene"] == pointer(self.scene)
                 and inside["context"]["view_layer"] == pointer(self.layer), "Scoped context did not select owned identities")
            self.bpy.context.view_layer.update()
            scoped = self.at("inside_owned_after_update")
        self.outside()
        self.at("after_owned_context_restore")
        self.result["comparisons"]["bare_to_owned"] = compare_objects(bare["objects"], scoped["objects"])
        with self.bpy.context.temp_override(scene=self.scene, view_layer=self.layer):
            self.bpy.context.view_layer.update()
            repeated = self.at("inside_owned_after_repeat_update")
        self.outside()
        self.at("after_repeat_context_restore")
        self.result["comparisons"]["owned_to_repeat"] = compare_objects(scoped["objects"], repeated["objects"])
        self.result["observation_sequence_complete"] = True

    def close(self):
        self.result["owner_cleanup"] = self.owner.close()
        need(self.source_state(self.owner.before) == self.protected_fields, "Final protected factory fields changed")
        self.result["factory_fields_exact"] = True


def run_fixture(bpy, *, emit=lambda result: None, clock=time.monotonic):
    began = clock()
    def checkpoint(value):
        need(clock()-began < 15., "Context fixture15s inner deadline reached")
        emit(value)
    fixture = ContextUpdateFixture(bpy, checkpoint)
    try: fixture.run()
    except BaseException as error: fixture.result["errors"].append(repr(error))
    finally:
        try: fixture.close()
        except BaseException as error: fixture.result["cleanup_errors"].append(repr(error))
    fixture.result["complete"] = bool(fixture.result.get("observation_sequence_complete")
        and not fixture.result["errors"] and not fixture.result["cleanup_errors"])
    return fixture.result


def authorize():
    import resource_safety as safety
    need(Path(safety.__file__).resolve() == HERE/"resource_safety.py", "Unexpected resource authority module")
    hold = safety.require_released_hold()
    safety.load_work_envelope(hold).validate_pilot(Path(__file__).relative_to(ROOT).as_posix(),
        hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), budget=MAX_JOB_BYTES,
        resident=RESIDENT_BYTES, timeout=MAX_SECONDS, blender_threads=1, cycles_allocation_log=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ("start-token", "out"): parser.add_argument("--"+name, required=True, type=Path)
    parser.add_argument("--source-ref", required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else None)
    authorize()
    split = sys.argv.index("--")
    need(sys.argv[1:split] == ["--background", "--factory-startup", "-t", "1", "--python-exit-code", "1",
        "--python", str(Path(__file__).resolve())], "Exact factory CPU1 command required")
    from assembly_probe import await_budget
    need(await_budget(args.start_token) == MAX_JOB_BYTES, "Exact512MiB START Job required")
    from hybrid_batch_probe import pin_sources, current_memory_sampler
    paths = [HERE/name for name in ("context_update_probe.py", "frozen_pose.py", "frozen_shader_fields.py",
        "cycles_callback_probe.py", "hybrid_batch_probe.py", "assembly_probe.py", "material_probe.py",
        "resource_safety.py", "work_envelope.py")]
    paths += [HERE.parent/"cataphract-export-speed-20261029/system_probe.py",
              HERE.parent/"cataphract-low-memory-pilot-20261029/supervise.py"]
    pins = pin_sources(args.source_ref, paths=paths)
    sample, startup = current_memory_sampler()
    need(sample()["job_limit_bytes"] == MAX_JOB_BYTES, "Actual512MiB Job required")
    out, work = args.out.resolve(), (ROOT/"_work/cataphract-fast-export-20261102").resolve()
    need(out != work and out.is_relative_to(work) and (not out.exists() or out.is_dir() and not any(out.iterdir())),
         "Fresh owned output directory required")
    out.mkdir(parents=True, exist_ok=True)
    import bpy
    need(bpy.app.background and bpy.app.version == (4,4,0) and bpy.app.build_hash == b"05377985c527"
         and not bpy.data.filepath, "Pinned factory background Blender4.4.0 required")
    path = out/"CONTEXT_UPDATE.json"
    result = run_fixture(bpy, emit=lambda value: publish(path, value))
    try:
        loaded = [Path(module.__file__).resolve() for module in tuple(sys.modules.values())
            if isinstance(getattr(module, "__file__", None), str) and Path(module.__file__).resolve().is_relative_to(ROOT)
            and Path(module.__file__).suffix == ".py"]
        pins.update(pin_sources(args.source_ref, paths=loaded))
        need(pin_sources(args.source_ref, paths=[ROOT/name for name in pins]) == pins, "Context source bookend changed")
        files = [value for value in out.iterdir() if value.is_file()]
        need(len(files) <= 1 and sum(value.stat().st_size for value in files) <= MAX_OUTPUT_BYTES-MAX_REPORT_BYTES,
             "Context numeric output bound exceeded")
    except BaseException as error: result["errors"].append("bookend: "+repr(error)); result["complete"] = False
    result.update(source_ref=args.source_ref, source_files=pins, memory_startup=startup, memory_final=sample(),
                  hard_job_bytes=MAX_JOB_BYTES, resident_estimate_bytes=RESIDENT_BYTES,
                  native_build=dict(version=list(bpy.app.version), build_hash=bpy.app.build_hash.decode("ascii")))
    publish(path, result)
    need(result["complete"], "Context control incomplete; preserve bounded receipt")


if __name__ == "__main__": main()
