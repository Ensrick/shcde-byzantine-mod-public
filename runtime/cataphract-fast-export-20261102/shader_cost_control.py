"""Finite helmet-Noise cost control on an immutable evaluated actor archive.

The B arms intentionally change the appearance. They are performance controls,
never quality candidates or production exports. Originals and the expected
frozen witness are immutable. No actor constructor or evaluated source load.
"""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import shield_frozen_render as stock

SEQUENCE = (("stock_first", False), ("stock_repeat", False),
            ("neutral_first", True), ("neutral_repeat", True), ("stock_bookend", False))
TARGETS = (("R33_Worn_Steel_Tone", "Fac"),
           ("R33_Steel_Roughness", "Value"), ("R33_Subtle_Surface_Wear", "Height"))
NOISE = "R33_Steel_Mottle"
MAX_PIXELS = 160_000
MAX_BYTES = 64 * 2**20


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
        allow_nan=False).encode()).hexdigest()


def neutral_expected(original, materials):
    """Predict exact six link removals/default changes, without native rereads."""
    expected = copy.deepcopy(original)
    stock.need(len(materials) == 2 and len(set(materials)) == 2, "Exactly two actual helmet materials required")
    for name in materials:
        material = expected["materials"][name]
        stock.need(material["custom"]["gear_model"] == "sheffrator_helmet",
            "Noise control refuses nonhelmet materials")
        for graph in (material["full_tree"]["graph"], material["original_recipe"]["tree"]):
            edges = [[NOISE, "Fac", node, socket] for node, socket in TARGETS]
            outgoing = [edge for edge in graph["links"] if edge[0] == NOISE]
            stock.need(sorted(outgoing) == sorted(edges), "Exact three original Noise Fac edges required")
            graph["links"] = [edge for edge in graph["links"] if edge not in edges]
            nodes = {node["name"]: node for node in graph["nodes"]}
            stock.need(nodes[NOISE]["type"] == "ShaderNodeTexNoise", "Actual 3D Noise texture required")
            for node, socket in TARGETS:
                inputs = nodes[node]["inputs"]
                rows = [row for row in inputs if row[0] == socket]
                stock.need(len(rows) == 1 and type(rows[0][1]) in (int, float), "One scalar destination default required")
                rows[0][1] = .5
    return expected


def crop_from_points(points, width, height):
    """Original integer grid and six-pixel filter margin; no resolution change."""
    stock.need(points and all(len(p) == 3 and all(math.isfinite(v) for v in p) and p[2] > 0 for p in points),
        "Finite in-front native projected bounds required")
    left = math.floor(min(p[0] for p in points) * width) - 6
    right = math.ceil(max(p[0] for p in points) * width) + 6
    bottom = math.floor(min(p[1] for p in points) * height) - 6
    top = math.ceil(max(p[1] for p in points) * height) + 6
    stock.need(1 < left < right < width - 1 and 1 < bottom < top < height - 1,
        "Complete profile actor must fit original native canvas")
    stock.need((right-left) * (top-bottom) <= MAX_PIXELS, "Profile exceeds finite160000 pixel bound")
    return dict(width=right-left, height=top-bottom, canvas=[width, height],
        actual_native_border=dict(use_border=True, use_crop_to_border=True,
            border_min_x=(left+.001)/width, border_max_x=(right+.001)/width,
            border_min_y=(bottom+.001)/height, border_max_y=(top+.001)/height))


