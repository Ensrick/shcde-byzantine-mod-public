"""Five stock renders of an already-frozen scene, never an export backend.

No actor constructor, donor, editable scene, shader reconstruction, or evaluated
mesh extraction is used. Root must qualify this path on a tiny frozen input
before an actor trial. A successful numeric run is not a quality/speed gate.
"""
import argparse
import ast
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import re
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = ROOT / "_work/cataphract-fast-export-20261102"
MAX_JOB_BYTES = 5 * 2**30
MAX_SECONDS = 300
MAX_OUTPUT_BYTES = 64 * 2**20
MAX_INPUT_BYTES = 512 * 2**20
MAX_JSON_BYTES = 8 * 2**20
MAX_FROZEN_WITNESS_BYTES = 128 * 2**20
MAX_REPORT_BYTES = 2 * 2**20
FROZEN_HELPER = "runtime/cataphract-fast-export-20261102/frozen_pose.py"
CROP_FIELDS = ("use_border", "use_crop_to_border", "border_min_x", "border_max_x", "border_min_y", "border_max_y")
NATIVE = (("rgba", "Image"), ("z", "Depth"), ("zaid", "CAT_NATIVE_Z"),
          ("team", "CAT_NATIVE_TEAM"), ("weight", "CAT_NATIVE_WEIGHT"))
HELPERS = ("shield_frozen_render.py", "test_shield_frozen_render.py", "shield_response_probe.py",
    "aov_probe.py", "buffers.py", "transfer.py", "variant_field_probe.py", "variant_materials.py",
    "native_node_groups.py", "frozen_pose.py", "frozen_shader_fields.py", "cycles_callback_probe.py",
    "cycles_readback.py", "hybrid_batch_probe.py", "assembly_probe.py", "execution_inputs.py", "material_probe.py")


def need(value, message):
    if not value:
        raise RuntimeError(message)


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(2**20), b""):
            digest.update(block)
    return digest.hexdigest()


def pin(path, maximum):
    path = Path(path).resolve()
    need(path.is_file() and 0 < path.stat().st_size <= maximum, "Bounded input file required: " + str(path))
    return dict(path=str(path), bytes=path.stat().st_size, sha256=sha(path))


def read_json(path, *, maximum=MAX_JSON_BYTES):
    def unique(pairs):
        value = {}
        for key, item in pairs:
            need(key not in value, "Duplicate JSON property: " + key)
            value[key] = item
        return value
    path = Path(path)
    need(0 < path.stat().st_size <= maximum, "Input JSON exceeds its explicit byte bound")
    with path.open("rb") as stream: raw = stream.read(maximum + 1)
    need(len(raw) <= maximum, "Input JSON grew beyond its byte bound")
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)


def source_paths():
    return [HERE / name for name in HELPERS] + [
        HERE.parent / "cataphract-export-speed-20261029/system_probe.py",
        HERE.parent / "cataphract-low-memory-pilot-20261029/supervise.py"]


def validate_budget(value):
    need(type(value) is int and 0 < value <= MAX_JOB_BYTES, "Frozen renderer requires at most5GiB hard Job")
    return value


def validate_output(out, scratch):
    out, scratch = Path(out).resolve(), Path(scratch).resolve()
    root = WORK.resolve()
    need(all(p.drive.casefold() == "c:" and p != root and p.is_relative_to(root) for p in (out, scratch))
         and out != scratch and not out.is_relative_to(scratch) and not scratch.is_relative_to(out),
         "Separate owned C: numeric output and scratch required")
    need(all(not p.exists() or (p.is_dir() and not any(p.iterdir())) for p in (out, scratch)),
         "Preserve previous renderer evidence; use empty output/scratch")
    return out, scratch


def validate_crop(crop, *, tiny=False):
    width, height = crop["width"], crop["height"]
    canvas = crop["canvas"]
    need(all(type(v) is int and v > 0 for v in (width, height, *canvas)) and len(canvas) == 2
         and width <= canvas[0] and height <= canvas[1], "Finite recorded crop required")
    need(tiny or canvas == [768, 768], "Original2x canvas required")
    need(not tiny or max(canvas) <= 64, "Tiny API film must be at most64x64")
    border = crop["actual_native_border"]
    need(set(border) == set(CROP_FIELDS) and border["use_border"] is True and border["use_crop_to_border"] is True
         and 0 <= border["border_min_x"] < border["border_max_x"] <= 1
         and 0 <= border["border_min_y"] < border["border_max_y"] <= 1, "Exact original native border required")
    pixels = width * height
    # Five140B/pixel field archives, four16B/pixel hypotheses,13 temporary
    # EXRs with20B/pixel worst-case reservation each, ZIP/JSON/log margins.
    reserve = pixels * (5 * 140 + 4 * 16 + 13 * 20) + 16 * 2**20
    need(reserve <= MAX_OUTPUT_BYTES, "Conservative numeric/temporary output reservation exceeds64MiB")
    return dict(width=width, height=height, pixels=pixels, reserved_peak_output_bytes=reserve)


