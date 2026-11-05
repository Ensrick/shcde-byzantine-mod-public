"""Root-only4x4 public RenderEngine registration/FileOutput capability fixture.

Three owned engines omit/set True/set False; no Cycles import/delegation, GPU,
actor, stock-class mutation or production-quality claim. A real operator creates
each native engine. Its instance RNA flag, VALUE pass and32-bit scalar EXR are
observations; RNA metadata defaults are never substituted for live state.
"""
import argparse
from array import array
import hashlib
from itertools import islice
import json
import os
from pathlib import Path
import stat
import struct
import sys
import time
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
MAX_JOB_BYTES, RESIDENT_BYTES, MAX_SECONDS = 512*2**20, 256*2**20, 30
MAX_REPORT_BYTES, MAX_OUTPUT_BYTES = 256*2**10, 2**20
SCALAR, VALUE = "CAT_CAPABILITY_VALUE", .3125
CONTROLS = (("omitted", None, True), ("true", True, True), ("false", False, False))
REGISTRATION_SOURCE = "05377985c527e36f04c241610e7332b7828e0cdf"


def need(value, message):
    if not value: raise RuntimeError(message)


def publish(path, value):
    raw = (json.dumps(value, indent=2, allow_nan=False)+"\n").encode()
    need(len(raw) <= MAX_REPORT_BYTES, "Postprocess receipt exceeds256KiB")
    pending = path.with_suffix(".pending")
    with pending.open("wb") as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())
    pending.replace(path)


def observe(engine, cls, registered, expected, phase):
    """Instance RNA lookup precedes Python class attributes in pinned bpy_rna."""
    need(type(engine) is cls and registered(cls.bl_idname) is cls,
         "Actual native engine class/registration differs")
    need(engine.bl_rna.identifier == cls.bl_idname and engine.bl_idname == cls.bl_idname,
         "Actual native RNA type identity differs")
    value = engine.bl_use_postprocess
    need(type(value) is bool and value is expected, "Actual instance postprocess bool differs")
    return dict(phase=phase, class_id=id(type(engine)), registered_class_id=id(registered(cls.bl_idname)),
                rna_identifier=engine.bl_rna.identifier, actual_type=type(value).__name__, actual_value=value)


def engine_class(bpy, owner, label, declaration, expected):
    """Only owned types; native registration and operator supply the instance."""
    cls = None
    def record(engine, phase):
        need(len(owner.result["observations"]) < 24, "Bounded callback count exceeded")
        row = observe(engine, cls, owner.registered, expected, phase)
        owner.result["observations"].append(row)
        owner.at("callback."+phase)
    def update(engine, data, depsgraph):
        record(engine, "update")
    def update_render_passes(engine, scene, layer):
        record(engine, "update_render_passes")
        engine.register_pass(scene, layer, SCALAR, 1, "V", "VALUE")
    def render(engine, depsgraph):
        record(engine, "render")
        need(engine.resolution_x == engine.resolution_y == 4, "Actual native film must be4x4")
        owner.result["render_calls"] += 1
        need(owner.result["render_calls"] == 1, "Exactly one render per control required")
        result = engine.begin_result(0, 0, 4, 4)
        delivered = False
        try:
            need(result.resolution_x == result.resolution_y == 4 and len(result.layers) == 1,
                 "Actual result dimensions/layer differ")
            combined, scalar = result.layers[0].passes["Combined"], result.layers[0].passes[SCALAR]
            need(combined.channels == 4 and scalar.channels == 1, "Actual native pass layout differs")
            combined.rect = [[.25, .5, .75, 1.]]*16
            scalar.rect = [[VALUE]]*16
            delivered = True
        finally:
            engine.end_result(result, cancel=not delivered)
        owner.result["result_delivered"] = True
    fields = dict(bl_idname="CAT_POSTPROCESS_"+label.upper(), bl_label="CAT capability "+label,
                  update=update, update_render_passes=update_render_passes, render=render)
    if declaration is not None:
        need(type(declaration) is bool, "Exact bool registration declaration required")
        fields["bl_use_postprocess"] = declaration
    cls = type("CAT_Postprocess_"+label, (bpy.types.RenderEngine,), fields)
    return cls


