"""One no-render original shield pose -> bounded native frozen input.

The original constructor queries OPTIX devices and selects GPU settings. This
stage never creates a render session or renders; it only snapshots once and
copies the exact evaluated native data through FrozenPoseBuilder. It does not
qualify that builder, a fresh GPU renderer, response reuse, or final pixels.
"""
import argparse
from collections import Counter
from itertools import islice
import hashlib
import json
from pathlib import Path
import sys
import time
import traceback
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CASES = ("shield_01", "shield_01_yellow")
MAX_JOB_BYTES = 3 * 2**30
MAX_RECEIPT_BYTES = 8 * 2**20
MAX_FROZEN_INPUT_BYTES = 128 * 2**20  # Existing frozen_pose.MAX_NUMERIC_BYTES contract.
MAX_MILESTONE_BYTES = 512 * 2**10
CROP_FIELDS = ("use_border", "use_crop_to_border", "border_min_x", "border_max_x",
               "border_min_y", "border_max_y")


def need(value, message):
    if not value:
        raise RuntimeError(message)


def validate_budget(value):
    need(type(value) is int and 0 < value <= MAX_JOB_BYTES,
         "No-render extraction requires at most3GiB hard Job")
    return value


def validate_face(value):
    need(type(value) is int and 0 <= value < 8, "Explicit original facing0..7 required")
    return value