def producer_ast(source):
    """Retain every producer statement and Loader header; permit inert defs only."""
    tree = ast.parse(source)
    loaders = [node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "FrozenPoseLoader"]
    need(len(loaders) == 1, "Exactly one top-level FrozenPoseLoader required")
    loader = loaders[0]
    need(not loader.decorator_list and not loader.bases and not loader.keywords
         and not getattr(loader, "type_params", ()), "Loader class header must be inert and unchanged")
    for index, node in enumerate(loader.body):
        if index == 0 and isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            continue
        need(isinstance(node, ast.FunctionDef), "Loader class body must contain only inert method definitions")
        need(node.name not in ("__slots__", "__qualname__", "__classcell__"),
             "Loader method name must not invoke class-namespace construction policy")
        args = node.args
        need(not node.decorator_list and not args.defaults and not any(value is not None for value in args.kw_defaults)
             and node.returns is None and not getattr(node, "type_params", ())
             and all(arg.annotation is None for arg in (*args.posonlyargs, *args.args, *args.kwonlyargs,
                 *((args.vararg,) if args.vararg else ()), *((args.kwarg,) if args.kwarg else ()))),
             "Loader method definition must have no executable defaults/decorators/annotations")
    loader.body = [ast.Pass()]
    need(not any(isinstance(node, ast.Name) and node.id == "FrozenPoseLoader" for node in ast.walk(tree)),
         "Producer module must not reference Loader outside its class")
    return ast.dump(tree, include_attributes=False)


def verify_producer_sources(cpu, consumer_source_ref, *, root=ROOT):
    """Historical producer proof is separate from the current committed consumer."""
    from execution_inputs import git_blob, logical_path
    from hybrid_batch_probe import pin_sources
    need(isinstance(consumer_source_ref, str) and re.fullmatch("[0-9a-f]{40}", consumer_source_ref),
         "Explicit complete committed consumer source reference required")
    producer_ref, pins = cpu["source_ref"], cpu["source_files"]
    need(isinstance(producer_ref, str) and re.fullmatch("[0-9a-f]{40}", producer_ref),
         "Complete historical producer source reference required")
    need(isinstance(pins, dict) and 0 < len(pins) <= 160, "Bounded CPU executed-source proof required")
    keys = [logical_path(key) for key in pins]
    need(FROZEN_HELPER in pins, "CPU frozen helper source pin required")
    root = Path(root).resolve()
    current = pin_sources(consumer_source_ref, paths=[root / FROZEN_HELPER], root=root)[FROZEN_HELPER]
    others = [key for key in keys if key != FROZEN_HELPER]
    need(pin_sources(producer_ref, paths=[root / key for key in others], root=root) ==
         {key: pins[key] for key in others}, "CPU executed source files changed since extraction")
    original = cpu["schema"] == "cat-shield-frozen-extract/1"
    proof = dict(producer_source_ref=producer_ref, consumer_source_ref=consumer_source_ref,
        source_file_count=len(pins), helper_path=FROZEN_HELPER, historical_helper=pins[FROZEN_HELPER],
        current_consumer_helper=current, current_loader_native_qualified=False)
    if current == pins[FROZEN_HELPER]:
        need(pin_sources(producer_ref, paths=[root / FROZEN_HELPER], root=root)[FROZEN_HELPER] == current,
             "CPU executed helper differs from historical committed producer")
        return dict(proof, mode="strict_current_sources")
    need(original, "Tiny producer executes Loader and requires strict current source matching")
    historical = git_blob(root, producer_ref, FROZEN_HELPER)
    need(dict(bytes=len(historical), sha256=hashlib.sha256(historical).hexdigest()) == pins[FROZEN_HELPER],
         "Historical committed helper bytes/SHA differ from CPU producer pin")
    # Current raw bytes already match the explicit consumer commit through the
    # existing pin_sources policy. No witness, source field or expected value is rebased.
    current_raw = (root / FROZEN_HELPER).read_bytes()
    need(dict(bytes=len(current_raw), sha256=hashlib.sha256(current_raw).hexdigest()) == current,
         "Current consumer helper changed during compatibility proof")
    before, after = producer_ast(historical), producer_ast(current_raw)
    need(before == after, "Producer AST outside FrozenPoseLoader changed")
    return dict(proof, mode="historical_original_producer_current_loader",
        historical_git_blob_exact=True, producer_ast_outside_loader_exact=True,
        loader_header_exact=True, loader_definitions_inert=True,
        qualification_scope="Historical original CPU producer only; current Loader requires its separate native gate")