def exr_header(raw):
    """Bounded single-part scalar FLOAT header proof, not a pixel decoder."""
    need(type(raw) is bytes and 8 <= len(raw) <= 64*2**10 and raw[:8] == b"\x76\x2f\x31\x01\x02\x00\x00\x00",
         "Bounded single-part EXR2 required")
    offset, fields = 8, {}
    def string():
        nonlocal offset
        end = raw.find(b"\0", offset, min(len(raw), offset+256))
        need(end >= offset, "Bounded EXR string required")
        value = raw[offset:end]; offset = end+1; return value
    for _ in range(32):
        name = string()
        if not name: break
        kind = string(); need(offset+4 <= len(raw), "Truncated EXR attribute")
        size = struct.unpack_from("<I", raw, offset)[0]; offset += 4
        need(name not in fields and offset+size <= len(raw), "Invalid EXR attribute extent")
        fields[name] = (kind, raw[offset:offset+size]); offset += size
    else: raise RuntimeError("EXR header attribute bound exceeded")
    need(fields.get(b"dataWindow") == (b"box2i", struct.pack("<4i",0,0,3,3))
         and fields.get(b"displayWindow") == fields[b"dataWindow"]
         and fields.get(b"compression") == (b"compression", b"\x03"), "Actual4x4 ZIP EXR header required")
    kind, channels = fields.get(b"channels", (None,b""))
    end = channels.find(b"\0")
    need(kind == b"chlist" and 0 < end <= 255 and len(channels) == end+18,
         "Exactly one scalar EXR channel required")
    pixel_type, linear, xs, ys = struct.unpack_from("<iB3xii", channels, end+1)
    need(pixel_type == 2 and xs == ys == 1 and linear in (0,1) and channels[-1] == 0,
         "Actual nonsubsampled FLOAT32 EXR channel required")
    return dict(channel=channels[:end].decode("ascii"), pixel_type="FLOAT32", film=[4,4], compression="ZIP")


def scalar_file(directory, expected):
    names = sorted(directory.iterdir())
    need(len(names) <= 1 and all(stat.S_ISREG(p.lstat().st_mode)
         and not getattr(p.lstat(), "st_file_attributes", 0)&0x400 for p in names), "Unexpected FileOutput member")
    if not expected:
        need(not names, "Disabled postprocess unexpectedly wrote FileOutput")
        return None
    need([p.name for p in names] == ["scalar_0001.exr"], "Exact scalar FileOutput membership required")
    path = names[0]; need(0 < path.stat().st_size <= 64*2**10, "Bounded actual EXR required")
    raw = path.read_bytes()
    return path, dict(name=path.name, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(), header=exr_header(raw))


