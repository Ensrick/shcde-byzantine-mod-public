"""Whole CatalogueSnapshot.load native API fixture, without actor assets.

The only reduced inventory enters through VerifiedAPIBundle. The actual native
writer, append loader, Snapshot.load, facing, material copier and close paths
are unchanged. Root launches this committed fixture under the existing START.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
ROOT = HERE.parents[1]
MAX_JOB_BYTES = 2*2**30
MAX_OUTPUT_BYTES = 2**20
MAX_JSON_BYTES = 256*2**10
AOV_NAMES = {"CAT_API_Z": "CAT_NATIVE_Z", "CAT_API_TEAM": "CAT_NATIVE_TEAM", "CAT_API_WEIGHT": "CAT_NATIVE_WEIGHT"}


def need(value, message):
    if not value: raise RuntimeError(message)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def pin(path):
    from frozen_pose import _file_sha
    return dict(bytes=path.stat().st_size, sha256=_file_sha(path))


def publish(path, value):
    raw = (json.dumps(value, indent=2, allow_nan=False)+"\n").encode()
    need(len(raw) <= MAX_JSON_BYTES, "Whole-Snapshot API JSON exceeds256KiB")
    temporary = path.with_suffix(path.suffix+".pending")
    with temporary.open("wb") as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())
    temporary.replace(path)
    return pin(path)


def output_identity(node):
    """Output socket names and slot paths are distinct RNA contracts."""
    return dict(inputs=[socket.name for socket in node.inputs],
        paths=[slot.path for slot in node.file_slots],
        slot_rna=[slot.bl_rna.identifier for slot in node.file_slots],
        format=dict(file_format=node.format.file_format, color_mode=node.format.color_mode,
            color_depth=node.format.color_depth, exr_codec=node.format.exr_codec))


def configure_source(source, bpy):
    """Extend only the existing synthetic source, never a production scene."""
    source.scene.frame_set(0)
    source.scene.render.threads_mode = "FIXED"; source.scene.render.threads = 1
    coord = source.own("objects", bpy.data.objects.new("CAT_Snapshot_API_Coordinate", None))
    source.scene.collection.objects.link(coord)
    coord.location = (.125, .25, .375)
    tree = source.extra_material.node_tree
    coordinate = tree.nodes.new("ShaderNodeTexCoord"); coordinate.object = coord
    image, = [node for node in tree.nodes if node.type == "TEX_IMAGE"]
    tree.links.new(coordinate.outputs["Object"], image.inputs["Vector"])
    source.api_coordinate, source.api_coordinate_node = coord, coordinate
    view = source.scene.view_layers[0]
    with bpy.context.temp_override(scene=source.scene, view_layer=view):
        for old, new in AOV_NAMES.items():
            aov = view.aovs.get(old)
            need(aov is not None, "Existing tiny VALUE AOV missing")
            aov.name = new
        for material in source.material_roots:
            for node in material.node_tree.nodes:
                if node.type == "OUTPUT_AOV": node.aov_name = AOV_NAMES[node.aov_name]
        view.use_pass_z = True
        view.update_render_passes(); bpy.context.view_layer.update()
        for mode, slots in (("RGBA", (("rgba", "Image"),)),
                ("BW", (("z", "Depth"), ("zaid", "CAT_NATIVE_Z"),
                    ("team", "CAT_NATIVE_TEAM"), ("weight", "CAT_NATIVE_WEIGHT")))):
            node = source.scene.node_tree.nodes.new("CompositorNodeOutputFile")
            node.base_path = str(source.out)
            node.format.file_format, node.format.color_mode = "OPEN_EXR", mode
            node.format.color_depth, node.format.exr_codec = "32", "ZIP"
            node.file_slots.clear()
            for name, socket in slots:
                node.file_slots.new(name)
                source.scene.node_tree.links.new(source.render_layer.outputs[socket], node.inputs[name])
        bpy.context.view_layer.update()


def close_source(source):
    """Existing fixture's qualified coordinate-reference release, then close."""
    from cycles_readback_probe import ReadbackFixture
    node, coordinate = getattr(source, "api_coordinate_node", None), getattr(source, "api_coordinate", None)
    if node is not None:
        ReadbackFixture.pre_close_guard(source)
        need(source.extra_material in source.owned["materials"] and coordinate in source.owned["objects"]
            and node.id_data is source.extra_material.node_tree and node.object is coordinate,
            "Unknown synthetic coordinate reference; preserve source IDs")
        node.object = None
        need(node.object is None, "Synthetic coordinate reference did not release")
        source.api_coordinate_node = None
    source.close()
    receipt = source.result["cleanup"]
    need(receipt.get("complete") is True, "Synthetic source owner did not close")
    return receipt


