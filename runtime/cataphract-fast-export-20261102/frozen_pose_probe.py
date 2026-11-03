"""Asset-free native frozen-pose writer/append API gate; never a renderer.

The source owner, builder and loader have separate lifetimes. All source IDs
must close back to factory Main before the library is appended in stage two.
Root launches the committed fixture; importing this file does not import bpy.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
MAX_JOB_BYTES = 2 * 1024**3
MAX_FILE_BYTES = 16 * 1024**2


def need(value, message):
    if not value:
        raise RuntimeError(message)


def primitive(value):
    raw = json.dumps(value, allow_nan=False)
    need(len(raw.encode("utf-8")) <= 512 * 1024, "Bounded frozen API receipt required")
    return json.loads(raw)


def publish(path, result):
    pending = path.with_suffix(".pending")
    pending.write_text(json.dumps(primitive(result), indent=2) + "\n", encoding="utf-8")
    pending.replace(path)


def native_state(bpy):
    from cycles_callback_probe import main_ids, source_state, context_state
    incoming = bpy.data.user_map()
    need(len(incoming) <= 4096, "Tiny fixture Main bound exceeded")
    return primitive(dict(fields=source_state(main_ids(bpy.data)), context=context_state(bpy),
        incoming={str(item.as_pointer()): dict(type=type(item).__name__, name=item.name,
            users=item.users, fake=bool(item.use_fake_user), extra=bool(getattr(item, "use_extra_user", False)),
            owners=sorted((type(user).__name__, user.as_pointer()) for user in users))
            for item, users in incoming.items()}))


def source_state(owner):
    from cycles_callback_probe import source_state as original
    ids = {kind: {item.as_pointer(): item for item in values} for kind, values in owner.owned.items()}
    return primitive(dict(fields=original(ids),
        slots={obj.name: dict(data=[m.as_pointer() if m else 0 for m in obj.data.materials],
            effective=[(slot.link, slot.material.as_pointer() if slot.material else 0) for slot in obj.material_slots],
            auto_texspace=bool(obj.data.use_auto_texspace), texspace_location=list(obj.data.texspace_location),
            texspace_size=list(obj.data.texspace_size)) for obj in owner.mesh_objects},
        coordinates=[dict(material=mat.as_pointer(), tree=mat.node_tree.as_pointer(), node=node.as_pointer(),
            object=node.object.as_pointer() if node.object else 0) for mat, node in owner.coordinate_nodes]))


def bindings(scene):
    rows = {}
    for obj in scene.objects:
        if obj.type == "MESH":
            rows[obj.name] = dict(object=obj.as_pointer(), mesh=obj.data.as_pointer(),
                slots=[(slot.link, slot.material.as_pointer() if slot.material else 0) for slot in obj.material_slots],
                visible_camera=bool(obj.visible_camera), hide_render=bool(obj.hide_render))
    need(len(rows) == 2, "Exact two-mesh frozen API coverage required")
    return primitive(rows)


def self_layer(scene):
    nodes = [node for node in scene.node_tree.nodes if node.type == "R_LAYERS"]
    need(len(scene.view_layers) == len(nodes) == 1 and scene.node_tree.is_embedded_data
         and nodes[0].scene is scene and nodes[0].layer == scene.view_layers[0].name,
         "Owned frozen compositor must reference its own exact scene/view layer")
    return dict(scene=scene.as_pointer(), collection=scene.collection.as_pointer(),
        tree=scene.node_tree.as_pointer(), render_layer=nodes[0].as_pointer(), source_scene=nodes[0].scene.as_pointer())


def source_owner(bpy, np, cycles, out):
    from eevee_api_probe import EeveeAPIFixture
    from cycles_callback_probe import Fixture
    from cycles_readback_probe import ReadbackFixture

    class Source(EeveeAPIFixture):
        def __init__(self):
            super().__init__(bpy, np, cycles, out)
            self.coordinate_nodes = []

        def build(self):
            Fixture.build(self)  # Actual existing tiny source builder, no render/run.
            self.camera.location = (1.25, 0., 3.)
            self.camera.data.ortho_scale = 6.
            self.mesh_objects = [obj for obj in self.owned["objects"] if obj.type == "MESH"]
            first = self.mesh_objects[0]
            first.name = "CAT_Frozen_Source_DATA"
            first.data.use_auto_texspace = False
            first.data.texspace_location = (.125, .25, .5)
            first.data.texspace_size = (.75, 1.25, 2.)
            coord = self.own("objects", bpy.data.objects.new("CAT_Frozen_Source_Coord", None))
            self.scene.collection.objects.link(coord)
            coord.location = (.13, .27, .41)
            coord.rotation_euler = (.1, .2, .3)
            self.coordinates = (coord,)
            mesh = self.own("meshes", first.data.copy())
            mesh.name = "CAT_Frozen_Source_OBJECT_Mesh"
            mesh.use_auto_texspace = True
            second = self.own("objects", bpy.data.objects.new("CAT_Frozen_Source_OBJECT", mesh))
            self.scene.collection.objects.link(second)
            second.location.x = 2.5
            material = self.own("materials", self.material.copy())
            material.name = "CAT_Frozen_Source_Override"
            second.material_slots[0].link = "OBJECT"
            second.material_slots[0].material = material
            self.material_pair = (self.material, material)
            for index, mat in enumerate(self.material_pair):
                tree = mat.node_tree
                coordinate = tree.nodes.new("ShaderNodeTexCoord")
                self.coordinate_nodes.append((mat, coordinate))
                coordinate.object = coord
                mix = tree.nodes.new("ShaderNodeMixRGB")
                mix.blend_type = "MIX"; mix.inputs[0].default_value = .25 + index * .5
                tree.links.new(coordinate.outputs["Generated"], mix.inputs[1])
                tree.links.new(coordinate.outputs["Object"], mix.inputs[2])
                tree.links.new(mix.outputs[0], tree.nodes.get("Principled BSDF").inputs["Base Color"])
            self.mesh_objects = (first, second)
            self.scene.use_nodes = True; self.scene.render.use_compositing = True
            self.scene.node_tree.nodes.clear()
            with bpy.context.temp_override(scene=self.scene, view_layer=self.scene.view_layers[0]):
                self.render_layer = self.scene.node_tree.nodes.new("CompositorNodeRLayers")
                self.render_layer.scene = self.scene
                self.render_layer.layer = self.scene.view_layers[0].name
            bpy.context.view_layer.update()
            self_layer(self.scene)

        def close(self):
            if self.coordinate_nodes:
                # Native owner policy is unchanged. Only fixture-owned shader
                # references are released, after complete source/Main preflight.
                ReadbackFixture.pre_close_guard(self)
                owned = {mat.as_pointer() for mat in self.owned["materials"]}
                for mat, node in self.coordinate_nodes:
                    need(mat.as_pointer() in owned and node.id_data is mat.node_tree
                         and node.object is self.coordinates[0], "Unknown fixture coordinate reference")
                released = []
                for mat, node in self.coordinate_nodes:
                    released.append(dict(material=mat.as_pointer(), node=node.as_pointer(), object=node.object.as_pointer()))
                    node.object = None
                    need(node.object is None, "Fixture coordinate reference release failed")
                self.result["owned_coordinate_references_released"] = released
                self.coordinate_nodes.clear()
            super().close()  # Existing owned self-RLayers and extra-user policy.

    return Source()


def run_fixture(bpy, np, cycles, out, stage, *, api=None, make_source=None,
                factory_snapshot=None, input_snapshot=None, read_bindings=None, check_layer=None):
    if api is None:
        import frozen_pose as api
    make_source = make_source or source_owner
    factory_snapshot = factory_snapshot or native_state
    input_snapshot = input_snapshot or source_state
    read_bindings = read_bindings or bindings
    check_layer = check_layer or self_layer
    out = Path(out)
    before = factory_snapshot(bpy)
    source = builder = loader = None
    result = dict(schema="cat-frozen-pose-api/1", complete=False, errors=[], cleanup_errors=[],
        source_assets_loaded=False, render_attempts=0, quality_equivalence_verified=False, promoted=False,
        phase_order=[], source_version=dict(background=bpy.app.background, version=list(bpy.app.version),
            build_hash=bpy.app.build_hash.decode("ascii")))

    def closed(value, name):
        receipt = value.close()
        # Existing source fixture reports its cleanup in result; new helper
        # scopes return explicit cleanup receipts.
        if receipt is None: receipt = value.result.get("cleanup", {})
        need(receipt.get("complete") is True and receipt.get("remaining_owned_ids", 0) == 0,
             name + " cleanup incomplete")
        result[name] = primitive(receipt)

    try:
        stage("frozen_api.before_source")
        source = make_source(bpy, np, cycles, out)
        source.build(); result["phase_order"].append("source_built")
        source_main = factory_snapshot(bpy)
        original = input_snapshot(source)
        result["source_inputs_before"] = primitive(original)
        a, b = source.material_pair
        first, second = source.mesh_objects
        cases = (api.FrozenCase("A", (api.FrozenBinding(first, (a,)), api.FrozenBinding(second, (b,)))),
                 api.FrozenCase("B", (api.FrozenBinding(first, (b,)), api.FrozenBinding(second, (a,)))))
        spec = api.FrozenPoseSpec(source.scene, tuple(source.mesh_objects), cases,
            coordinates=tuple(source.coordinates), lights=tuple(source.lights), name="CAT_FrozenPose_API")
        builder = api.FrozenPoseBuilder(bpy, np, spec)
        result["build"] = primitive(builder.build())
        need(result["build"].get("complete") is True, "Frozen API build incomplete")
        result["scene_copy_identity"] = dict(source=check_layer(source.scene), frozen=check_layer(builder.scene))
        need(builder.scene is not source.scene and builder.scene.collection is not source.scene.collection
             and builder.scene.node_tree is not source.scene.node_tree, "Scene.copy embedded IDs alias source")
        need(input_snapshot(source) == original, "Frozen build changed source IDs/fields/users")
        builder.activate("A"); state_a = read_bindings(builder.scene)
        builder.activate("B"); state_b = read_bindings(builder.scene)
        builder.activate("A")
        need(state_a != state_b and read_bindings(builder.scene) == state_a, "Builder actual A/B/A binding transition failed")
        path = out / "FROZEN_API.blend"
        need(not path.exists(), "Preserve previous frozen API file")
        expected = primitive(builder.write(path)); result["write"] = expected
        need(path.is_file() and 0 < path.stat().st_size <= MAX_FILE_BYTES,
             "Bounded frozen API library was not written")
        result["library"] = dict(file=path.name, bytes=path.stat().st_size,
            sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        need(expected.get("schema") == "cat-frozen-pose-input/1"
             and expected.get("file") == {key: result["library"][key] for key in ("bytes", "sha256")}
             and expected.get("scene_name") == builder.scene.name and expected.get("active_case") == "A"
             and set(expected.get("cases", {})) == set(expected.get("case_fields", {})) == {"A", "B"},
             "Frozen API native library receipt does not bind exact file/cases")
        need(input_snapshot(source) == original, "Frozen activate/write changed source IDs/fields/users")
        closed(builder, "builder_cleanup"); builder = None
        need(input_snapshot(source) == original, "Builder cleanup changed source IDs/fields/users")
        need(factory_snapshot(bpy) == source_main, "Builder cleanup changed source Main/users/incoming/context")
        result["source_main_before_own_cleanup_exact"] = True
        result["source_inputs_exact"] = True
        closed(source, "source_cleanup"); source = None
        need(factory_snapshot(bpy) == before, "Source stage did not restore factory Main/users/context")
        result["source_factory_exact"] = True; result["phase_order"].append("source_closed_before_load")
        stage("frozen_api.before_clean_load")
        loader = api.FrozenPoseLoader(bpy, np, path, expected)
        scene = loader.load(); result["phase_order"].append("loaded_in_clean_factory")
        result["loaded_self_layer"] = check_layer(scene)
        result["load_verification"] = primitive(loader.verify())
        need(result["load_verification"].get("complete") is True, "Frozen API loaded fields differ")
        loader.activate("A"); loaded_a = read_bindings(scene)
        loader.activate("B"); loaded_b = read_bindings(scene)
        loader.activate("A")
        need(loaded_a != loaded_b and read_bindings(scene) == loaded_a, "Loader actual A/B/A binding transition failed")
        result["final_load_verification"] = primitive(loader.verify())
        need(result["final_load_verification"].get("complete") is True, "Loaded final A fields differ")
        closed(loader, "loader_cleanup"); loader = None
        need(factory_snapshot(bpy) == before, "Loader stage did not restore factory Main/users/context")
        result["loader_factory_exact"] = True
        result["phase_order"].append("loader_closed")
    except BaseException as error:
        result["errors"].append(repr(error))
        try: result["failure_diagnostic"] = primitive(getattr(error, "diagnostic", None))
        except BaseException as diagnostic: result["failure_observation_error"] = repr(diagnostic)
    finally:
        for name, value in (("loader_cleanup", loader), ("builder_cleanup", builder), ("source_cleanup", source)):
            if value is not None:
                try: closed(value, name)
                except BaseException as error: result["cleanup_errors"].append(name + ": " + repr(error))
        try:
            result["final_factory_exact"] = factory_snapshot(bpy) == before
            need(result["final_factory_exact"], "Final factory Main/users/incoming/context differs")
        except BaseException as error:
            result["cleanup_errors"].append("factory: " + repr(error))
    result["complete"] = not result["errors"] and not result["cleanup_errors"] and result.get("loader_factory_exact") is True
    return primitive(result)


def main():
    parser = argparse.ArgumentParser()
    for name in ("start-token", "out"): parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--source-ref", required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    from hybrid_batch_probe import pin_sources, source_paths, current_memory_sampler, StageLog
    from material_probe import await_start
    from execution_inputs import ExecutionInputs
    extra = [HERE / name for name in ("frozen_pose_probe.py", "frozen_pose.py", "eevee_api_probe.py",
        "cycles_readback_probe.py", "cycles_callback_probe.py", "cycles_readback.py", "execution_inputs.py")]
    pins = pin_sources(args.source_ref, paths=source_paths() + extra)
    execution = ExecutionInputs(ROOT, args.source_ref, "lance_walk")
    await_start(args.start_token)
    budget = json.loads(args.start_token.read_text(encoding="utf-8"))["jobCommitLimitBytes"]
    need(type(budget) is int and 0 < budget <= MAX_JOB_BYTES, "Frozen API requires at most2GiB hard Job")
    sample, startup = current_memory_sampler()
    need(sample()["job_limit_bytes"] == budget, "Actual frozen API Job differs from START")
    out = args.out.resolve(); work = (ROOT / "_work/cataphract-fast-export-20261102").resolve()
    need(out != work and out.is_relative_to(work), "Owned frozen API output directory required")
    out.mkdir(parents=True, exist_ok=True)
    need(not any(out.iterdir()), "Preserve previous frozen API evidence")
    import bpy
    import numpy as np
    import cycles
    need(bpy.app.background and bpy.app.version == (4, 4, 0) and bpy.app.build_hash == b"05377985c527",
         "Pinned background Blender4.4.0/05377985c527 required")
    stages = StageLog(out / "stages.jsonl", sample)
    try:
        result = run_fixture(bpy, np, cycles, out, stages)
    except BaseException as error:
        result = dict(complete=False, errors=["fixture entry: " + repr(error)], cleanup_errors=[],
            source_ownership_unverified=True, render_attempts=0, quality_equivalence_verified=False, promoted=False)
    try:
        execution.verify("frozen_api_final_close")
        loaded = [Path(module.__file__) for module in tuple(sys.modules.values())
            if isinstance(getattr(module, "__file__", None), str)
            and Path(module.__file__).is_relative_to(ROOT) and Path(module.__file__).suffix == ".py"]
        pins.update(pin_sources(args.source_ref, paths=loaded))
        need(pin_sources(args.source_ref, paths=[ROOT / name for name in pins]) == pins,
             "Frozen API executed source bookend changed")
    except BaseException as error:
        result["errors"].append("source bookend: " + repr(error)); result["complete"] = False
    result.update(source_ref=args.source_ref, source_files=pins, execution_inputs=execution.receipt(),
        hard_job_bytes=budget, memory_startup=startup, stage_memory=stages.summary())
    stages.close(); publish(out / "API_PROBE.json", result)
    need(result["complete"], "Frozen API incomplete; inspect API_PROBE.json")


if __name__ == "__main__": main()
