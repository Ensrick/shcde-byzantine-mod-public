"""Tiny native exact derived-material interning API fixture; no render/GPU query.

Root alone launches this committed fixture under the existing bounded START.
The original catalogue/source owner and authoritative tile rewrite are reused.
No production actor, texture, scene, appearance or game installation is loaded.
"""
import argparse
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import traceback
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
ROOT = HERE.parents[1]
MAX_JOB_BYTES = 2 * 2**30
MAX_OUTPUT_BYTES = 2**20
MAX_REPORT_BYTES = 256 * 2**10


def need(value, message):
    if not value:
        raise RuntimeError(message)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
        allow_nan=False).encode()).hexdigest()


def publish(path, value):
    raw = (json.dumps(value, indent=2, allow_nan=False) + "\n").encode()
    need(len(raw) <= MAX_REPORT_BYTES, "Exact tile-material API receipt exceeds256KiB")
    temporary = path.with_suffix(path.suffix + ".pending")
    with temporary.open("xb") as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())
    temporary.replace(path)


def rewrite_proof(material, coordinate):
    """Inspect the real RNA links produced by the unchanged tile compiler."""
    tree = material.node_tree
    attributes = [node for node in tree.nodes if node.type == "ATTRIBUTE"
        and node.attribute_type == "GEOMETRY" and node.attribute_name == "CAT_Native_Coord_fixture"]
    need(len(attributes) == 1 and len(attributes[0].outputs["Vector"].links) == 1,
        "Native tile object coordinates did not become the exact geometry attribute")
    original_nodes = [node for node in tree.nodes if node.type == "TEX_COORD" and node.object == coordinate]
    need(len(original_nodes) == 1 and not original_nodes[0].outputs["Object"].is_linked,
        "Derived tile retained an active original coordinate-object link")
    aovs = [node for node in tree.nodes if node.type == "OUTPUT_AOV" and node.aov_name == "CAT_NATIVE_Z"]
    need(len(aovs) == 1 and len(aovs[0].inputs["Value"].links) == 1,
        "Exact native depth AOV association is missing")
    subtract = aovs[0].inputs["Value"].links[0].from_node
    need(subtract.type == "MATH" and subtract.operation == "SUBTRACT" and not subtract.use_clamp
        and len(subtract.inputs[0].links) == len(subtract.inputs[1].links) == 1,
        "Native depth offset is not the original unclamped subtract")
    camera, index = subtract.inputs[0].links[0], subtract.inputs[1].links[0]
    need(camera.from_node.type == "CAMERA" and camera.from_socket.name == "View Z Depth"
        and index.from_node.type == "OBJECT_INFO" and index.from_socket.name == "Object Index",
        "Native depth offset changed its exact camera/object-index inputs")
    return dict(geometry_attribute="CAT_Native_Coord_fixture", depth_expression="Camera.View Z Depth - Object Index",
        actual_native_links_checked=True)


def release_derivatives(bpy, values, canonical_pointers):
    """Only explicitly new zero-user material copies belong to this fixture."""
    for value in tuple(values):
        need(value.as_pointer() not in canonical_pointers and value.library is None
            and not value.use_fake_user and not value.use_extra_user and value.users == 0
            and not bpy.data.user_map(subset={value}).get(value),
            "Derived material has foreign users; preserve native IDs")
    for value in tuple(values):
        bpy.data.materials.remove(value, do_unlink=False)
        values.remove(value)
    return dict(complete=True, remaining_owned_ids=0)


def release_duplicate_coordinates(source):
    """Release only declared synthetic duplicate references before old cleanup."""
    coordinate = getattr(source, "api_coordinate", None)
    if coordinate is None:
        return
    for material in getattr(source, "material_roots", ()):
        if material is source.extra_material:
            continue  # Existing close_source owns this original reference.
        for node in material.node_tree.nodes:
            if node.type == "TEX_COORD" and node.object is coordinate:
                need(material in source.owned["materials"] and node.id_data is material.node_tree,
                    "Synthetic duplicate coordinate reference is not fixture-owned")
                node.object = None
                need(node.object is None, "Synthetic duplicate coordinate reference did not release")