def retained_frame(source, np):
    from catalogue_snapshot import TRANSFORMS
    points, triangles, matrices, prototypes = {}, {}, {}, {}
    for name, ob in zip(("logical_A", "logical_B", "logical_C"), source.mesh_objects):
        matrix = ob.matrix_world.copy()
        local = np.empty(len(ob.data.vertices)*3, dtype="<f8")
        ob.data.vertices.foreach_get("co", local)
        world = np.array(matrix)
        points[name] = np.ascontiguousarray(local.reshape(-1, 3)@world[:3, :3].T+world[:3, 3], dtype="<f8")
        ob.data.calc_loop_triangles()
        array = np.empty(len(ob.data.loop_triangles)*3, dtype="<i4")
        ob.data.loop_triangles.foreach_get("vertices", array)
        triangles[name] = array.reshape(-1, 3)
        matrices[name] = [[float(value) for value in row] for row in matrix]
        prototypes[name] = {key: getattr(ob, key) if key == "rotation_mode" else list(getattr(ob, key)) for key in TRANSFORMS}
    ppm = 32./float(source.camera.data.ortho_scale)
    camera = dict(W=32, H=32, px=16., py=16., ppm=ppm, pivot_check=[16., 16.],
        R=[1., 0., 0.], U=[0., 1., 0.], D=[0., 0., -1.], C=list(source.camera.location),
        right=[1., 0., 0.], up=[0., 1., 0.], d=[0., 0., -1.], loc=list(source.camera.location), ground=[0., 0., 0.])
    return points, triangles, matrices, prototypes, camera


def write_bundle(directory, source, builder, manifest, retained, np):
    points, triangles, matrices, prototypes, camera = retained
    arrays, records = {}, {}
    for prefix, values in (("p", points), ("t", triangles)):
        records[prefix] = {}
        for index, (name, array) in enumerate(values.items()):
            key = prefix+str(index).zfill(4); arrays[key] = array
            records[prefix][name] = dict(key=key, dtype=array.dtype.str, shape=list(array.shape),
                bytes=array.nbytes, sha256=hashlib.sha256(array).hexdigest())
    array_path = directory/"FRAME_POINTS.npz"
    np.savez(array_path, **arrays)  # Same ZIP_STORED frame container as the producer.
    attribute = "CAT_Native_Coord_fixture"
    frame = dict(schema="cat-capture-frame-reference/1", action="synthetic-fixture", phase=0,
        source_frame=0, source_facing=None, canonical_facing=3, matrices=matrices, prototypes=prototypes,
        coordinate_matrices={attribute: [[float(value) for value in row] for row in source.api_coordinate.matrix_world]},
        camera=camera, points_file=dict(file=array_path.name, **pin(array_path)),
        point_arrays=records["p"], triangle_arrays=records["t"])
    frame["frame_sha256"] = digest(frame)
    publish(directory/"FRAME_REFERENCE.json", frame)
    logical = {name: manifest["object_aliases"][ob.name] for name, ob in zip(points, source.mesh_objects)}
    bindings = dict(schema="cat-capture-catalogue-bindings-api/1", catalogue_sha256=manifest["catalogue_sha256"],
        logical_objects=logical, color_case_order=list("ABC"), coordinates=[dict(symbol="coord_0",
            source=source.api_coordinate.name, capture_copy=source.api_coordinate.name,
            prototype=builder.coordinates[source.api_coordinate.as_pointer()].name, attribute_name=attribute)],
        native_canvas=[32, 32], pixels_per_metre=camera["ppm"],
        native_source_config=dict(px_per_m=camera["ppm"]/2,
            canvas=dict(width=16, height=16, pivot_px=[8, 8]), ground_z=0.))
    bindings["sha256"] = digest(bindings)
    publish(directory/"CATALOGUE_INPUT.json", manifest)
    publish(directory/"CAPTURE_BINDINGS.json", bindings)
    return bindings, frame, points, triangles