class FrozenRenderInput:
    """Separate truthful adapter; never turn an incomplete CPU result green."""
    def __init__(self, path, *, consumer_source_ref):
        self.consumer_source_ref = consumer_source_ref
        self.path = Path(path).resolve()
        self.manifest_pin = pin(self.path, 128 * 1024)
        self.value = read_json(self.path)
        need(self.value["schema"] == "cat-shield-frozen-render-input/1"
             and self.value["kind"] in ("original_shield", "tiny_api"), "Explicit frozen render input kind required")
        self.cpu_path = Path(self.value["cpu_receipt"]["path"]).resolve()
        self.blend = Path(self.value["frozen_file"]["path"]).resolve()
        need(self.cpu_path.is_relative_to(WORK.resolve()) and self.blend.parent == self.cpu_path.parent,
             "Frozen input must remain with its owned CPU receipt")
        self.cpu = read_json(self.cpu_path)
        tiny = self.value["kind"] == "tiny_api"
        self.facing = 0 if tiny else self.cpu["facing"]
        need(type(self.facing) is int and 0 <= self.facing < 8, "Closed CPU original facing0..7 required")
        expected_schema = "cat-frozen-pose-api/1" if tiny else "cat-shield-frozen-extract/1"
        need(self.cpu["schema"] == expected_schema and self.cpu["complete"] is True
             and self.cpu["errors"] == [] and self.cpu["cleanup_errors"] == [], "CPU freeze did not close successfully")
        self.native_receipt_path, self.native_receipt_pin = None, None
        if tiny:
            self.expected = self.cpu["write"]
        else:
            reference = self.cpu["frozen_input"]
            need(reference["schema"] == "cat-frozen-pose-input-reference/1" and reference["file"] == "FROZEN_INPUT.json",
                 "Source-close-bound split native witness required")
            self.native_receipt_path = self.cpu_path.parent / reference["file"]
            self.native_receipt_pin = pin(self.native_receipt_path, MAX_FROZEN_WITNESS_BYTES)
            need({key: self.native_receipt_pin[key] for key in ("bytes", "sha256")} ==
                 {key: reference[key] for key in ("bytes", "sha256")}, "Native witness reference checksum differs")
            need(self.value["native_input_receipt"] == self.native_receipt_pin, "Adapter native witness differs")
            self.expected = read_json(self.native_receipt_path, maximum=MAX_FROZEN_WITNESS_BYTES)
        need(self.expected["schema"] == "cat-frozen-pose-input/1", "Native frozen input receipt required")
        self.cases = dict(zip(("shield_01", "shield_01_yellow"), ("A", "B") if tiny else ("shield_01", "shield_01_yellow")))
        need(set(self.expected["cases"]) == set(self.cases.values()) and self.value["cases"] == self.cases,
             "Exact two native material cases required")
        self.crop = self.value["crop"]
        self.extent = validate_crop(self.crop, tiny=tiny)
        if not tiny:
            need(self.cpu["freeze_complete"] is True and self.cpu["crop"] == self.crop
                 and self.cpu["dependencies"]["shader_graphs_qualified"] is True,
                 "Actual original shield freeze/crop graph gate incomplete")
        self.verify()

    def verify(self):
        need(pin(self.path, 128 * 1024) == self.manifest_pin, "Input adapter changed")
        need(pin(self.cpu_path, MAX_JSON_BYTES) == self.value["cpu_receipt"], "CPU receipt changed")
        if self.native_receipt_path is not None:
            need(pin(self.native_receipt_path, MAX_FROZEN_WITNESS_BYTES) == self.native_receipt_pin,
                 "Native frozen witness changed")
        actual = pin(self.blend, MAX_INPUT_BYTES)
        need(actual == self.value["frozen_file"] and
             {key: actual[key] for key in ("bytes", "sha256")} == self.expected["file"], "Frozen native file changed")
        sources = verify_producer_sources(self.cpu, self.consumer_source_ref)
        return dict(complete=True, adapter=self.manifest_pin, cpu_receipt=self.value["cpu_receipt"],
                    frozen_file=actual, kind=self.value["kind"], producer_consumer_sources=sources)


def write_input_manifest(cpu_path, destination, *, consumer_source_ref, kind="original_shield", tiny_crop=None):
    """Host-only adapter preparation; no Blender import, copy, or qualification."""
    cpu_path, destination = Path(cpu_path).resolve(), Path(destination).resolve()
    need(kind in ("original_shield", "tiny_api") and cpu_path.is_relative_to(WORK.resolve())
         and destination.is_relative_to(WORK.resolve()) and not destination.exists(), "New owned input adapter required")
    cpu = read_json(cpu_path)
    tiny = kind == "tiny_api"
    native_receipt = None
    if tiny:
        expected = cpu["write"]
    else:
        reference = cpu["frozen_input"]
        need(reference["schema"] == "cat-frozen-pose-input-reference/1" and reference["file"] == "FROZEN_INPUT.json",
             "Explicit split native witness required")
        native_path = cpu_path.parent / reference["file"]
        native_receipt = pin(native_path, MAX_FROZEN_WITNESS_BYTES)
        need({key: native_receipt[key] for key in ("bytes", "sha256")} ==
             {key: reference[key] for key in ("bytes", "sha256")}, "Split witness checksum differs")
        expected = read_json(native_path, maximum=MAX_FROZEN_WITNESS_BYTES)
    blend = cpu_path.parent / ("FROZEN_API.blend" if tiny else "FROZEN_SHIELD.blend")
    crop = tiny_crop if tiny else cpu["crop"]
    need(crop is not None, "Tiny adapter requires an explicit already-frozen crop")
    validate_crop(crop, tiny=tiny)
    value = dict(schema="cat-shield-frozen-render-input/1", kind=kind, cpu_receipt=pin(cpu_path, MAX_JSON_BYTES),
        native_input_receipt=native_receipt,
        frozen_file=pin(blend, MAX_INPUT_BYTES), crop=crop,
        cases=dict(zip(("shield_01", "shield_01_yellow"), ("A", "B") if tiny else ("shield_01", "shield_01_yellow"))),
        fresh_render_coverage=0, candidate_packets=0, quality_qualified=False, performance_qualified=False,
        output_contract="Frozen original nativeRGBA/4scalar plus8 observational EXRs; missing outputs refuse")
    need({key: value["frozen_file"][key] for key in ("bytes", "sha256")} == expected["file"], "CPU file hash differs")
    need(cpu["complete"] is True and cpu["errors"] == cpu["cleanup_errors"] == [], "CPU freeze is incomplete")
    raw = (json.dumps(value, indent=2, allow_nan=False) + "\n").encode()
    need(len(raw) <= 128 * 1024, "Bounded input adapter required")
    with destination.open("xb") as stream: stream.write(raw)
    FrozenRenderInput(destination, consumer_source_ref=consumer_source_ref)  # Same admission as the native consumer.
    return value