def layer_diagnostic(owner, bpy, phase):
    """Detached bounded observations only; never substitute for the old guard."""
    layer, scene = owner.layer, owner.scene
    errors = {}
    def read(name, operation):
        try: return operation()
        except Exception as error:
            errors[name] = type(error).__name__[:96]; return None
    def ptr(value): return int(value.as_pointer()) if value is not None else 0
    named = read("named_node_lookup", lambda:scene.node_tree.nodes.get(owner.layer_name))
    actual = {name:read(name, operation) for name,operation in (
        ("node_pointer", lambda:ptr(layer)), ("node_wrapper_id", lambda:id(layer)),
        ("node_name", lambda:layer.name[:192]), ("node_bl_idname", lambda:layer.bl_idname[:192]),
        ("node_rna_type", lambda:layer.bl_rna.identifier[:192]),
        ("node_id_data_pointer", lambda:ptr(layer.id_data)),
        ("node_id_data_name", lambda:layer.id_data.name[:192]),
        ("node_id_data_rna_type", lambda:layer.id_data.bl_rna.identifier[:192]),
        ("tree_pointer", lambda:ptr(scene.node_tree)), ("tree_name", lambda:scene.node_tree.name[:192]),
        ("tree_rna_type", lambda:scene.node_tree.bl_rna.identifier[:192]),
        ("scene_pointer", lambda:ptr(scene)), ("scene_name", lambda:scene.name[:192]),
        ("scene_rna_type", lambda:scene.bl_rna.identifier[:192]),
        ("owned_scene_pointers", lambda:[ptr(x) for x in islice(owner.owned["scenes"], 64)]),
        ("owned_scene_count", lambda:len(owner.owned["scenes"])),
        ("enumerated_node_pointers", lambda:[ptr(x) for x in islice(scene.node_tree.nodes, 64)]),
        ("enumerated_node_count", lambda:len(scene.node_tree.nodes)),
        ("named_node_pointer", lambda:ptr(scene.node_tree.nodes.get(owner.layer_name))),
        ("named_node_wrapper_id", lambda:id(scene.node_tree.nodes.get(owner.layer_name))),
        ("node_scene_pointer", lambda:ptr(layer.scene)), ("node_scene_name", lambda:layer.scene.name[:192]),
        ("layer_value", lambda:layer.layer if type(layer.layer) in (int,bool) else layer.layer[:192]),
        ("layer_value_type", lambda:type(layer.layer).__name__[:96]),
        ("expected_view_layer", lambda:scene.view_layers[0].name[:192]),
        ("layer_enum_metadata", lambda:[dict(identifier=x.identifier[:192], name=x.name[:192], value=int(x.value))
            for x in islice(layer.bl_rna.properties["layer"].enum_items, 64)]),
        ("context_scene_pointer", lambda:ptr(bpy.context.scene)),
        ("context_scene_name", lambda:bpy.context.scene.name[:192]))}
    predicates = {name:read(name, operation) for name,operation in (
        ("owned_scene_count_one", lambda:len(owner.owned["scenes"]) == 1),
        ("owned_scene_wrapper_same", lambda:owner.owned["scenes"][0] is scene),
        ("scene_pointer_new", lambda:ptr(scene) not in owner.before["scenes"]),
        ("scene_library_none", lambda:scene.library is None),
        ("node_bl_idname_exact", lambda:layer.bl_idname == "CompositorNodeRLayers"),
        ("tree_wrapper_same", lambda:layer.id_data is scene.node_tree),
        ("named_node_wrapper_same", lambda:scene.node_tree.nodes.get(owner.layer_name) is layer),
        ("named_node_pointer_same", lambda:named is not None and 0 < ptr(named) == ptr(layer) == owner.layer_pointer),
        ("scene_wrapper_same", lambda:layer.scene is scene),
        ("view_layer_name_same", lambda:layer.layer == scene.view_layers[0].name))}
    return dict(phase=phase, actual=actual, expected=dict(node_name=owner.layer_name[:192],
        node_bl_idname="CompositorNodeRLayers", node_pointer=getattr(owner,"layer_pointer",None),
        tree_pointer=getattr(owner,"tree_pointer",None), scene_pointer=getattr(owner,"scene_pointer",None),
        view_layer=actual["expected_view_layer"]), predicates=predicates, read_errors=errors,
        limit_per_inventory=64, guard_policy="Eight original ownership/scene/tree/view guards; named node requires matching nonzero held/allocation pointer")