class ActorCostScope:
    """Own temporary camera visibility/crop and six exact graph link changes."""
    def __init__(self, bpy, np, loader, *, role):
        import frozen_pose
        from bpy_extras.object_utils import world_to_camera_view
        from mathutils import Vector
        stock.need(role in ("actor", "shield"), "Explicit actor or shield profile required")
        self.bpy, self.np, self.loader, self.api = bpy, np, loader, frozen_pose
        self.scene, self.role, self.active = loader.scene, role, False
        loader.verify()
        self.original = copy.deepcopy(loader.expected["case_fields"][loader.active_case])
        self.expected = copy.deepcopy(self.original)
        self.saved_flags = {ob.name: bool(ob.visible_camera) for ob in self.scene.objects if ob.type == "MESH"}
        self.saved_crop = {key: getattr(self.scene.render, key) for key in stock.CROP_FIELDS}
        self.materials = [name for name, material in loader.materials.items()
            if material.node_tree.nodes.get(NOISE) is not None]
        stock.need(len(self.materials) == 2, "Exactly two loaded helmet Noise graphs required")
        self.neutral = neutral_expected(self.original, self.materials)
        self.sockets = []
        for name in self.materials:
            tree = loader.materials[name].node_tree
            noise = tree.nodes[NOISE]
            stock.need(noise.noise_dimensions == "3D", "Actual original 3D Noise required")
            for node_name, socket_name in TARGETS:
                socket = tree.nodes[node_name].inputs[socket_name]
                stock.need(len(socket.links) == 1 and socket.links[0].from_node.as_pointer() == noise.as_pointer()
                    and socket.links[0].from_socket.identifier == "Fac", "Original exact Noise socket edge required")
                self.sockets.append((tree, noise.outputs["Fac"], socket, float(socket.default_value)))
        camera = self.scene.camera
        stock.need(camera.data.type == "ORTHO", "Profile supports actual native orthographic camera only")
        if role == "actor":
            objects = [ob for ob in self.scene.objects if ob.type == "MESH" and not ob.hide_render]
            stock.need(len(objects) == 36, "Exactly36 active-case meshes; keep inactive shield parts hidden")
            points = [tuple(world_to_camera_view(self.scene, camera, ob.matrix_world @ Vector(co)))
                for ob in objects for co in ob.bound_box]
            self.crop = crop_from_points(points, self.scene.render.resolution_x, self.scene.render.resolution_y)
        else:
            self.crop = dict(width=0, height=0, canvas=[self.scene.render.resolution_x, self.scene.render.resolution_y],
                actual_native_border=self.saved_crop)
        self.neutral_active = False

    def verify(self):
        self.loader.owner.preflight()
        actual = self.api.scene_fields(self.bpy, self.np, self.scene)
        stock.need(actual == self.expected, "Profile changed fields beyond its explicit declared scope")
        return dict(complete=True, exact_declared_scene_fields=True, witness_sha256=digest(actual))

    def apply(self, neutral):
        stock.need(not self.active and type(neutral) is bool, "One explicit finite profile arm required")
        self.active = True
        self.expected = copy.deepcopy(self.neutral if neutral else self.original)
        if self.role == "actor":
            for ob in self.scene.objects:
                if ob.type == "MESH" and not ob.hide_render:
                    ob.visible_camera = True
                    self.expected["objects"][ob.name]["flags"]["visible_camera"] = True
            for key, value in self.crop["actual_native_border"].items():
                setattr(self.scene.render, key, value)
                # Native render border storage is float32. Only this declared
                # property readback is used; every other expected field is fixed.
                self.expected["policy"]["render"][key] = getattr(self.scene.render, key)
            self.crop["actual_native_border"] = {key: getattr(self.scene.render, key) for key in stock.CROP_FIELDS}
        self.neutral_active = neutral
        if neutral:
            for tree, source, socket, before in self.sockets:
                tree.links.remove(socket.links[0])
                socket.default_value = .5
        return self.verify()

    def restore(self):
        if not self.active:
            return dict(complete=True, changed=False)
        self.verify()  # Refuse unexplained mutation before restoring owned edits.
        if self.neutral_active:
            for tree, source, socket, before in self.sockets:
                stock.need(not socket.is_linked and socket.default_value == .5, "Controlled Noise destination changed")
            for tree, source, socket, before in self.sockets:
                socket.default_value = before
                tree.links.new(source, socket)
        for ob in self.scene.objects:
            if ob.type == "MESH": ob.visible_camera = self.saved_flags[ob.name]
        for key, value in self.saved_crop.items(): setattr(self.scene.render, key, value)
        self.expected = self.original
        result = self.verify()
        self.active = self.neutral_active = False
        self.loader.verify()
        return dict(result, original_loader_witness_exact=True)


def publish(out, result):
    raw = (json.dumps(result, indent=2, allow_nan=False) + "\n").encode()
    stock.need(len(raw) <= 2*2**20, "Cost-control report exceeds2MiB")
    path = Path(out) / "SHADER_COST_CONTROL.json"
    pending = path.with_suffix(".pending")
    pending.write_bytes(raw); pending.replace(path)