def run_fixture(bpy, np, cycles, out, stage, budget):
    import frozen_catalogue as api
    import frozen_pose as native
    from frozen_catalogue_probe import make_source
    from frozen_pose_probe import native_state, texture_file_state, cycles_registration
    from catalogue_snapshot import CatalogueSnapshot, VerifiedAPIBundle
    result = dict(schema="cat-whole-snapshot-api/1", complete=False, errors=[], cleanup_errors=[],
        source_assets_loaded=False, render_attempts=0, render_calls=0, gpu_queries=0,
        actual_snapshot_load_exercised=False, full170_input_qualified=False,
        quality_equivalence_verified=False, installed=False, stage="entry")
    source = builder = snapshot = None
    before, registry = native_state(bpy), cycles_registration(bpy, cycles)
    began = time.monotonic()
    directory, scratch = out/"input", out/"scratch"
    directory.mkdir(); scratch.mkdir()
    def at(name):
        result["stage"] = name; stage(name)
    try:
        at("source_build")
        source = make_source(bpy, np, cycles, directory); source.build()
        configure_source(source, bpy)
        retained = retained_frame(source, np)
        original = api.catalogue_fields(bpy, np, source.scene, source.material_roots)
        source_main = native_state(bpy)
        texture = texture_file_state(source.texture_path)
        cases = tuple(native.FrozenCase(key, (native.FrozenBinding(ob, (material,), key != "B"),))
            for key, ob, material in zip("ABC", source.mesh_objects, source.material_roots))
        spec = api.CatalogueSpec(source.scene, tuple(source.mesh_objects), cases,
            coordinates=(source.api_coordinate,), lights=tuple(source.lights),
            extra_materials=(source.extra_material,), name="CAT_WholeSnapshot_API")
        admission = api.SceneMemoryBudget.from_sample(expected_job_limit_bytes=budget, sample=stage.sample())
        at("builder_build")
        builder = api.CatalogueBuilder(bpy, np, spec); result["builder"] = builder.build()
        unbound_material = builder.materials[source.extra_material.as_pointer()].name
        manifest = builder.write(directory/"FROZEN_FULL_CATALOGUE.blend", memory_budget=admission,
            estimate_callback=lambda value: publish(out/"RESOURCE_ESTIMATE.json", value))
        bundle_parts = write_bundle(directory, source, builder, manifest, retained, np)
        at("builder_close")
        result["builder_cleanup"] = builder.close(); builder = None
        need(native_state(bpy) == source_main and api.catalogue_fields(bpy, np, source.scene,
            source.material_roots) == original, "Native writer changed the tiny source")
        need(texture_file_state(source.texture_path) == texture, "Tiny source PNG changed")
        result["source_fields_exact"] = True
        at("source_close")
        result["source_cleanup"] = close_source(source); source = None
        need(native_state(bpy) == before, "Tiny builder/source did not restore factory before append")
        result["factory_restored_before_loader"] = True
        bindings, frame, points, triangles = bundle_parts
        bundle = VerifiedAPIBundle.from_fixture(directory, manifest, bindings, frame, points, triangles)
        at("actual_snapshot_load")
        snapshot = CatalogueSnapshot.from_verified_api_bundle(bpy, np, bundle, scratch)
        snapshot.load(); result["actual_snapshot_load_exercised"] = True
        result["output_nodes"] = dict(rgba=output_identity(snapshot.out), fields=output_identity(snapshot.fields))
        need(result["output_nodes"]["rgba"]["inputs"] == ["rgba"]
            and result["output_nodes"]["fields"]["inputs"] == ["z", "zaid", "team", "weight"],
            "Actual two FileOutput socket identities differ")
        from mathutils import Vector
        need(all(isinstance(getattr(snapshot.cam, name), Vector) for name in ("right", "up", "d")),
            "Actual camera vector protocol differs")
        for face in range(8): snapshot.facing(face)
        result["all_eight_native_facings"] = True
        projected = snapshot.cam.to_px(snapshot.points["logical_A"])
        need(projected.shape == (4, 2) and np.isfinite(projected).all(), "Actual projection helper failed")
        result["canonical_after_facing"] = snapshot.verify()
        original_material = snapshot.loader.materials[unbound_material]
        copied = snapshot.copy_material(original_material)
        need(copied.as_pointer() != original_material.as_pointer()
            and snapshot.material(original_material) is original_material,
            "Actual owned material copy or strict source identity failed")
        result["canonical_after_material_copy"] = snapshot.verify()
        result["input_proof"] = snapshot.input_proof()
        at("actual_snapshot_close")
        result["snapshot_cleanup"] = snapshot.close(); snapshot = None
        need(native_state(bpy) == before, "Actual Snapshot.close did not restore factory Main/context")
        need(cycles_registration(bpy, cycles) == registry, "Official Cycles registration changed")
        need(texture_file_state(directory/"SYNTHETIC_TEXTURE.png") == texture, "Final PNG source differs")
        result["full_factory_main_context_exact"] = True
        result["complete"] = True
    except BaseException as error:
        result["errors"].append(repr(error)); result["traceback"] = traceback.format_exc()[-32768:]
        if snapshot is not None: result["snapshot_load_stage"] = getattr(snapshot, "load_stage", None)
    finally:
        if builder is not None:
            try: result["builder_cleanup"] = builder.close(); builder = None
            except BaseException as error: result["cleanup_errors"].append("builder: "+repr(error))
        if source is not None and builder is None:
            try: result["source_cleanup"] = close_source(source); source = None
            except BaseException as error: result["cleanup_errors"].append("source: "+repr(error))
        elif source is not None: result["cleanup_errors"].append("Source close deferred while writer still borrows IDs")
        if snapshot is not None:
            try: result["snapshot_cleanup"] = snapshot.close(); snapshot = None
            except BaseException as error: result["cleanup_errors"].append("snapshot: "+repr(error))
        result["seconds"] = time.monotonic()-began
        result["complete"] = bool(result["complete"] and not result["errors"] and not result["cleanup_errors"])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("start-token", "out"): parser.add_argument("--"+name, required=True, type=Path)
    parser.add_argument("--source-ref", required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else None)
    from hybrid_batch_probe import pin_sources, current_memory_sampler, StageLog
    from assembly_probe import await_budget
    names = ("catalogue_snapshot_api_probe.py", "catalogue_snapshot.py", "frozen_catalogue_probe.py",
        "frozen_catalogue.py", "frozen_pose.py", "frozen_shader_fields.py", "frozen_pose_probe.py",
        "cycles_callback_probe.py", "cycles_readback_probe.py", "eevee_api_probe.py", "cycles_readback.py",
        "hybrid_batch_probe.py", "assembly_probe.py", "material_probe.py", "variant_materials.py")
    pins = pin_sources(args.source_ref, paths=[HERE/name for name in names])
    budget = await_budget(args.start_token)
    need(type(budget) is int and 0 < budget <= MAX_JOB_BYTES, "Whole-Snapshot API requires at most2GiB hard Job")
    sample, startup = current_memory_sampler()
    need(sample()["job_limit_bytes"] == budget, "Actual whole-Snapshot Job differs from START")
    out, work = args.out.resolve(), (ROOT/"_work/cataphract-fast-export-20261102").resolve()
    need(out != work and out.is_relative_to(work), "Fresh owned whole-Snapshot output required")
    out.mkdir(parents=True, exist_ok=True); need(not any(out.iterdir()), "Preserve prior whole-Snapshot evidence")
    import bpy
    import numpy as np
    import cycles
    need(bpy.app.background and bpy.app.version == (4, 4, 0) and bpy.app.build_hash == b"05377985c527",
        "Pinned background Blender4.4.0 required")
    stage = StageLog(out/"stages.jsonl", sample, max_rows=32)
    result = run_fixture(bpy, np, cycles, out, stage, budget)
    try:
        loaded = [Path(module.__file__).resolve() for module in tuple(sys.modules.values())
            if isinstance(getattr(module, "__file__", None), str) and Path(module.__file__).resolve().is_relative_to(ROOT)
            and Path(module.__file__).suffix == ".py"]
        pins.update(pin_sources(args.source_ref, paths=loaded))
        need(pin_sources(args.source_ref, paths=[ROOT/name for name in pins]) == pins, "Executed whole-Snapshot source changed")
        need(sum(path.stat().st_size for path in out.rglob("*") if path.is_file()) <= MAX_OUTPUT_BYTES-MAX_JSON_BYTES,
            "Whole-Snapshot fixture exceeded1MiB output")
    except BaseException as error:
        result["errors"].append("source/output bookend: "+repr(error)); result["complete"] = False
    result.update(source_ref=args.source_ref, source_files=pins, hard_job_bytes=budget,
        memory_startup=startup, stage_memory=stage.summary())
    stage.close(); publish(out/"SNAPSHOT_API.json", result)
    need(result["complete"], "Whole-Snapshot native API incomplete; bounded evidence retained")


if __name__ == "__main__": main()