def make_fixture(bpy, out, label, declaration, expected, checkpoint):
    # Reuse the qualified ownership/extra-user/RenderResult-sink close protocol;
    # its Cycles renderer build/run/delegates are never called or imported.
    from cycles_callback_probe import Fixture, registered_engine, factory_render_results, pointer
    class PostprocessFixture(Fixture):
        def __init__(self):
            stock = registered_engine(bpy, "CYCLES")
            need(stock is not None, "Stock registry class unavailable")
            super().__init__(bpy, None, SimpleNamespace(CyclesRender=stock), out)
            self.registered = lambda name: registered_engine(bpy, name)
            self.result = dict(control=label, declared=declaration, expected_instance_value=expected,
                complete=False, errors=[], cleanup_errors=[], observations=[], render_calls=0,
                result_delivered=False, stage="initial")
        def at(self, stage):
            self.result["stage"] = stage
            checkpoint(self.result, cleanup=stage.startswith("cleanup."))
        def owned_layer(self, phase="build"):
            layer, scene = self.layer, self.scene
            rows = self.result.setdefault("owned_layer_diagnostics", [])
            need(len(rows) < 4, "Bounded owned-layer diagnostic count exceeded")
            rows.append(layer_diagnostic(self, bpy, phase))
            self.at(("cleanup." if phase == "cleanup" else "build.")+"owned_layer_guard")
            named = scene.node_tree.nodes.get(self.layer_name)
            named_native_same = named is not None and 0 < pointer(named) == pointer(layer) == self.layer_pointer
            need(len(self.owned["scenes"]) == 1 and self.owned["scenes"][0] is scene
                 and pointer(scene) not in self.before["scenes"] and scene.library is None
                 and layer.bl_idname == "CompositorNodeRLayers" and layer.id_data is scene.node_tree
                 and named_native_same and layer.scene is scene
                 and layer.layer == scene.view_layers[0].name,
                 "Exact owned Render Layers node/scene/view identity required")
            return layer
        def close(self):
            if getattr(self, "layer", None) is not None:
                layer = self.owned_layer("cleanup")
                need(self.registered("CYCLES") is self.stock_class and all(
                    self.registered(cls.bl_idname) is cls for cls in self.classes),
                    "Owned/stock registry changed before node reference release")
                row = dict(node_pointer=pointer(layer), scene_pointer=pointer(self.scene),
                    node_name=self.layer_name, view_layer=layer.layer, complete=False)
                self.result["owned_render_layer_reference_release"] = row
                self.at("cleanup.owned_layer_reference")
                self.scene.node_tree.nodes.remove(layer)
                need(self.scene.node_tree.nodes.get(self.layer_name) is None, "Owned Render Layers removal not acknowledged")
                self.layer = None; row["complete"] = True
            super().close()
        def build(self):
            self.result["factory_render_result_before"] = factory_render_results(bpy.data)
            cls = engine_class(bpy, self, label, declaration, expected)
            need(self.registered(cls.bl_idname) is None, "Owned registration name already exists")
            self.at("register")
            try:
                bpy.utils.register_class(cls)
            finally:
                if self.registered(cls.bl_idname) is cls: self.classes.append(cls)
            need(self.registered(cls.bl_idname) is cls, "Owned registration not acknowledged")
            self.scene = scene = self.own("scenes", bpy.data.scenes.new("CAT_Postprocess_"+label))
            self.scene_pointer = pointer(scene)
            scene.render.engine = cls.bl_idname
            scene.render.resolution_x = scene.render.resolution_y = 4
            scene.render.resolution_percentage = 100
            scene.render.threads_mode = "FIXED"; scene.render.threads = 1
            scene.render.use_compositing = True; scene.render.use_sequencer = False
            scene.render.compositor_device = "CPU"
            need(scene.render.compositor_device == "CPU", "CPU compositor required")
            camera = self.own("cameras", bpy.data.cameras.new("CAT_Postprocess_Camera"))
            obj = self.own("objects", bpy.data.objects.new("CAT_Postprocess_Camera", camera))
            scene.collection.objects.link(obj); scene.camera = obj; scene.frame_set(1)
            scene.use_nodes = True; tree = scene.node_tree; tree.nodes.clear()
            self.tree_pointer = pointer(tree)
            self.layer = layer = tree.nodes.new("CompositorNodeRLayers")
            self.layer_pointer = pointer(layer)
            self.layer_name = layer.name
            # Pinned init uses CTX_data_scene, not this tree's owner. Bind the
            # owned scene/view explicitly, then requery this EXISTING node.
            layer.scene = scene; layer.layer = scene.view_layers[0].name
            self.owned_layer()
            scene.view_layers[0].update_render_passes()
            need(len(layer.outputs) <= 64, "Bounded Render Layers socket inventory required")
            self.result["render_layer_binding"] = dict(scene_pointer=pointer(layer.scene), view_layer=layer.layer,
                sockets=[dict(name=socket.name, type=socket.type) for socket in layer.outputs])
            scalar = layer.outputs.get(SCALAR)
            need(scalar is not None and scalar.type == "VALUE", "Exact owned scalar VALUE output required")
            output = tree.nodes.new("CompositorNodeOutputFile"); output.base_path = str(out)
            output.format.file_format = "OPEN_EXR"; output.format.color_mode = "BW"
            output.format.color_depth = "32"; output.format.exr_codec = "ZIP"
            output.file_slots.clear(); output.file_slots.new("scalar_")
            tree.links.new(scalar, output.inputs[0])
            self.result["file_output"] = dict(format="OPEN_EXR", color_mode="BW", color_depth="32",
                codec="ZIP", source_socket=SCALAR, source_type=scalar.type, film=[4,4])
        def run(self):
            self.build(); need(not any(out.iterdir()), "Preserve prior scalar outputs")
            self.at("before_render")
            with bpy.context.temp_override(scene=self.scene, view_layer=self.scene.view_layers[0]):
                need(bpy.ops.render.render(scene=self.scene.name, write_still=False) == {"FINISHED"},
                     "Native constant render operator did not finish")
            self.at("after_render")
            need(self.result["render_calls"] == 1 and self.result["result_delivered"], "Native render delivery absent")
            member = scalar_file(out, expected)
            if member is not None:
                path, metadata = member
                image = self.own("images", bpy.data.images.load(str(path), check_existing=False))
                need(image.type == "IMAGE" and image.source == "FILE" and tuple(image.size) == (4,4)
                     and len(image.pixels) == 64, "Actual scalar EXR FILE image layout differs")
                values = array("f", [0.])*64; image.pixels.foreach_get(values)
                need(all(values[p+c] == VALUE for p in range(0,64,4) for c in (0,1,2))
                     and all(values[p+3] == 1. for p in range(0,64,4)), "Scalar EXR32 readback differs")
                need(hashlib.sha256(path.read_bytes()).hexdigest() == metadata["sha256"], "Scalar EXR changed during readback")
                metadata.update(readback_exact=True, rgba_pixels=16, float32_payload_sha256=hashlib.sha256(values.tobytes()).hexdigest())
                self.result["scalar_exr"] = metadata
            else: self.result["file_output_absent"] = True
    return PostprocessFixture()