class FactoryImages:
    """Reuse existing factory sink policy; never admit or delete a new result."""
    def __init__(self, bpy):
        from cycles_callback_probe import factory_render_results, context_state
        self.bpy, self.context = bpy, context_state(bpy)
        need(len(factory_render_results(bpy.data)) == 1, "Preexisting qualified factory Render Result required")
        viewers = [image for image in bpy.data.images if image.type == "COMPOSITING"]
        need(len(viewers) == 1 and viewers[0].name == "Viewer Node" and viewers[0].source == "VIEWER"
             and viewers[0].users in (0, 1) and not viewers[0].use_fake_user and viewers[0].library is None,
             "Preexisting qualified factory Viewer required")
        self.images = {image.as_pointer(): image for image in bpy.data.images}
        self.before = self.metadata()
        self.check()

    def metadata(self):
        return {p: dict(name=image.name, uid=int(image.session_uid), type=image.type, source=image.source,
            users=int(image.users), fake=bool(image.use_fake_user), extra=bool(image.use_extra_user),
            library=image.library.as_pointer() if image.library else 0)
            for p, image in self.images.items()}

    def check(self):
        from cycles_callback_probe import factory_render_results, context_state
        factory_render_results(self.bpy.data)
        now = {image.as_pointer(): image for image in self.bpy.data.images}
        need(all(now.get(p) is image for p, image in self.images.items()) and self.metadata() == self.before,
             "Factory image identity/metadata changed")
        sinks = {image for image in self.images.values() if image.type in ("RENDER_RESULT", "COMPOSITING")}
        need(all(not owners for owners in self.bpy.data.user_map(subset=sinks).values()), "Factory renderer sink acquired Main owners")
        need(context_state(self.bpy) == self.context, "Original factory context changed")
        return dict(complete=True, factory_image_identity_metadata_exact=True, sink_main_owners_empty=True,
            protected_images=self.before, payload_scope="Qualified native renderer payload may change; no factory pixel-exact claim")


class FileImages:
    """Only the existing reader's fresh zero-user FILE allocations can retire."""
    def __init__(self, bpy, paths):
        self.bpy, self.paths, self.live = bpy, {Path(path).resolve() for path in paths}, {}

    def qualify(self, image):
        need(self.live.get(image.as_pointer()) is image and any(value is image for value in self.bpy.data.images)
             and image.source == "FILE" and image.type == "IMAGE" and image.library is None
             and image.users == 0 and not image.use_fake_user and not image.use_extra_user
             and not self.bpy.data.user_map(subset={image}).get(image), "Decoded FILE image has unknown/foreign ownership")

    def load(self, path, *, check_existing):
        need(check_existing is False and Path(path).resolve() in self.paths, "Only exact owned EXR files can be decoded")
        before = {image.as_pointer() for image in self.bpy.data.images}
        image = self.bpy.data.images.load(str(path), check_existing=False)
        need(image.as_pointer() not in before, "FILE reader reused a protected image")
        self.live[image.as_pointer()] = image
        self.qualify(image)
        return image

    def remove(self, image):
        self.qualify(image)
        p = image.as_pointer()
        self.bpy.data.images.remove(image, do_unlink=False)
        need(not any(value.as_pointer() == p for value in self.bpy.data.images), "Decoded FILE image did not retire")
        del self.live[p]


def output_nodes(scene):
    """Identify frozen outputs by their actual RLayer links, never node names."""
    from aov_probe import PASSES, ALBEDO
    from cycles_callback_probe import pointer
    layers = [node for node in scene.node_tree.nodes if node.type == "R_LAYERS"]
    need(len(layers) == 1 and layers[0].scene is scene and layers[0].layer == scene.view_layers[0].name,
         "Exact owned frozen Render Layer required")
    expected = dict(rgba=("Image",), native=tuple(socket for _, socket in NATIVE[1:]),
        observations=tuple(row[1] for row in PASSES.values()) + (ALBEDO, "CAT_NATIVE_WEIGHT"))
    # Collection lookup keys and displayed socket names differ in Blender.
    # Bind every edge to the actual native socket returned by the existing
    # installer's authoritative lookup, without string aliases/normalization.
    native_sockets = {}
    for key, lookups in expected.items():
        sockets = [layers[0].outputs.get(lookup) for lookup in lookups]
        need(all(socket is not None for socket in sockets), "Frozen required native Render Layer socket missing")
        native_sockets[key] = tuple(pointer(socket) for socket in sockets)
    found = {}
    for node in scene.node_tree.nodes:
        if node.type != "OUTPUT_FILE": continue
        need(not node.mute and len(node.file_slots) == len(node.inputs), "Frozen output slot/mute contract differs")
        sockets = []
        for socket in node.inputs:
            links = list(socket.links)
            need(len(links) == 1 and pointer(links[0].from_node) == pointer(layers[0]), "Frozen output does not read the actual owned Render Layer")
            sockets.append(pointer(links[0].from_socket))
        matches = [key for key, value in native_sockets.items() if tuple(sockets) == value]
        need(len(matches) == 1 and matches[0] not in found, "Unknown/duplicate frozen output layout")
        key = matches[0]
        need(node.format.file_format == "OPEN_EXR" and node.format.color_depth == "32" and node.format.exr_codec == "ZIP"
             and node.format.color_mode == ("BW" if key == "native" else "RGBA"), "Original32-bitZIP EXR format required")
        need(all(slot.use_node_format for slot in node.file_slots), "Per-slot EXR format is unsupported")
        found[key] = node
    need(set(found) == set(expected), "Frozen native/8-observation output contract missing")
    return found