def run_fixture(bpy, np, cycles, out, stage):
    import frozen_catalogue as catalogue
    from frozen_catalogue_probe import make_source
    from catalogue_snapshot_api_probe import configure_source, close_source
    from frozen_pose_probe import native_state, cycles_registration, texture_file_state
    from exact_tile_materials import ExactTileMaterials, record_bytes
    from catalogue_pool import _CompactPool
    from hybrid_batch import TILED
    result = dict(schema="cat-exact-tile-materials-api/1", complete=False, errors=[], cleanup_errors=[],
        source_assets_loaded=False, synthetic_fixture_only=True, render_attempts=0, render_calls=0, gpu_queries=0,
        quality_equivalence_verified=False, full170_input_qualified=False, complete_bank=False, installed=False,
        coverage="Actual complete material fields, exact interner and unchanged tile-material RNA rewrite")
    source, derivatives = None, []
    canonical_pointers = set()
    factory, registration = native_state(bpy), cycles_registration(bpy, cycles)
    began = time.monotonic()
    try:
        stage("source_build")
        source = make_source(bpy, np, cycles, out); source.build()
        configure_source(source, bpy)
        identical = source.own("materials", source.extra_material.copy())
        identical.name = "CAT_Exact_Tile_Duplicate"
        distinct = source.own("materials", source.extra_material.copy())
        distinct.name = "CAT_Exact_Tile_Distinct"
        distinct.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .53125
        source.material_roots += (identical, distinct)
        originals = {material.name: material for material in source.material_roots}
        canonical_pointers = {material.as_pointer() for material in originals.values()}
        original = catalogue.catalogue_fields(bpy, np, source.scene, source.material_roots)
        records = original["materials"]
        need(record_bytes(records[source.extra_material.name]) == record_bytes(records[identical.name])
            and record_bytes(records[source.extra_material.name]) != record_bytes(records[distinct.name]),
            "Actual native complete field witnesses did not establish equal/unequal originals")
        source_state = native_state(bpy)
        texture = texture_file_state(source.texture_path)
        registry = ExactTileMaterials(records, originals)

        def original_material(value):
            need(value.name in originals and originals[value.name] is value
                and value.as_pointer() in canonical_pointers, "Unknown native source material")
            return value

        def copied_material(value):
            original_material(value)
            copied = value.copy()
            derivatives.append(copied)  # Own before any fallible node rewrite.
            need(copied.as_pointer() not in canonical_pointers and copied.users == 0,
                "Native derivative material copy is not a distinct unused owned ID")
            return copied

        context = SimpleNamespace(tile_mats={}, coordinate_by_copy={source.api_coordinate.as_pointer(): "fixture"},
            mask_mode="native", material=lambda value: SimpleNamespace(copy=lambda: copied_material(value)))
        dispatch = SimpleNamespace(_exact_tile_materials=registry, input=SimpleNamespace(material=original_material),
            _pool_module=SimpleNamespace(TILED=TILED), _tile_context=context)
        stage("authoritative_tile_rewrite")
        first = _CompactPool.tile_material(dispatch, "source", source.extra_material)
        duplicate = _CompactPool.tile_material(dispatch, "duplicate", identical)
        unequal = _CompactPool.tile_material(dispatch, "distinct", distinct)
        need(first[0] is duplicate[0] and first[0] is not unequal[0]
            and first[1] is duplicate[1] is unequal[1] is None and len(derivatives) == 2
            and len(context.tile_mats) == 2,
            "Exact native original aliases did not retain one authoritative derivative")
        result["native_rewrite"] = [rewrite_proof(value, source.api_coordinate) for value in derivatives]
        result["interner"] = registry.report()
        need(result["interner"]["saved_derivative_copies"] == 1,
            "Actual duplicate source did not avoid its derivative copy")
        registry.verify_records(records, originals)
        need(catalogue.catalogue_fields(bpy, np, source.scene, source.material_roots) == original,
            "Actual tile compilation changed source canonical fields")
        result["source_fields_exact_with_derivatives"] = True
        try:
            registry.representative(source.scene.world)
        except RuntimeError:
            result["foreign_native_id_refused"] = True
        else:
            raise RuntimeError("Foreign native ID entered exact material registry")
        altered = deepcopy(records)
        altered[identical.name]["custom"]["new_metadata"] = "must_be_detected"
        try:
            registry.verify_records(altered, originals)
        except RuntimeError:
            result["changed_full_record_refused"] = True
        else:
            raise RuntimeError("Changed material witness entered exact material registry")
        stage("derivative_cleanup")
        result["derivative_cleanup"] = release_derivatives(bpy, derivatives, canonical_pointers)
        need(native_state(bpy) == source_state
            and catalogue.catalogue_fields(bpy, np, source.scene, source.material_roots) == original,
            "Derived cleanup changed original IDs/users/incoming refs or canonical fields")
        need(texture_file_state(source.texture_path) == texture, "Synthetic PNG source changed")
        result["source_main_and_fields_exact_after_derivative_cleanup"] = True
        result["source_fields_sha256"] = digest(original)
        stage("source_cleanup")
        release_duplicate_coordinates(source)
        result["source_cleanup"] = close_source(source); source = None
        need(native_state(bpy) == factory and cycles_registration(bpy, cycles) == registration,
            "Native tile-material fixture did not restore exact factory Main/context/registration")
        result["factory_main_context_registration_exact"] = True
        result["complete"] = True
    except BaseException as error:
        result["errors"].append(repr(error)); result["traceback"] = traceback.format_exc()[-32768:]
    finally:
        if derivatives:
            try: result["derivative_cleanup"] = release_derivatives(bpy, derivatives, canonical_pointers)
            except BaseException as error: result["cleanup_errors"].append("derivatives: " + repr(error))
        if source is not None and not derivatives:
            try:
                release_duplicate_coordinates(source)
                result["source_cleanup"] = close_source(source); source = None
            except BaseException as error: result["cleanup_errors"].append("source: " + repr(error))
        result["seconds"] = time.monotonic() - began
        result["complete"] = bool(result["complete"] and not result["errors"] and not result["cleanup_errors"])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("start-token", "out"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--source-ref", required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
    from hybrid_batch_probe import pin_sources, source_paths, current_memory_sampler, StageLog
    from assembly_probe import await_budget
    names = ("exact_tile_materials_probe.py", "exact_tile_materials.py", "catalogue_pool.py",
        "catalogue_snapshot_api_probe.py", "frozen_catalogue_probe.py", "frozen_catalogue.py",
        "frozen_pose.py", "frozen_shader_fields.py", "frozen_pose_probe.py", "cycles_callback_probe.py",
        "cycles_readback_probe.py", "eevee_api_probe.py", "cycles_readback.py", "variant_materials.py")
    pins = pin_sources(args.source_ref, paths=source_paths() + [HERE / name for name in names])
    budget = await_budget(args.start_token)
    need(type(budget) is int and 0 < budget <= MAX_JOB_BYTES, "Exact tile API requires at most2GiB hard Job")
    sample, startup = current_memory_sampler()
    need(sample()["job_limit_bytes"] == budget, "Actual exact tile-material Job differs from START")
    out, work = args.out.resolve(), (ROOT / "_work/cataphract-fast-export-20261102").resolve()
    need(out != work and out.is_relative_to(work), "Fresh owned exact tile-material output required")
    out.mkdir(parents=True, exist_ok=True); need(not any(out.iterdir()), "Preserve previous exact tile-material evidence")
    import bpy
    import numpy as np
    import cycles
    need(bpy.app.background and bpy.app.version == (4, 4, 0) and bpy.app.build_hash == b"05377985c527",
        "Pinned background Blender4.4.0 required")
    stage = StageLog(out / "stages.jsonl", sample, max_rows=24)
    result = run_fixture(bpy, np, cycles, out, stage)
    try:
        loaded = [Path(module.__file__).resolve() for module in tuple(sys.modules.values())
            if isinstance(getattr(module, "__file__", None), str) and Path(module.__file__).resolve().is_relative_to(ROOT)
            and Path(module.__file__).suffix == ".py"]
        pins.update(pin_sources(args.source_ref, paths=loaded))
        need(pin_sources(args.source_ref, paths=[ROOT / name for name in pins]) == pins,
            "Executed exact tile-material source changed")
        need(sum(path.stat().st_size for path in out.rglob("*") if path.is_file()) <= MAX_OUTPUT_BYTES - MAX_REPORT_BYTES,
            "Exact tile-material fixture exceeds1MiB output")
    except BaseException as error:
        result["errors"].append("source/output bookend: " + repr(error)); result["complete"] = False
    result.update(source_ref=args.source_ref, source_files=pins, hard_job_bytes=budget,
        memory_startup=startup, stage_memory=stage.summary())
    stage.close(); publish(out / "EXACT_TILE_MATERIALS_API.json", result)
    need(result["complete"], "Exact tile-material native API incomplete; bounded evidence retained")


if __name__ == "__main__":
    main()