def run_fixture(bpy, out, *, emit=lambda result: None, clock=time.monotonic):
    began = clock()
    result = dict(schema="cat-render-postprocess-capability/1", complete=False, controls=[], errors=[], cleanup_errors=[],
        source_assets_loaded=False, cycles_imported_or_delegated=False, gpu_queries=0, stock_class_mutated=False,
        actual_stock_instance_observed=False, quality_equivalence_verified=False, complete_bank=False, installed=False,
        film=[4,4], registration_source_ref=REGISTRATION_SOURCE,
        qualification_scope="Owned generic registration and live instance RNA to scalar FileOutput; not stock CYCLES instance")
    def checkpoint(row, *, cleanup=False):
        emit(result)
        if not cleanup: need(clock()-began < 20., "Tiny fixture20s inner deadline reached; retain30s outer cap")
    for label, declaration, expected in CONTROLS:
        try:
            need(clock()-began < 20., "Tiny fixture20s inner deadline reached")
            directory = out/label; directory.mkdir()
            fixture = make_fixture(bpy, directory, label, declaration, expected, checkpoint)
        except BaseException as error:
            result["errors"].append(repr(error)); break
        result["controls"].append(fixture.result)
        try: fixture.run()
        except BaseException as error: fixture.result["errors"].append(repr(error))
        finally:
            try: fixture.close()
            except BaseException as error: fixture.result["cleanup_errors"].append(repr(error))
        fixture.result["complete"] = bool(not fixture.result["errors"] and not fixture.result["cleanup_errors"]
            and fixture.result.get("cleanup", {}).get("complete"))
        emit(result)
        if not fixture.result["complete"]: break
    result["seconds"] = clock()-began
    result["complete"] = not result["errors"] and len(result["controls"]) == 3 and all(row["complete"] for row in result["controls"])
    return result