class OutputScope:
    def __init__(self, scene, nodes, crop, scratch, prefix):
        self.scene, self.nodes, self.crop, self.scratch, self.prefix = scene, nodes, crop, Path(scratch), prefix
        self.saved = self.state()
        need(self.saved["crop"] == crop["actual_native_border"], "Loaded crop differs from recorded original native border")

    def state(self):
        return dict(crop={key: getattr(self.scene.render, key) for key in CROP_FIELDS},
            filepath=self.scene.render.filepath,
            outputs={key: dict(base_path=node.base_path, paths=[slot.path for slot in node.file_slots])
                     for key, node in self.nodes.items()})

    def apply(self):
        from aov_probe import assign_output_paths
        for node in self.nodes.values(): node.base_path = str(self.scratch)
        self.nodes["rgba"].file_slots[0].path = self.prefix + "rgba_"
        for (name, _), slot in zip(NATIVE[1:], self.nodes["native"].file_slots): slot.path = self.prefix + name + "_"
        assign_output_paths(self.nodes["observations"], self.prefix)
        for key, value in self.crop["actual_native_border"].items(): setattr(self.scene.render, key, value)
        need(self.state()["crop"] == self.saved["crop"] and
             all(node.base_path == str(self.scratch) for node in self.nodes.values()), "Owned output/crop redirect did not read back")
        return self.state()

    def restore(self):
        for key, node in self.nodes.items():
            saved = self.saved["outputs"][key]
            node.base_path = saved["base_path"]
            for slot, path in zip(node.file_slots, saved["paths"]): slot.path = path
        for key, value in self.saved["crop"].items(): setattr(self.scene.render, key, value)
        self.scene.render.filepath = self.saved["filepath"]
        need(self.state() == self.saved, "Frozen output paths/crop did not restore exactly")
        return dict(complete=True, output_paths_crop_filepath_exact=True)


class DeviceScope:
    def __init__(self, bpy, *, tiny):
        self.bpy, self.tiny, self.saved = bpy, tiny, None

    def apply(self):
        if self.tiny: return dict(query_performed=False, device="CPU", scope="Tiny API only")
        prefs = self.bpy.context.preferences.addons["cycles"].preferences
        self.saved = dict(backend=prefs.compute_device_type, devices=[])
        prefs.compute_device_type = "OPTIX"; prefs.get_devices()
        self.saved["devices"] = [(d.id, d.type, bool(d.use)) for d in prefs.devices]
        gpu = [device for device in prefs.devices if device.type == "OPTIX"]
        need(gpu, "Original first-OPTIX device selection is unavailable")
        for device in prefs.devices: device.use = device == gpu[0]
        return dict(query_performed=True, backend=prefs.compute_device_type,
            devices=[dict(id=d.id, name=d.name, type=d.type, use=bool(d.use)) for d in prefs.devices],
            policy="Original Capture first-OPTIX selection; no preference file saved")

    def close(self):
        if self.saved is None: return dict(complete=True, changed=False)
        prefs = self.bpy.context.preferences.addons["cycles"].preferences
        saved = {(key, kind): use for key, kind, use in self.saved["devices"]}
        for device in prefs.devices:
            if (device.id, device.type) in saved: device.use = saved[(device.id, device.type)]
        prefs.compute_device_type = self.saved["backend"]
        current = {(d.id, d.type): bool(d.use) for d in prefs.devices}
        need(prefs.compute_device_type == self.saved["backend"] and all(current.get(key) == use for key, use in saved.items()),
             "Process-local GPU preferences did not restore")
        return dict(complete=True, changed=True,
            scope="Original backend and post-discovery flags restored; discovery may add process-local entries, never saved")


