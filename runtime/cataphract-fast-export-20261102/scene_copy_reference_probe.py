"""Asset-free Scene.copy compositor-reference diagnostic; Root launches only.

Raw native pointers and Python identities are durably recorded before any
classification guard or copied-node normalization. This is evidence collection,
not a production acceptance rule for any observed reference category.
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
sys.path.insert(0, str(HERE))  # Blender -P does not supply the script directory.
ROOT = HERE.parents[1]
MAX_OUTPUT_BYTES = 2**20
MAX_JOB_BYTES = 2*2**30


def need(value, message):
    if not value:
        raise RuntimeError(message)


def pointer(value):
    return value.as_pointer() if value is not None else 0


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
        allow_nan=False).encode()).hexdigest()


def publish(path, value):
    raw = (json.dumps(value, indent=2, allow_nan=False)+"\n").encode()
    need(len(raw) <= MAX_OUTPUT_BYTES//4, "Scene-copy receipt exceeds256KiB")
    temporary = path.with_suffix(path.suffix+".pending")
    with temporary.open("xb") as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())
    temporary.replace(path)
    from frozen_pose import _file_sha
    return dict(bytes=path.stat().st_size, sha256=_file_sha(path))


def reference_record(value, source, copied):
    p = pointer(value)
    classification = ("none" if value is None else "source" if p == pointer(source)
        else "copy" if copied is not None and p == pointer(copied) else "foreign")
    return dict(pointer=p, name=getattr(value, "name", None),
        rna_type=getattr(getattr(value, "bl_rna", None), "identifier", None),
        native_classification=classification, python_is_none=value is None,
        python_is_source=value is source, python_is_copy=copied is not None and value is copied)


def scene_record(scene, source, copied):
    tree = scene.node_tree
    nodes = []
    for node in tuple(tree.nodes) if tree is not None else ():
        row = dict(pointer=pointer(node), name=node.name, type=node.type,
            id_data_pointer=pointer(node.id_data), python_id_data_is_tree=node.id_data is tree)
        if node.type == "R_LAYERS":
            row.update(layer=node.layer, scene=reference_record(node.scene, source, copied))
        nodes.append(row)
    return dict(pointer=pointer(scene), name=scene.name, users=int(scene.users),
        id_data_pointer=pointer(scene.id_data), use_nodes=bool(scene.use_nodes),
        tree=dict(pointer=pointer(tree), name=getattr(tree, "name", None),
            rna_type=getattr(getattr(tree, "bl_rna", None), "identifier", None),
            embedded=bool(tree.is_embedded_data) if tree is not None else None,
            id_data_pointer=pointer(tree.id_data) if tree is not None else 0),
        nodes=nodes, links=[] if tree is None else sorted((pointer(link.from_node),
            link.from_socket.identifier, pointer(link.to_node), link.to_socket.identifier) for link in tree.links))


def source_graph(scene, native):
    """Own graph fields, excluding incoming users added by the copied Scene."""
    tree = scene.node_tree
    return dict(scene_pointer=pointer(scene), use_nodes=bool(scene.use_nodes),
        tree_pointer=pointer(tree), tree_settings=native.scalars(tree),
        nodes=[dict(pointer=pointer(node), settings=native.scalars(node),
            id_data_pointer=pointer(node.id_data),
            scene_pointer=pointer(node.scene) if node.type == "R_LAYERS" else None)
            for node in tree.nodes],
        links=sorted((pointer(link.from_node), link.from_socket.identifier,
            pointer(link.to_node), link.to_socket.identifier) for link in tree.links))


def guard_independent_copy(observation):
    """Guard ownership/tree identity only; reference categories are observations."""
    source, copied = observation["source"], observation["copy"]
    need(source["pointer"] > 0 and copied["pointer"] > 0 and source["pointer"] != copied["pointer"]
        and source["tree"]["pointer"] > 0 and copied["tree"]["pointer"] > 0
        and source["tree"]["pointer"] != copied["tree"]["pointer"]
        and source["tree"]["embedded"] is True and copied["tree"]["embedded"] is True,
        "Native Scene.copy must own an independent embedded compositor")
    need(len(source["nodes"]) == len(copied["nodes"]) == 1
        and source["nodes"][0]["type"] == copied["nodes"][0]["type"] == "R_LAYERS"
        and source["nodes"][0]["pointer"] != copied["nodes"][0]["pointer"]
        and source["nodes"][0]["id_data_pointer"] == source["tree"]["pointer"]
        and copied["nodes"][0]["id_data_pointer"] == copied["tree"]["pointer"]
        and not source["links"] and not copied["links"],
        "Exact independent owned RenderLayers nodes required")
    need(source["nodes"][0]["scene"]["pointer"] == source["pointer"],
        "The diagnostic source RenderLayers must remain self-bound")
    return dict(complete=True, independent_native_scene_tree_and_node=True,
        reference_category_accepted_for_production=False)


def normalize_owned_copy(source, copied, owner, observation):
    """Cleanup-only setter on the exact independently copied node, after proof."""
    guard_independent_copy(observation)
    need(pointer(source) in owner.owned["scenes"] and pointer(copied) in owner.owned["scenes"]
        and pointer(copied) not in owner.before["scenes"], "Exact newly owned copied Scene required")
    node, = tuple(copied.node_tree.nodes)
    need(pointer(node) == observation["copy"]["nodes"][0]["pointer"]
        and pointer(node.id_data) == pointer(copied.node_tree)
        and pointer(copied.node_tree) == observation["copy"]["tree"]["pointer"],
        "Copied node identity changed after raw observation")
    before = reference_record(node.scene, source, copied)
    node.scene = copied
    after = reference_record(node.scene, source, copied)
    need(after["pointer"] == pointer(copied), "Owned copied node self-reference did not read back")
    return dict(complete=True, before=before, after=after,
        mutated_field="Only the known newly copied RenderLayers.scene; cleanup preparation only")


def run_fixture(bpy, out, stage):
    import frozen_pose as native
    result = dict(schema="cat-scene-copy-reference-api/1", complete=False, errors=[], cleanup_errors=[],
        render_calls=0, render_attempts=0, gpu_queries=0, source_assets_loaded=False,
        production_reference_policy_qualified=False, quality_equivalence_verified=False, installed=False)
    owner = native._Owner(bpy)
    source = copied = observation = None
    raw_recorded = normalized = False
    began = time.monotonic()
    try:
        stage("before_source_scene")
        source = owner.add("scenes", bpy.data.scenes.new("CAT_SceneCopy_Source"))
        source.use_nodes = True
        source.node_tree.nodes.clear()
        node = source.node_tree.nodes.new("CompositorNodeRLayers")
        node.scene = source; node.layer = source.view_layers[0].name
        original = source_graph(source, native)
        stage("before_native_scene_copy")
        copied = owner.add("scenes", source.copy())
        observation = dict(schema="cat-scene-copy-raw-reference/1",
            source=scene_record(source, source, copied), copy=scene_record(copied, source, copied),
            python_scene_is=source is copied, python_tree_is=source.node_tree is copied.node_tree,
            source_graph_before=original, source_graph_after_copy=source_graph(source, native))
        # This durable publication precedes all copy/reference guards and setters.
        raw_pin = publish(out/"SCENE_COPY_RAW.json", observation)
        raw_recorded = True
        result["raw_observation"] = dict(file="SCENE_COPY_RAW.json", **raw_pin,
            semantic_sha256=digest(observation))
        result["independence"] = guard_independent_copy(observation)
        need(observation["source_graph_after_copy"] == original,
            "Native Scene.copy changed the owned source compositor graph")
        result["normalization"] = normalize_owned_copy(source, copied, owner, observation)
        normalized = True
        need(source_graph(source, native) == original, "Copied-node normalization changed the source graph")
        owner.preflight()
        result["source_graph_exact_before_owner_close"] = True
        result["observed_reference"] = observation["copy"]["nodes"][0]["scene"]
        result["complete"] = True
    except BaseException as error:
        result["errors"].append(repr(error)); result["traceback"] = traceback.format_exc()[-32768:]
    finally:
        if copied is not None and raw_recorded and not normalized:
            try:
                result["cleanup_normalization"] = normalize_owned_copy(source, copied, owner, observation)
            except BaseException as error: result["cleanup_errors"].append("copied-node preparation: "+repr(error))
        try:
            stage("before_owned_scene_cleanup")
            result["native_cleanup"] = owner.close()
        except BaseException as error: result["cleanup_errors"].append("strict owner cleanup: "+repr(error))
        result["seconds"] = time.monotonic()-began
        result["complete"] = bool(result["complete"] and not result["errors"] and not result["cleanup_errors"])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("start-token", "out"):
        parser.add_argument("--"+name, required=True, type=Path)
    parser.add_argument("--source-ref", required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else None)
    from hybrid_batch_probe import pin_sources, current_memory_sampler, StageLog
    from assembly_probe import await_budget
    helpers = ("scene_copy_reference_probe.py", "frozen_pose.py", "frozen_shader_fields.py",
        "cycles_callback_probe.py", "hybrid_batch_probe.py", "assembly_probe.py", "material_probe.py")
    pins = pin_sources(args.source_ref, paths=[HERE/name for name in helpers])
    budget = await_budget(args.start_token)
    need(type(budget) is int and 0 < budget <= MAX_JOB_BYTES, "Scene-copy API requires at most2GiB hard Job")
    sample, startup = current_memory_sampler()
    need(sample()["job_limit_bytes"] == budget, "Actual Scene-copy hard Job differs from START")
    out, work = args.out.resolve(), (ROOT/"_work/cataphract-fast-export-20261102").resolve()
    need(out != work and out.is_relative_to(work), "Fresh owned Scene-copy output required")
    out.mkdir(parents=True, exist_ok=True)
    need(not any(out.iterdir()), "Preserve prior Scene-copy evidence")
    import bpy
    need(bpy.app.background and bpy.app.version == (4, 4, 0) and bpy.app.build_hash == b"05377985c527",
        "Pinned background Blender4.4.0/05377985c527 required")
    stage = StageLog(out/"stages.jsonl", sample, max_rows=16)
    result = run_fixture(bpy, out, stage)
    try:
        loaded = [Path(module.__file__).resolve() for module in tuple(sys.modules.values())
            if isinstance(getattr(module, "__file__", None), str)
            and Path(module.__file__).resolve().is_relative_to(ROOT)
            and Path(module.__file__).suffix == ".py"]
        pins.update(pin_sources(args.source_ref, paths=loaded))
        need(pin_sources(args.source_ref, paths=[ROOT/name for name in pins]) == pins,
            "Scene-copy executed source bookend changed")
        need(sum(path.stat().st_size for path in out.iterdir() if path.is_file()) <= MAX_OUTPUT_BYTES//2,
            "Scene-copy raw evidence exceeds finite output budget")
    except BaseException as error:
        result["errors"].append("source/output bookend: "+repr(error)); result["complete"] = False
    result.update(source_ref=args.source_ref, source_files=pins, hard_job_bytes=budget,
        memory_startup=startup, stage_memory=stage.summary())
    stage.close(); publish(out/"SCENE_COPY_API.json", result)
    need(result["complete"], "Scene-copy diagnostic incomplete; raw evidence retained")


if __name__ == "__main__": main()