def authorize():
    import resource_safety as safety
    need(Path(safety.__file__).resolve() == HERE/"resource_safety.py", "Unexpected resource authority module")
    hold = safety.require_released_hold()
    safety.load_work_envelope(hold).validate_pilot(Path(__file__).relative_to(ROOT).as_posix(),
        hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), budget=MAX_JOB_BYTES, resident=RESIDENT_BYTES,
        timeout=MAX_SECONDS, blender_threads=1, cycles_allocation_log=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ("start-token", "out"): parser.add_argument("--"+name, required=True, type=Path)
    parser.add_argument("--source-ref", required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else None)
    authorize()
    split = sys.argv.index("--")
    need(sys.argv[1:split] == ["--background", "--factory-startup", "-t", "1", "--python-exit-code", "1",
        "--python", str(Path(__file__).resolve())], "Exact factory CPU1 command required")
    from hybrid_batch_probe import pin_sources, current_memory_sampler
    from assembly_probe import await_budget
    paths = [HERE/name for name in ("render_postprocess_probe.py", "cycles_callback_probe.py", "hybrid_batch_probe.py",
        "assembly_probe.py", "material_probe.py", "resource_safety.py", "work_envelope.py")]
    paths += [HERE.parent/"cataphract-export-speed-20261029/system_probe.py",
              HERE.parent/"cataphract-low-memory-pilot-20261029/supervise.py"]
    need(await_budget(args.start_token) == MAX_JOB_BYTES, "Exact512MiB START Job required")
    sample, startup = current_memory_sampler()
    need(sample()["job_limit_bytes"] == MAX_JOB_BYTES, "Actual512MiB Job required")
    pins = pin_sources(args.source_ref, paths=paths)
    out, work = args.out.resolve(), (ROOT/"_work/cataphract-fast-export-20261102").resolve()
    need(out != work and out.is_relative_to(work) and (not out.exists() or out.is_dir() and not any(out.iterdir())),
         "Fresh owned output directory required")
    out.mkdir(parents=True, exist_ok=True)
    import bpy
    need(bpy.app.background and bpy.app.version == (4,4,0) and bpy.app.build_hash == b"05377985c527",
         "Pinned background Blender4.4.0 required")
    path = out/"RENDER_POSTPROCESS_CAPABILITY.json"
    result = run_fixture(bpy, out, emit=lambda value: publish(path, value))
    try:
        need(pin_sources(args.source_ref, paths=paths) == pins, "Postprocess source bookend changed")
        files = [p for p in out.rglob("*") if p.is_file()]
        need(len(files) <= 4 and sum(p.stat().st_size for p in files) <= MAX_OUTPUT_BYTES-MAX_REPORT_BYTES,
             "Tiny postprocess output bound exceeded")
    except BaseException as error: result["errors"].append("bookend: "+repr(error)); result["complete"] = False
    result.update(source_ref=args.source_ref, source_files=pins, memory_startup=startup, memory_final=sample(),
                  hard_job_bytes=MAX_JOB_BYTES, resident_estimate_bytes=RESIDENT_BYTES,
                  native_build=dict(version=list(bpy.app.version), build_hash=bpy.app.build_hash.decode("ascii")))
    publish(path, result)
    need(result["complete"], "Postprocess capability incomplete; preserve bounded receipt")


if __name__ == "__main__": main()