def publish(out, result):
    raw = (json.dumps(result, separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")
    need(len(raw) <= MAX_RECEIPT_BYTES, "Frozen shield receipt exceeds8MiB")
    path = Path(out) / "SHIELD_FROZEN_EXTRACT.json"
    pending = path.with_suffix(".pending")
    pending.write_bytes(raw); pending.replace(path)


def write_frozen_input(out, value):
    """Persist the helper's full native witness before any source cleanup."""
    need(value.get("schema") == "cat-frozen-pose-input/1", "Actual native frozen input receipt required")
    raw = (json.dumps(value, separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")
    need(len(raw) <= MAX_FROZEN_INPUT_BYTES, "Native frozen input receipt exceeds128MiB")
    path = Path(out) / "FROZEN_INPUT.json"
    need(not path.exists() and not path.with_suffix(".pending").exists(), "Preserve existing frozen input witness")
    pending = path.with_suffix(".pending")
    with pending.open("xb") as stream: stream.write(raw)
    pending.replace(path)
    need(path.read_bytes() == raw, "Frozen input witness failed exact readback")
    return dict(schema="cat-frozen-pose-input-reference/1", file=path.name, bytes=len(raw),
        sha256=hashlib.sha256(raw).hexdigest(), native_file=value["file"],
        conservative_input_bytes=value["conservative_input_bytes"], source_close_qualified_by="Closed extraction receipt only")


def final_milestone(out, result, *, full_report_status, error=None):
    keys = ("complete", "stage", "last_extraction_stage", "freeze_complete", "errors", "cleanup_errors",
        "source_ref", "source_cleanup_allowed", "source_cleanup_deferred", "frozen_input", "builder_cleanup",
        "observation_cleanup", "crop_cleanup", "snapshot_cleanup", "main_owner_bookend", "source_guard_after",
        "qualified_metadata", "source_files", "execution_inputs", "total_seconds", "stage_memory")
    row = {key: result[key] for key in keys if key in result}
    image = result.get("image_bookend_after")
    if isinstance(image, dict):
        row["image_bookend_after"] = {key: value for key, value in image.items()
            if type(value) in (bool, int, float, str, type(None))}
    row.update(schema="cat-shield-frozen-extract-final-milestone/1", full_report_status=full_report_status,
        full_report_required=True, quality_equivalence_verified=False, promoted=False)
    if error is not None: row["full_report_error"] = repr(error)[:2048]
    if full_report_status == "published":
        path = Path(out) / "SHIELD_FROZEN_EXTRACT.json"
        row["full_report"] = dict(file=path.name, bytes=path.stat().st_size,
            sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    raw = (json.dumps(row, separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")
    need(len(raw) <= MAX_MILESTONE_BYTES, "Final extraction milestone exceeds512KiB")
    path = Path(out) / "FINAL_MILESTONE.json"
    pending = path.with_suffix(".pending"); pending.write_bytes(raw); pending.replace(path)


def publish_final(out, result):
    final_milestone(out, result, full_report_status="pending")
    try:
        publish(out, result)
    except BaseException as error:
        final_milestone(out, result, full_report_status="failed", error=error)
        raise
    final_milestone(out, result, full_report_status="published")


def fixed_spec(cap, api, *, face=0):
    """Bind evaluated clones to the actual original render-copy materials."""
    need(tuple(cap.cases) == CASES and set(cap.clones) == set(cap.sources),
         "Exact two-case original evaluated source union required")
    names = [set(cap.cases[key]["objects"]) for key in CASES]
    shared = names[0] & names[1]
    need(len(cap.clones) == 38 and all(len(value) == 36 for value in names) and len(shared) == 34,
         "Expected38 evaluated meshes and34 shared secondary objects")
    need(Counter(cap.cases[CASES[0]]["groups"][name] for name in shared) == dict(core=31, horse=3),
         "Exact31 core and3 horse secondary objects required")
    for key in CASES:
        case = cap.cases[key]
        need(case["role"] == "shield" and sum(case["groups"][name] == "shield" for name in case["objects"]) == 2,
             "Each original case must retain two primary shield parts")
    need(all(cap.cases[CASES[0]]["groups"][name] == cap.cases[CASES[1]]["groups"][name]
             and tuple(cap.cases[CASES[0]]["slots"][name]) == tuple(cap.cases[CASES[1]]["slots"][name])
             for name in shared), "Secondary actor membership/materials differ")
    cases = tuple(api.FrozenCase(key, tuple(api.FrozenBinding(cap.clones[name],
        tuple(cap.material(material) if material is not None else None for material in cap.cases[key]["slots"][name]),
        visible_camera=cap.cases[key]["groups"][name] == "shield")
        for name in sorted(cap.cases[key]["objects"]))) for key in CASES)
    return api.FrozenPoseSpec(cap.s, tuple(cap.clones[name] for name in sorted(cap.clones)), cases,
        coordinates=tuple(pair[1] for pair in cap.coordinates.values()),
        lights=tuple(cap.source_lights), name="CAT_Shield_Original_P96_F" + str(validate_face(face))).validate()


def fixed_crop(cap, boxes, *, face=0):
    """Reuse the existing single-view crop helper, without another evaluation."""
    proxy = SimpleNamespace(cam=cap.cam, points=cap.points, cases=cap.cases,
        entry_views={key: (key, validate_face(face)) for key in CASES}, phase=cap.phase)
    rows = boxes(proxy, CASES)
    need(set(rows) == set(CASES) and rows[CASES[0]] == rows[CASES[1]],
         "Original base/Yellow native crops differ")
    left, top, width, height = rows[CASES[0]]
    need(all(type(v) is int for v in (left, top, width, height)) and width > 0 and height > 0
         and left > 1 and top > 1 and left + width < cap.cam.W - 1 and top + height < cap.cam.H - 1,
         "Original fixed crop leaves the native canvas")
    need(cap.cam.W == cap.cam.H == 768, "Exact original lance-walk2x canvas required")
    return dict(origin=[left, top], width=width, height=height, canvas=[cap.cam.W, cap.cam.H],
        border=dict(use_border=True, use_crop_to_border=True,
            border_min_x=(left + .001) / cap.cam.W, border_max_x=(left + width + .001) / cap.cam.W,
            border_min_y=(cap.cam.H - top - height + .001) / cap.cam.H,
            border_max_y=(cap.cam.H - top + .001) / cap.cam.H))


def _id_ref(value):
    return None if value is None else dict(pointer=int(value.as_pointer()), name=str(value.name)[:96])


def _animation_contract(animation):
    if animation is None:
        return dict(present=False)
    drivers, tracks = animation.drivers, animation.nla_tracks
    return dict(present=True, pointer=int(animation.as_pointer()), action=_id_ref(animation.action),
        driver_count=len(drivers), drivers_truncated=len(drivers) > 8,
        drivers=[dict(data_path=str(curve.data_path)[:192], array_index=int(curve.array_index))
                 for curve in islice(drivers, 8)],
        nla_track_count=len(tracks), nla_tracks_truncated=len(tracks) > 8,
        nla_tracks=[dict(name=str(track.name)[:96], strip_count=len(track.strips),
            strips_truncated=len(track.strips) > 8,
            strips=[dict(name=str(strip.name)[:96], action=_id_ref(getattr(strip, "action", None)))
                    for strip in islice(track.strips, 8)]) for track in islice(tracks, 8)])


def scene_contract(scene):
    """Public first-guard values only; never prime lazy Cycles/property groups."""
    library, animation, editor, layers = scene.library, scene.animation_data, scene.sequence_editor, scene.view_layers
    sequencer = dict(present=editor is not None)
    if editor is not None:
        sequencer["pointer"] = int(editor.as_pointer())
        strips = getattr(editor, "strips", None)
        if strips is None: strips = getattr(editor, "sequences", None)
        if strips is not None:
            sequencer.update(strip_count=len(strips), strips_truncated=len(strips) > 8,
                strip_names=[str(strip.name)[:96] for strip in islice(strips, 8)])
    return dict(scene=_id_ref(scene), library=_id_ref(library), animation_data=_animation_contract(animation),
        sequencer=sequencer, view_layer_count=len(layers),
        view_layer_names=[str(layer.name)[:96] for layer in islice(layers, 8)], view_layers_truncated=len(layers) > 8,
        original_guard_predicates=dict(library_is_none=library is None, animation_data_is_none=animation is None,
            sequence_editor_is_none=editor is None, exactly_one_view_layer=len(layers) == 1),
        scope="Read-only diagnosis; the original builder guard remains authoritative")


def static_contract(spec):
    """Targeted existing ID/collection fields; no broad RNA/scalars sweep."""
    def row(ob):
        data = getattr(ob, "data", None)
        return dict(object=_id_ref(ob), type=ob.type, library=_id_ref(ob.library), parent=_id_ref(ob.parent),
            animation_data=_animation_contract(ob.animation_data), modifier_count=len(ob.modifiers),
            constraint_count=len(ob.constraints), particle_system_count=len(ob.particle_systems),
            instance_type=ob.instance_type, instance_collection=_id_ref(ob.instance_collection),
            data=None if data is None else dict(id=_id_ref(data), library=_id_ref(data.library),
                animation_data=_animation_contract(data.animation_data)))
    return dict(mesh_objects=[row(ob) for ob in spec.objects], coordinates=[row(ob) for ob in spec.coordinates],
        camera=row(spec.scene.camera), lights=[row(ob) for ob in spec.lights],
        world=dict(id=_id_ref(spec.scene.world), library=_id_ref(spec.scene.world.library),
            animation_data=_animation_contract(spec.scene.world.animation_data)),
        unobserved_lazy_getters=["cycles", "cycles_visibility", "field", "light_linking"],
        scope="Primitive source conditions only; no static-object admission or source mutation")


def dependencies(spec):
    """Bounded primitive evidence BEFORE the builder's unchanged graph gate."""
    mats = {m.as_pointer(): m for case in spec.cases for binding in case.bindings
            for m in binding.materials if m is not None}
    need(len(mats) <= 512, "Frozen material diagnostic exceeds512")
    material_rows = []
    for material in mats.values():
        nodes = list(material.node_tree.nodes) if material.node_tree else []
        need(len(nodes) <= 400, "Frozen material diagnostic exceeds400 nodes")
        material_rows.append(dict(name=material.name, pointer=material.as_pointer(),
            node_types=dict(Counter(node.type for node in nodes)),
            nested_groups=[node.name for node in nodes if getattr(node, "node_tree", None) is not None]))
    return dict(mesh_objects=[dict(name=ob.name, pointer=ob.as_pointer(), mesh=ob.data.as_pointer()) for ob in spec.objects],
        cases={case.key: [dict(object=b.source.name,
            materials=[m.name if m else None for m in b.materials], visible_camera=b.visible_camera)
            for b in case.bindings] for case in spec.cases},
        coordinate_objects=[dict(name=ob.name, pointer=ob.as_pointer()) for ob in spec.coordinates],
        lights=[dict(name=ob.name, pointer=ob.as_pointer()) for ob in spec.lights],
        camera=spec.scene.camera.name, world=spec.scene.world.name, materials=material_rows,
        shader_graphs_qualified=False, secondary_objects_per_case=34,
        scene_contract=scene_contract(spec.scene), static_source_contract=static_contract(spec))


def freeze_evaluated(cap, bpy, np, out, result, stage, *, api, observations_type, boxes, face=0):
    """Own only observation additions and the builder; close before snapshots."""
    observations = builder = None
    face = validate_face(face)
    original_crop = {name: getattr(cap.s.render, name) for name in CROP_FIELDS}
    result["freeze_complete"] = False
    result["source_cleanup_allowed"] = True
    try:
        result["stage"] = "installing_original_observations"
        with bpy.context.temp_override(scene=cap.s, view_layer=cap.s.view_layers[0]):
            observations = observations_type(cap, bpy)
            result["observations"] = observations.install()
            cap.restore_single()  # Original cap.render applies this before facing/crop.
            cap.facing(face)
            crop = fixed_crop(cap, boxes, face=face)
            for name, value in crop["border"].items(): setattr(cap.s.render, name, value)
            crop["actual_native_border"] = {name: getattr(cap.s.render, name) for name in CROP_FIELDS}
            result["crop"] = crop
            spec = fixed_spec(cap, api, face=face)
            result["dependencies"] = dependencies(spec)
        result["stage"] = "before_frozen_builder"
        publish(out, result)  # Retain mapping/crop/graph inventory if _graph refuses.
        stage("before_frozen_builder", meshes=len(spec.objects), materials=len(result["dependencies"]["materials"]))
        builder = api.FrozenPoseBuilder(bpy, np, spec)
        result["build"] = builder.build()
        stage("after_frozen_builder")
        result["stage"] = "before_frozen_write"; publish(out, result)
        stage("before_frozen_write")
        native_input = builder.write(Path(out) / "FROZEN_SHIELD.blend")
        result["frozen_input"] = write_frozen_input(out, native_input)
        result["dependencies"]["shader_graphs_qualified"] = True
        stage("after_frozen_write", file_bytes=result["frozen_input"]["native_file"]["bytes"],
            frozen_input_receipt_bytes=result["frozen_input"]["bytes"],
            conservative_input_bytes=result["frozen_input"]["conservative_input_bytes"])
        result["freeze_complete"] = True
    except BaseException as error:
        result["errors"].append(repr(error))
        (Path(out) / "FAILED.log").write_text(traceback.format_exc(), encoding="utf-8")
    finally:
        def clean(name, action):
            try: result[name] = action()
            except BaseException as error:
                result["freeze_complete"] = False; result["cleanup_errors"].append(name + ": " + repr(error))
                (Path(out) / (name + "_FAILED.log")).write_text(traceback.format_exc(), encoding="utf-8")
        # Builder protects the original clones/observations until it is closed.
        if builder is not None:
            clean("builder_cleanup", builder.close)
            result["source_cleanup_allowed"] = result.get("builder_cleanup", {}).get("complete") is True
        if not result["source_cleanup_allowed"]:
            result["freeze_complete"] = False
            result["source_cleanup_deferred"] = "Preserve protected clones/observations/crop while builder ownership is unresolved"
        if observations is not None and result["source_cleanup_allowed"]:
            def close_observations():
                with bpy.context.temp_override(scene=cap.s, view_layer=cap.s.view_layers[0]): return observations.close()
            clean("observation_cleanup", close_observations)
        def restore_crop():
            for name, value in original_crop.items(): setattr(cap.s.render, name, value)
            need({name: getattr(cap.s.render, name) for name in CROP_FIELDS} == original_crop,
                 "Original source crop fields did not restore exactly")
            return dict(complete=True, original_crop_exact=True)
        if result["source_cleanup_allowed"]: clean("crop_cleanup", restore_crop)
    return result["freeze_complete"]


def main():
    parser = argparse.ArgumentParser()
    for name in ("start-token", "out", "scratch", "cache", "metadata-oracle"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--source-ref", required=True)
    parser.add_argument("--face", type=int, choices=range(8), default=0)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    sys.path.insert(0, str(HERE))
    from hybrid_batch_probe import validate_paths, pin_sources, source_paths, StageLog, current_memory_sampler
    from execution_inputs import ExecutionInputs
    from material_probe import await_start
    extra = [HERE / name for name in ("shield_frozen_extract.py", "shield_response_probe.py", "frozen_pose.py", "frozen_shader_fields.py",
        "cycles_callback_probe.py", "variant_field_probe.py", "variant_materials.py", "native_node_groups.py")]
    pins = pin_sources(args.source_ref, paths=source_paths() + extra)
    execution = ExecutionInputs(ROOT, args.source_ref, "lance_walk")
    out, scratch, cache = validate_paths(args.out, args.scratch, args.cache)
    await_start(args.start_token)
    budget = validate_budget(json.loads(args.start_token.read_text(encoding="utf-8"))["jobCommitLimitBytes"])
    sample, startup = current_memory_sampler()
    need(sample()["job_limit_bytes"] == budget, "Actual extraction Job differs from START")
    out.mkdir(parents=True, exist_ok=True); scratch.mkdir(parents=True, exist_ok=True)
    need(not any(out.iterdir()) and not any(scratch.iterdir()), "Preserve previous extraction evidence/scratch")
    from metadata_option import MetadataOption
    metadata = MetadataOption(args.metadata_oracle, work_root=ROOT / "_work")
    metadata.publish(out / "metadata.json")  # Exact original oracle before actor imports.
    import bpy
    import numpy as np
    import cycles
    from cycles_readback import official_signature
    from selective import SelectiveCapture, staged
    from source_refs import load_prepared
    from view_probe import verified_preparation
    from assembly_probe import freeze_snapshot_boundary, clear_owned_snapshot
    from image_residency import ImageResidency
    from view_batch import FaceBatchCapture
    import frozen_pose as api
    from shield_response_probe import preflight, Observations, main_owners, loaded_paths, finish_metadata_option
    need(bpy.app.background and bpy.app.version == (4, 4, 0) and bpy.app.build_hash == b"05377985c527",
         "Pinned background Blender4.4.0/05377985c527 required")
    stages = StageLog(out / "stages.jsonl", sample)
    result = dict(schema="cat-shield-frozen-extract/1", complete=False, stage="entry", errors=[], cleanup_errors=[],
        source_ref=args.source_ref, hard_job_bytes=budget, memory_startup=startup,
        official_cycles=official_signature(bpy, cycles), render_attempts=0, render_sessions_created=0,
        original_constructor_queries_optix_devices=True, action="lance_walk", phase=96, facing=args.face, cases=CASES,
        quality_equivalence_verified=False, target_transfer_qualified=False, promoted=False, installed=False)
    cap = boundary = images = main_before = None
    began = time.monotonic()
    identity = lambda: (bpy.data.filepath, tuple((s.name, s.as_pointer()) for s in bpy.data.scenes))
    try:
        pins.update(pin_sources(args.source_ref, paths=loaded_paths()))
        loadout = sys.modules["loadout"]
        def hit_only(path, root, module, **kwargs):
            def refuse(): raise RuntimeError("Existing prepared-cache HIT required")
            return load_prepared(path, root, module, discovery_context_factory=refuse)
        prepared, result["preparation"] = verified_preparation(hit_only, cache, ROOT, loadout, identity)
        need(result["preparation"]["first"]["hit"] is True, "Original prepared-cache HIT required")
        metadata.activate(loadout.n, staged.efficient.speed_capture.cache.Images, identity=identity,
            decoder=(bpy.app.version_string, bpy.app.build_hash.hex()),
            native_path=ROOT / "art/cataphract/review/relaxed_idle_r109/native.py",
            image_path=ROOT / "art/cataphract/production/full_variants_20261028/image_reuse.py")
        item = next(row for row in json.loads((ROOT / "art/cataphract/production/full_variants_20261028/inputs.json").read_text())[
            "actions"] if row["action"] == "lance_walk")
        stages("before_constructor")
        result["stage"] = "source_constructor"
        cap = SelectiveCapture(item, scratch, selected=CASES, prepared=prepared)
        stages("after_constructor")
        execution.verify("after-construction"); result["source_guard_before"] = cap.verify()
        boundary = freeze_snapshot_boundary(cap, objects=bpy.data.objects, meshes=bpy.data.meshes, main_identity=identity)
        main_before = main_owners(bpy)
        images = ImageResidency(lambda: bpy.data.images, lambda: cap.images.keys, lambda: cap.s,
            materials_getter=lambda: bpy.data.materials, main_identity=identity)
        result["image_bookend_before"] = images.begin_bookend()
        stages("before_snapshot")
        result["stage"] = "source_snapshot"
        staged.StagedNativeCapture.snapshot(cap, item["frames"][96])
        stages("after_snapshot")
        result["stage"] = "paired_original_preflight"
        execution.verify("after-snapshot"); result["pair_preflight"] = preflight(cap, np, bpy)
        result["complete"] = freeze_evaluated(cap, bpy, np, out, result, stages,
            face=args.face,
            api=api, observations_type=Observations, boxes=FaceBatchCapture._boxes)
    except BaseException as error:
        result["complete"] = False; result["errors"].append(repr(error))
        (out / "FAILED.log").write_text(traceback.format_exc(), encoding="utf-8")
    finally:
        def clean(name, action):
            try: result[name] = action()
            except BaseException as error:
                result["complete"] = False; result["cleanup_errors"].append(name + ": " + repr(error))
                (out / (name + "_FAILED.log")).write_text(traceback.format_exc(), encoding="utf-8")
        if cap is not None: clean("source_guard_after", cap.verify)
        if cap is not None and boundary is not None and result.get("source_cleanup_allowed", True):
            clean("snapshot_cleanup", lambda: clear_owned_snapshot(cap, boundary,
                objects=bpy.data.objects, meshes=bpy.data.meshes, main_identity=identity))
        if main_before is not None:
            def verify_main():
                need(main_owners(bpy) == main_before, "Postconstruction source Main IDs/users differ")
                return dict(complete=True, original_nonimage_ids_users_exact=True)
            clean("main_owner_bookend", verify_main)
        if images is not None:
            clean("image_bookend_after", images.finish_bookend)
            if result.get("image_bookend_after", {}).get("preserved") is not True: result["complete"] = False
        try:
            execution.verify("final-close")
        except BaseException as error:
            result["complete"] = False; result["cleanup_errors"].append("execution_inputs: " + repr(error))
        clean("qualified_metadata", lambda: finish_metadata_option(metadata, out / "metadata.json", stages))
        try:
            pins.update(pin_sources(args.source_ref, paths=loaded_paths()))
            need(pin_sources(args.source_ref, paths=[ROOT / p for p in pins]) == pins, "Executed extraction source pins changed")
        except BaseException as error:
            result["complete"] = False; result["cleanup_errors"].append("source_pins: " + repr(error))
        result.update(last_extraction_stage=result["stage"], source_files=pins, execution_inputs=execution.receipt(), total_seconds=time.monotonic() - began,
            stage_memory=stages.summary(), stage="closed")
        stages.close(); publish_final(out, result)
    need(result["complete"], "Frozen shield extraction incomplete; inspect SHIELD_FROZEN_EXTRACT.json")


if __name__ == "__main__": main()