def native_arrays(raw, np):
    """The original native AOV-depth/coverage and authored-team calculation."""
    rgba, weight = raw["rgba"], raw["weight"]
    alpha = rgba[:, :, 3]; covered = alpha > 0
    need(np.isfinite(rgba).all() and np.isfinite(weight).all() and (weight[covered] > 0).all(), "Native covered AOV weight is invalid")
    depth = np.divide(raw["zaid"], weight, out=np.full_like(weight, np.inf), where=weight > 0)
    eligibility = np.divide(raw["team"], weight, out=np.zeros_like(weight), where=weight > 0)
    need(np.isfinite(eligibility).all() and eligibility.min() >= -.0001 and eligibility.max() <= 1.001,
         "Original authored-team eligibility bounds failed")
    team = np.clip(eligibility, 0, 1) * alpha
    need((np.isfinite(depth[covered]) & (depth[covered] > 0) & (depth[covered] < 65.534)).all(), "Native covered camera depth is invalid")
    need(np.isfinite(team).all() and team.min() > -.0001 and float((team - alpha).max()) <= .01, "Original team bounds failed")
    team = np.clip(team, 0, alpha)
    from hybrid_batch_probe import validate_fields
    validate_fields((rgba, depth, team), np)
    delta = np.abs(raw["z"][covered] - depth[covered]); delta = delta[np.isfinite(delta)]
    return dict(rgba=rgba, depth=depth, team=team), dict(
        depth_source="Native camera-depth AOV / native AOV coverage", team_source="Native authored eligibility / coverage times beauty alpha",
        unfiltered_z_difference_max_m=float(delta.max()) if delta.size else None,
        native_AOV_coverage_max=float(weight.max()))


def read_fields(bpy, np, scratch, prefix, extent):
    from aov_probe import PASS_NAMES
    from buffers import NativeFieldReader
    names = tuple(name for name, _ in NATIVE) + PASS_NAMES
    paths = {}
    for name in names:
        matches = list(Path(scratch).glob(prefix + name + "_*.exr"))
        need(len(matches) == 1, "One exact owned EXR required: " + name)
        paths[name] = matches[0]
    need(len(set(paths.values())) == 13 and set(Path(scratch).iterdir()) == set(paths.values()), "Unexpected/aliased scratch output")
    pixels = extent[0] * extent[1]
    pins = {name: pin(path, 20 * pixels + 65536) for name, path in paths.items()}
    transport = FileImages(bpy, paths.values())
    reader = NativeFieldReader(lambda: transport, max_pixels=pixels, unlink=False)
    raw = {name: (reader.read_rgba if name == "rgba" else reader.read_scalar)(paths[name], extent) for name, _ in NATIVE}
    arrays, info = native_arrays(raw, np)
    for name in PASS_NAMES:
        arrays[name] = (reader.read_scalar if name == "coverage" else reader.read_rgba)(paths[name], extent)
        need(np.isfinite(arrays[name]).all(), "Nonfinite observed field: " + name)
    need(not transport.live, "Decoded EXR images remain live")
    return arrays, info, pins


def archive(path, arrays, np, remaining):
    from assembly_probe import write_arrays
    need(sum(value.nbytes for value in arrays.values()) + 2**20 <= remaining, "Conservative archive reservation exceeds remaining output")
    result = write_arrays(path, arrays, maximum_file_bytes=remaining)
    with np.load(path, allow_pickle=False) as loaded:
        need(set(loaded.files) == set(arrays) and all(loaded[name].dtype == value.dtype and
            loaded[name].shape == value.shape and loaded[name].tobytes() == value.tobytes() for name, value in arrays.items()),
            "Numeric archive failed exact array readback")
    return result


def film_state(scene):
    return dict(canvas=[scene.render.resolution_x, scene.render.resolution_y],
        percentage=scene.render.resolution_percentage,
        crop={name: getattr(scene.render, name) for name in CROP_FIELDS},
        samples=scene.cycles.samples, seed=scene.cycles.seed, animated_seed=scene.cycles.use_animated_seed,
        adaptive=scene.cycles.use_adaptive_sampling, denoise=scene.cycles.use_denoising,
        filter_width=scene.cycles.filter_width, pixel_filter_type=scene.cycles.pixel_filter_type,
        device=scene.cycles.device, threads=scene.render.threads,
        camera=dict(name=scene.camera.name, matrix=[list(row) for row in scene.camera.matrix_world],
            ortho_scale=scene.camera.data.ortho_scale, clip_start=scene.camera.data.clip_start, clip_end=scene.camera.data.clip_end),
        lights={ob.name: dict(matrix=[list(row) for row in ob.matrix_world], energy=ob.data.energy, hide=ob.hide_render)
                for ob in scene.objects if ob.type == "LIGHT"}, world=scene.world.name)


def validate_film(scene, source):
    state = film_state(scene)
    tiny = source.value["kind"] == "tiny_api"
    need(scene.render.engine == "CYCLES" and state["device"] == ("CPU" if tiny else "GPU")
         and state["samples"] == 64 and state["seed"] == 0 and not state["animated_seed"]
         and not state["adaptive"] and not state["denoise"] and state["threads"] == 2,
         "Frozen original stock sampling/device policy changed")
    need(state["canvas"] == source.crop["canvas"] and state["percentage"] == 100
         and state["crop"] == source.crop["actual_native_border"] and (tiny or state["filter_width"] == .75),
         "Frozen original film/filter/crop policy changed")
    return state


def publish(out, result):
    raw = (json.dumps(result, indent=2, allow_nan=False) + "\n").encode("utf-8")
    need(len(raw) <= MAX_REPORT_BYTES, "Frozen render report exceeds2MiB")
    path = Path(out) / "SHIELD_FROZEN_RENDER.json"
    pending = path.with_suffix(".pending")
    pending.write_bytes(raw); pending.replace(path)


