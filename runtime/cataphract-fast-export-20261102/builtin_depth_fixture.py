"""Headless factory control comparing direct native passes with and without built-in Depth."""
import argparse
import hashlib
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))

from render_postprocess_probe import MAX_JOB_BYTES, MAX_SECONDS, RESIDENT_BYTES, need, publish


def fixture(bpy, cycles, np):
    from unittest.mock import patch
    import cycles_readback

    scene = bpy.context.scene
    layer = bpy.context.view_layer
    need(scene.as_pointer() == bpy.data.scenes[0].as_pointer()
         and layer.as_pointer() == scene.view_layers[0].as_pointer(), "Exact owned factory scene required")
    cube = scene.objects["Cube"]
    scene.render.engine = "CYCLES"
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 2  # API contract; the enclosing OS Job retains one-core affinity.
    scene.render.resolution_x = 12
    scene.render.resolution_y = 12
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.cycles.device = "CPU"
    scene.cycles.samples = 4
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = False
    scene.cycles.seed = 0
    layer.use_pass_z = True
    material = bpy.data.materials.new("CAT_Probe_Field_Material")
    material.use_nodes = True
    cube.data.materials.clear()
    cube.data.materials.append(material)
    graph = material.node_tree
    camera = graph.nodes.new("ShaderNodeCameraData")
    for name, value in (("CAT_NATIVE_Z", None), ("CAT_NATIVE_TEAM", .375), ("CAT_NATIVE_WEIGHT", 1.)):
        aov = layer.aovs.add()
        aov.name, aov.type = name, "VALUE"
        output = graph.nodes.new("ShaderNodeOutputAOV")
        output.aov_name = name
        if value is None:
            graph.links.new(camera.outputs["View Z Depth"], output.inputs["Value"])
        else:
            output.inputs["Value"].default_value = value

    reports, all_fields, pass_presence = [], [], []
    read_native_passes = cycles_readback.read_native_passes

    def record_passes(result, *args, **kwargs):
        pass_presence.append(result.layers[0].passes.get("Depth") is not None)
        return read_native_passes(result, *args, **kwargs)

    for omit in (False, True, False):
        with patch.object(cycles_readback, "read_native_passes", record_passes):
            with cycles_readback.CyclesReadback(bpy, np, cycles, scene, layer, omit_builtin_depth=omit) as owner:
                need(layer.use_pass_z is not omit, "Actual live built-in Depth flag differs")
                fields, render = owner.render()
                need(render["render_calls"] == render["finish_calls"] == 1
                     and render.get("builtin_depth_omitted", False) is omit, "Exact live native calls required")
                all_fields.append(fields)
        need(layer.use_pass_z is True and owner.stats()["closed"] is True
             and owner.stats()["live_outer_session_handles"] == [], "Actual Depth and owner restoration required")
        reports.append(dict(omitted=omit, render=render, close=owner.close()))

    first, candidate, repeat = all_fields
    need(pass_presence == [True, False, True], "Actual native Depth pass must be present, absent, present")
    occupied = first.rgba[:, :, 3] > 0
    need(bool(occupied.any()) and bool(np.all(first.aid[occupied] > 0))
         and bool(np.all(first.weight[occupied] > 0)) and bool(np.all(first.team[occupied] > 0)),
         "Fixture must observe positive values in all four consumed passes")
    fields = {}
    for name, original, changed, repeated in zip(("rgba", "aid", "weight", "team"),
                                                first, candidate, repeat, strict=True):
        digests = [hashlib.sha256(memoryview(array).cast("B")).hexdigest()
                   for array in (original, changed, repeated)]
        fields[name] = dict(bytes=original.nbytes, sha256=digests, exact=len(set(digests)) == 1)
    return dict(complete=all(row["exact"] for row in fields.values()), controls=reports, fields=fields,
                builtinDepthPresent=pass_presence,
                coverage=int(occupied.sum()), scope="Asset-free CPU depth-pass control only.")


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for name in ("start-token", "out"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--source-ref", required=True)
    split = sys.argv.index("--")
    args = parser.parse_args(sys.argv[split + 1:])
    need(sys.argv[1:split] == ["--background", "--factory-startup", "-t", "1",
                              "--python-exit-code", "1", "--python", str(Path(__file__).resolve())],
         "Exact factory CPU command required")
    import resource_safety as safety
    hold = safety.require_released_hold()
    safety.load_work_envelope(hold).validate_pilot(Path(__file__).relative_to(ROOT).as_posix(),
        hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), budget=MAX_JOB_BYTES, resident=RESIDENT_BYTES,
        timeout=MAX_SECONDS, blender_threads=1, cycles_allocation_log=False)
    from assembly_probe import await_budget
    from hybrid_batch_probe import current_memory_sampler, pin_sources
    need(await_budget(args.start_token) == MAX_JOB_BYTES, "Exact 512 MiB START Job required")
    sample, startup = current_memory_sampler()
    need(sample()["job_limit_bytes"] == MAX_JOB_BYTES, "Actual 512 MiB Job required")
    paths = [HERE / name for name in ("builtin_depth_fixture.py", "cycles_readback.py", "buffers.py",
        "render_postprocess_probe.py", "assembly_probe.py", "hybrid_batch_probe.py", "git_batch_reader.py",
        "resource_safety.py", "work_envelope.py", "material_probe.py")]
    pins = pin_sources(args.source_ref, paths=paths)
    out = args.out.resolve()
    work = (ROOT / "_work/cataphract-fast-export-20261102").resolve()
    need(out.is_relative_to(work) and out.name == "numeric" and out.parent.name.startswith("builtin_depth_api_")
         and not out.exists(), "Fresh isolated built-in Depth result directory required")
    out.mkdir(parents=True)
    import bpy
    import cycles
    import numpy as np

    report = fixture(bpy, cycles, np)
    report.update(schema="cat-builtin-depth-fixture/1", source_ref=args.source_ref, source_files=pins,
                  memory_startup=startup, memory_final=sample(), completeBank=False, installed=False)
    need(pin_sources(args.source_ref, paths=paths) == pins, "Fixture sources changed")
    publish(out / "BUILTIN_DEPTH_FIXTURE.json", report)
    need(report["complete"], "Actual consumed fields changed with built-in Depth removed")


if __name__ == "__main__":
    main()