def run(bpy, np, source, out, scratch, stage, *, role, api_only):
    import frozen_pose as api
    from cycles_callback_probe import main_ids, source_state, context_state
    result = dict(schema="cat-helmet-noise-cost-control/1", complete=False, stage="entry", errors=[], cleanup_errors=[], passes=[],
        role=role, api_only=api_only, quality_candidate=False, quality_equivalence_verified=False,
        production_export=False, installed=False, source_actor_loaded=False, native_render_attempts=0,
        control="B deliberately removes two helmet Noise branches; not a production optimization",
        coverage="One fixed source pose/facing; actor-primary profile is not the production core-only role")
    started = time.monotonic()
    factory_before = source_state(main_ids(bpy.data)); context_before = context_state(bpy)
    loader = device = factory = scope = control = None
    def close(name, action):
        try: result[name] = action()
        except BaseException as error: stock.failure(result, error, cleanup=name)
    try:
        factory = stock.FactoryImages(bpy); factory.check()
        loader = api.FrozenPoseLoader(bpy, np, source.blend, source.expected)
        loader.load()
        case = source.cases["shield_01"]
        loader.activate(case); loader.verify()
        stock.validate_film(loader.scene, source)
        control = ActorCostScope(bpy, np, loader, role=role)
        if role == "shield": control.crop = copy.deepcopy(source.crop)
        pixels = control.crop["width"] * control.crop["height"]
        stock.need(pixels * (13*20+2*24) + 4*2**20 <= MAX_BYTES, "Conservative profile output reservation exceeds64MiB")
        result.update(crop=control.crop, controlled_materials=control.materials, fixed_case=case)
        nodes = stock.output_nodes(loader.scene)
        if not api_only:
            device = stock.DeviceScope(bpy, tiny=False); result["device"] = device.apply()
        film = None
        for label, neutral in SEQUENCE:
            result["stage"] = label
            stock.need(time.monotonic()-started < 300, "Finite300s cost-control timeout")
            loader.verify(); row = dict(label=label, neutralized=neutral)
            row["controlled_witness"] = control.apply(neutral)
            state = stock.film_state(loader.scene)
            if film is None: film = state
            stock.need(state == film, "All five profile films/cameras/lights/seeds must match")
            row["film_sha256"] = digest(state)
            if not api_only:
                prefix = "cost_"+label+"_"
                scope = stock.OutputScope(loader.scene, nodes, control.crop, scratch, prefix)
                redirected = scope.apply()
                stage("before_cost_render", label=label, neutralized=neutral)
                began = time.monotonic(); result["native_render_attempts"] += 1
                with bpy.context.temp_override(scene=loader.scene, view_layer=loader.scene.view_layers[0]):
                    bpy.context.view_layer.update()
                    stock.need(bpy.ops.render.render(scene=loader.scene.name, write_still=False) == {"FINISHED"}, "Stock render failed")
                row["render_seconds"] = time.monotonic()-began
                stage("after_cost_render", label=label)
                stock.need(scope.state() == redirected, "Profile render changed owned output paths/crop")
                factory.check()
                arrays, info, files = stock.read_fields(bpy, np, scratch, prefix,
                    (control.crop["width"], control.crop["height"]))
                row["native_info"] = info
                row["array_hashes"] = {key: dict(shape=list(value.shape), dtype=str(value.dtype),
                    bytes=value.nbytes, sha256=hashlib.sha256(value.tobytes(order="C")).hexdigest())
                    for key, value in arrays.items()}
                row["temporary_exrs"] = list(files.values())
                # Retain only one warm B and final A, using original production
                # RGBA/depth/team fields. No response/hypothesis archives.
                if label in ("neutral_repeat", "stock_bookend"):
                    row["archive"] = stock.archive(Path(out)/(label+".npz"),
                        {key: arrays[key] for key in ("rgba", "depth", "team")}, np, MAX_BYTES//3)
                arrays = None
                for item in files.values():
                    path = Path(item["path"])
                    stock.need(stock.pin(path, 20*pixels+65536) == item, "Owned EXR changed before retirement")
                    path.unlink()
                stock.need(not any(Path(scratch).iterdir()), "Owned EXRs remain")
                row["temporary_exrs_removed"] = True
                row["output_restore"] = scope.restore(); scope = None
            row["source_restore"] = control.restore()
            factory.check()
            result["passes"].append(row)
            publish(out, result)
        result["complete"] = True
    except BaseException as error:
        stock.failure(result, error)
        (Path(out)/"FAILED.log").write_bytes(traceback.format_exc().encode()[-64*1024:])
    finally:
        if scope is not None: close("final_output_restore", scope.restore)
        if control is not None: close("final_control_restore", control.restore)
        if factory is not None: close("factory_before_close", factory.check)
        if loader is not None: close("loader_cleanup", loader.close)
        if device is not None: close("device_cleanup", device.close)
        if factory is not None: close("factory_after_close", factory.check)
        try:
            stock.need(source_state(main_ids(bpy.data)) == factory_before and context_state(bpy) == context_before,
                "Original factory Main/source/context did not restore")
            result["factory_main_source_context_exact"] = True
        except BaseException as error: stock.failure(result, error, cleanup="factory_bookend")
        result["total_seconds"] = time.monotonic()-started
        result["complete"] = bool(result["complete"] and not result["errors"] and not result["cleanup_errors"])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("input-manifest", "out", "scratch", "start-token"):
        parser.add_argument("--"+name, required=True, type=Path)
    parser.add_argument("--source-ref", required=True)
    parser.add_argument("--role", choices=("actor", "shield"), default="actor")
    parser.add_argument("--api-only", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else None)
    from hybrid_batch_probe import pin_sources, StageLog, current_memory_sampler
    from assembly_probe import await_budget
    from execution_inputs import ExecutionInputs
    paths = stock.source_paths()+[HERE/"shader_cost_control.py", HERE/"test_shader_cost_control.py"]
    pins = pin_sources(args.source_ref, paths=paths)
    execution = ExecutionInputs(stock.ROOT, args.source_ref, "lance_walk")
    out, scratch = stock.validate_output(args.out, args.scratch)
    budget = stock.validate_budget(await_budget(args.start_token))
    sample, startup = current_memory_sampler()
    stock.need(sample()["job_limit_bytes"] == budget, "Actual hard Job differs from START")
    source = stock.FrozenRenderInput(args.input_manifest, consumer_source_ref=args.source_ref)
    stock.need(source.value["kind"] == "original_shield", "Cost control requires qualified actual actor archive")
    stock.need(all(not p.is_relative_to(root) for p in (source.path, source.blend) for root in (out, scratch)), "Input/output overlap")
    out.mkdir(parents=True, exist_ok=True); scratch.mkdir(parents=True, exist_ok=True)
    import bpy
    import numpy as np
    import cycles
    from cycles_readback import official_signature
    from cycles_callback_probe import registered_engine
    from shield_response_probe import loaded_paths
    official = official_signature(bpy, cycles)
    stock.need(registered_engine(bpy, "CYCLES") is cycles.CyclesRender, "Stock Cycles registration differs")
    pins.update(pin_sources(args.source_ref, paths=loaded_paths()))
    stage = StageLog(out/"stages.jsonl", sample, max_rows=128)
    execution.verify("before-cost-control")
    result = run(bpy, np, source, out, scratch, stage, role=args.role, api_only=args.api_only)
    try:
        execution.verify("final-cost-control")
        stock.need(pin_sources(args.source_ref, paths=[stock.ROOT/p for p in pins]) == pins,
            "Executed cost-control sources changed")
        stock.need(registered_engine(bpy, "CYCLES") is cycles.CyclesRender, "Stock Cycles registration changed")
        result["input_final"] = source.verify()
        result["execution_inputs"] = execution.receipt()
    except BaseException as error: stock.failure(result, error, cleanup="execution_input_bookend")
    result.update(source_ref=args.source_ref, source_files=pins, hard_job_bytes=budget,
        memory_startup=startup, official_cycles=official, stage_memory=stage.summary())
    stage.close()
    actual = sum(p.stat().st_size for root in (out, scratch) for p in root.iterdir() if p.is_file())
    if actual+2*2**20 > MAX_BYTES: stock.failure(result, RuntimeError("Output exceeds64MiB"), cleanup="output_cap")
    publish(out, result)
    if not result["complete"]: raise RuntimeError("Cost control failed; exact evidence preserved")


if __name__ == "__main__": main()