def failure(result, error, *, cleanup=None):
    record = dict(stage=result["stage"], error=repr(error))
    if hasattr(error, "diagnostic"):
        raw = json.dumps(error.diagnostic, allow_nan=False)
        if len(raw.encode()) <= 256 * 1024: record["diagnostic"] = json.loads(raw)
    result["cleanup_errors" if cleanup else "errors"].append(dict(record, operation=cleanup) if cleanup else record)
    result["complete"] = False


def run_loaded(bpy, np, source, out, scratch, stage, *, api=None):
    """One strict loaded-scene lifetime; no source actor/import/evaluation path."""
    if api is None:
        import frozen_pose as api
    from shield_response_probe import SEQUENCE, CASES, measure, response_analysis, digest
    from aov_probe import calibrate
    from cycles_callback_probe import main_ids, source_state, context_state
    started = time.monotonic()
    result = dict(schema="cat-shield-frozen-render/1", complete=False, errors=[], cleanup_errors=[], passes=[],
        stage="entry", kind=source.value["kind"], render_attempts=0, fixed=dict(sequence=[list(row) for row in SEQUENCE],
            cases=source.cases, action="lance_walk" if source.value["kind"] == "original_shield" else "tiny_api",
            phase=96 if source.value["kind"] == "original_shield" else None, facing=source.facing),
        source_actor_loaded=False, source_evaluation_performed=False, numeric_response_only=True,
        quality_equivalence_verified=False, target_transfer_qualified=False, complete_bank=False, installed=False,
        hard_timeout_seconds=MAX_SECONDS, output_limit_bytes=MAX_OUTPUT_BYTES)
    factory = device = loader = scope = None
    saved_arrays, written, same_film = {}, 0, None
    factory_fields = source_state(main_ids(bpy.data)); original_context = context_state(bpy)
    result["factory_before"] = factory_fields
    def deadline():
        need(time.monotonic() - started < MAX_SECONDS, "Frozen renderer exceeded finite300s; supervisor owns hard timeout")
    def clean(name, action):
        try:
            result[name] = action()
            return True
        except BaseException as error:
            failure(result, error, cleanup=name)
            return False
    try:
        result["stage"] = "qualify_factory_sinks"
        factory = FactoryImages(bpy)
        result["factory_images_before"] = factory.check()
        result["input_before_load"] = source.verify()
        deadline(); stage("before_frozen_loader")
        loader = api.FrozenPoseLoader(bpy, np, source.blend, source.expected)
        loader.load(); stage("after_frozen_loader")
        result["loader_initial_verify"] = loader.verify()
        nodes = output_nodes(loader.scene)
        device = DeviceScope(bpy, tiny=source.value["kind"] == "tiny_api")
        result["device"] = device.apply()
        result["input_after_load"] = source.verify()
        for label, logical_case in SEQUENCE:
            deadline(); result["stage"] = "before_" + label
            loader.activate(source.cases[logical_case]); loader.verify()
            state = validate_film(loader.scene, source)
            if same_film is None: same_film = state
            need(state == same_film, "A/A/B/B/A original film/seed/camera/lights changed")
            prefix = "frozen_" + label + "_"
            scope = OutputScope(loader.scene, nodes, source.crop, scratch, prefix)
            arrays = files = None
            arm_error = None
            try:
                redirected = scope.apply()
                stage("before_stock_render", label=label, case=source.cases[logical_case])
                began = time.monotonic(); result["render_attempts"] += 1
                with bpy.context.temp_override(scene=loader.scene, view_layer=loader.scene.view_layers[0]):
                    bpy.context.view_layer.update()
                    need(bpy.ops.render.render(scene=loader.scene.name, write_still=False) == {"FINISHED"}, "Stock render did not finish")
                render_seconds = time.monotonic() - began
                deadline(); stage("after_stock_render", label=label)
                need(scope.state() == redirected, "Stock render changed output paths/crop")
                factory.check()
                arrays, native_info, files = read_fields(bpy, np, scratch, prefix,
                    (source.extent["width"], source.extent["height"]))
                stage("after_field_read", label=label)
                row = dict(label=label, logical_case=logical_case, native_case=source.cases[logical_case],
                    render_seconds=render_seconds, native_info=native_info, same_film_sha256=digest(state),
                    actual_lobe_calibration=calibrate(arrays, np), temporary_exrs=list(files.values()))
                row["archive"] = archive(Path(out) / (label + ".npz"), arrays, np,
                    MAX_OUTPUT_BYTES - written - 8 * 2**20)
                written += row["archive"]["bytes"]
                # Keep EXRs on any read/validation/archive failure. Only exact
                # successfully archived owned files are removed.
                for item in files.values():
                    path = Path(item["path"])
                    need(pin(path, 20 * source.extent["pixels"] + 65536) == item, "Temporary EXR changed before retirement")
                    path.unlink()
                need(not any(Path(scratch).iterdir()), "Temporary EXRs remain after verified archive")
                row["temporary_exrs_removed_after_verified_archive"] = True
                if logical_case in saved_arrays:
                    row["versus_same_source_first"] = {name: measure(value, saved_arrays[logical_case][name], np)
                        for name, value in arrays.items()}
                else: saved_arrays[logical_case] = arrays
                result["passes"].append(row)
            except BaseException as error:
                arm_error = error
            finally:
                restored = clean(label + "_output_restore", scope.restore)
                scope = None
                clean(label + "_factory_images", factory.check)
                if restored: clean(label + "_loader_verify", loader.verify)
            if arm_error is not None: raise arm_error
            need(not result["cleanup_errors"], "Arm output/owner restoration failed")
            publish(out, result); stage("after_arm", label=label)
        result["stage"] = "response_analysis"
        result["analysis"], hypotheses = response_analysis(*(saved_arrays[key] for key in CASES), np)
        result["hypotheses"] = archive(Path(out) / "response_hypotheses.npz", hypotheses, np,
            MAX_OUTPUT_BYTES - written - 8 * 2**20)
        written += result["hypotheses"]["bytes"]
        result["complete"] = True
    except BaseException as error:
        failure(result, error)
        text = traceback.format_exc().encode("utf-8")[-64 * 1024:]
        (Path(out) / "FAILED.log").write_bytes(text)
    finally:
        if scope is not None: clean("final_output_restore", scope.restore)
        if factory is not None: clean("factory_images_before_loader_close", factory.check)
        if loader is not None:
            # The unchanged owner rejects every unexplained Main ID/owner.
            # No result admission, baseline mutation, unlink or forced release.
            clean("loader_cleanup", loader.close)
        if device is not None: clean("device_cleanup", device.close)
        if factory is not None: clean("factory_images_after_loader_close", factory.check)
        clean("input_after_close", source.verify)
        try:
            final = source_state(main_ids(bpy.data))
            need(final == factory_fields and context_state(bpy) == original_context,
                 "Original factory Main/source/context did not close exactly")
            result["factory_after"] = final
            result["factory_main_source_context_exact"] = True
        except BaseException as error: failure(result, error, cleanup="factory_source_bookend")
        result.update(numeric_archive_bytes=written, total_seconds=time.monotonic() - started,
            temporary_exrs_remaining=sorted(path.name for path in Path(scratch).iterdir()))
        if result["complete"]:
            need(result["render_attempts"] == 5 and len(result["passes"]) == 5 and not result["temporary_exrs_remaining"],
                 "Exactly five stock jobs and complete EXR retirement required")
        result["complete"] = bool(result["complete"] and not result["errors"] and not result["cleanup_errors"])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("input-manifest", "out", "scratch", "start-token"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--source-ref", required=True)
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    args = parser.parse_args(argv)
    sys.path.insert(0, str(HERE))
    from hybrid_batch_probe import pin_sources, StageLog, current_memory_sampler
    from assembly_probe import await_budget
    from execution_inputs import ExecutionInputs
    pins = pin_sources(args.source_ref, paths=source_paths())
    execution = ExecutionInputs(ROOT, args.source_ref, "lance_walk")
    out, scratch = validate_output(args.out, args.scratch)
    budget = validate_budget(await_budget(args.start_token))
    sample, startup = current_memory_sampler()
    need(sample()["job_limit_bytes"] == budget, "Actual whole Job differs from START")
    source = FrozenRenderInput(args.input_manifest, consumer_source_ref=args.source_ref)
    need(not source.path.is_relative_to(out) and not source.path.is_relative_to(scratch)
         and not source.blend.is_relative_to(out) and not source.blend.is_relative_to(scratch), "Input/output ownership overlaps")
    out.mkdir(parents=True, exist_ok=True); scratch.mkdir(parents=True, exist_ok=True)
    import bpy
    import numpy as np
    import cycles
    from cycles_readback import official_signature
    from cycles_callback_probe import registered_engine
    from shield_response_probe import loaded_paths
    official = official_signature(bpy, cycles)
    need(registered_engine(bpy, "CYCLES") is cycles.CyclesRender, "Stock Cycles registration differs")
    stage = StageLog(out / "stages.jsonl", sample, max_rows=256)
    result = None
    try:
        pins.update(pin_sources(args.source_ref, paths=loaded_paths()))
        execution.verify("before-frozen-load")
        result = run_loaded(bpy, np, source, out, scratch, stage)
    finally:
        if result is None:
            result = dict(schema="cat-shield-frozen-render/1", complete=False, stage="entry_failure",
                errors=[dict(error="Renderer failed before returning its bounded result")], cleanup_errors=[])
        try:
            execution.verify("final-close")
            need(registered_engine(bpy, "CYCLES") is cycles.CyclesRender, "Stock Cycles registration changed")
            need(pin_sources(args.source_ref, paths=[ROOT / path for path in pins]) == pins, "Executed renderer source changed")
            result["execution_inputs"] = execution.receipt()
            result["input_final"] = source.verify()
        except BaseException as error: failure(result, error, cleanup="execution_source_input_bookend")
        result.update(source_ref=args.source_ref, source_files=pins, hard_job_bytes=budget,
            memory_startup=startup, official_cycles=official, stage_memory=stage.summary(),
            source_import_scope="No Capture/loadout/donor import or editable actor evaluation")
        stage.close()
        actual = sum(path.stat().st_size for root in (out, scratch) for path in root.iterdir() if path.is_file())
        if actual + MAX_REPORT_BYTES > MAX_OUTPUT_BYTES:
            failure(result, RuntimeError("Actual output plus bounded final report exceeds64MiB"), cleanup="output_byte_cap")
        result["output_bytes_before_final_report"] = actual
        publish(out, result)
    if not result["complete"]: raise RuntimeError("Frozen shield renderer failed; SHIELD_FROZEN_RENDER.json preserved")


if __name__ == "__main__":
    main()
