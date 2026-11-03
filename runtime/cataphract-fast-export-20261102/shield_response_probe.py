"""One original shield/Yellow response experiment; never an export backend.

Reuse the existing original single-context renderer and observational passes.
The proposed radiance uses the *rendered target* DiffCol as an oracle: this
tests whether lighting reuse could work, not how to obtain target color cheaply.
No native/asset import precedes the committed-source and hard-Job START gates.
"""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import re
import sys
import time
import traceback
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CASES = ("shield_01", "shield_01_yellow")
SEQUENCE = (("base_first", CASES[0]), ("base_repeat", CASES[0]),
            ("yellow_first", CASES[1]), ("yellow_repeat", CASES[1]),
            ("base_bookend", CASES[0]))
MAX_OUTPUT_BYTES = 128 * 2**20
MAX_PIXELS = 2**20
LIBRARY_SHA = "36e74834122e5ebbb0f95ab7672016b565fc46f92bc27011f4c74614a7889d84"


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def refuse(message, diagnostic):
    json.dumps(diagnostic, allow_nan=False)
    error = RuntimeError(message); error.diagnostic = diagnostic
    raise error


def publish(out, result):
    path = Path(out) / "SHIELD_RESPONSE.json"
    pending = path.with_suffix(".pending")
    pending.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    pending.replace(path)


def validate_budget(value):
    if type(value) is not int or not 0 < value <= 5 * 2**30:
        raise RuntimeError("One-pattern response probe requires at most5GiB hard Job")
    return value


def role_parts(case):
    """Explicit source-family pairing; never strip arbitrary object suffixes."""
    found = {}
    for name in case["objects"]:
        if case["groups"][name] != "shield":
            continue
        match = re.fullmatch(r"R100_Shield_01_Part_([01])(?:\.\d{3})?", name)
        if not match or int(match[1]) in found:
            raise RuntimeError("Unknown/ambiguous chevrons_gold role object: " + name)
        found[int(match[1])] = name
    if set(found) != {0, 1}:
        raise RuntimeError("Exactly the two original chevrons_gold shield parts required")
    return found


def surface_flags_pair(materials):
    names = ("surface_render_method", "use_backface_culling")
    flags = [{key: getattr(material, key) for key in names if hasattr(material, key)} for material in materials]
    if len(flags) != 2 or flags[0] != flags[1]:
        refuse("Original/Yellow material-level surface settings differ", dict(stage="paired-material-flags", flags=flags))
    return flags


def preflight(cap, np, bpy):
    from transfer import MaterialSignature, _Graph, _scalar_rna, _hash, _image_token, classify
    from variant_field_probe import mesh_receipt
    from hybrid_probe import aov_signature
    from material_probe import material_description
    if tuple(cap.cases) != CASES:
        raise RuntimeError("Exact original and Yellow pair required")
    catalog = [row for row in cap.inp["shields"] if row["key"] == "almond_kite/chevrons_gold"]
    expected_library = "art/cataphract/review/shield_packages_r100/_work/trial_c/libraries/almond_kite/chevrons_gold.blend"
    if (len(catalog) != 1 or catalog[0]["library"] != expected_library or catalog[0]["sha256"] != LIBRARY_SHA
            or catalog[0]["index"] != 1):
        raise RuntimeError("Original approved chevrons_gold catalog/source SHA differs")
    rows, geometry, parts = [], [], [role_parts(cap.cases[key]) for key in CASES]
    shared = []
    for case, mapping, palette in zip(cap.cases.values(), parts, (1, 4)):
        if (case["shield"] != "almond_kite/chevrons_gold" or case["role"] != "shield"
                or case["palette"] != palette):
            raise RuntimeError("Unexpected source shield/owner recipe")
        shared.append(set(case["objects"]) - set(mapping.values()))
    if shared[0] != shared[1]:
        raise RuntimeError("Original/Yellow indirect actor membership differs")
    for name in shared[0]:
        a, b = (cap.cases[key] for key in CASES)
        if a["groups"][name] != b["groups"][name] or tuple(a["slots"][name]) != tuple(b["slots"][name]):
            raise RuntimeError("Unchanged indirect actor materials differ: " + name)
    for part, expected in ((0, (6858, 6)), (1, (1932, 1))):
        names = [mapping[part] for mapping in parts]
        meshes = [cap.clones[name].data for name in names]
        receipts = [mesh_receipt(mesh, np) for mesh in meshes]
        if receipts[0] != receipts[1]:
            refuse("Evaluated shield UV/normal/attribute geometry differs: part" + str(part),
                dict(stage="paired-evaluated-mesh", part=part, source_objects=names, paired_fields=receipts))
        if (len(meshes[0].vertices), len(cap.cases[CASES[0]]["slots"][names[0]])) != expected:
            raise RuntimeError("Unknown original shield vertex/slot inventory")
        if (not np.array_equal(cap.points[names[0]], cap.points[names[1]])
                or not np.array_equal(cap.triangles[names[0]], cap.triangles[names[1]])
                or [list(r) for r in cap.matrices[names[0]]] != [list(r) for r in cap.matrices[names[1]]]):
            refuse("Evaluated original/Yellow world geometry differs", dict(stage="paired-world-geometry", part=part,
                source_objects=names, points=[dict(shape=list(cap.points[n].shape), sha256=hashlib.sha256(cap.points[n].tobytes()).hexdigest()) for n in names],
                triangles=[dict(shape=list(cap.triangles[n].shape), sha256=hashlib.sha256(cap.triangles[n].tobytes()).hexdigest()) for n in names],
                matrices=[[list(r) for r in cap.matrices[n]] for n in names]))
        geometry.append(dict(part=part, original_objects=names, mesh_fields=receipts,
            actual_ids=[dict(object=cap.clones[name].as_pointer(), mesh=cap.clones[name].data.as_pointer(),
                world_points_sha256=hashlib.sha256(cap.points[name].tobytes()).hexdigest(),
                world_matrix=[list(r) for r in cap.matrices[name]]) for name in names]))
        slots = [cap.cases[key]["slots"][name] for key, name in zip(CASES, names)]
        for index, pair in enumerate(zip(*slots)):
            mats = [cap.material(m) for m in pair]
            if any(m is None or not m.use_nodes for m in mats):
                raise RuntimeError("Explicit native material required in every shield slot")
            material_flags = surface_flags_pair(mats)
            signatures, whole = [], []
            for material, flags in zip(mats, material_flags):
                signatures.append(MaterialSignature.capture(material, resolve_image_path=bpy.path.abspath))
                outputs = [n for n in material.node_tree.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output]
                if len(outputs) != 1:
                    raise RuntimeError("One actual material output required")
                output = outputs[0]
                if output.inputs["Volume"].is_linked or output.inputs["Displacement"].is_linked:
                    raise RuntimeError("Unexpected volume/displacement on shield")
                links = list(output.inputs["Surface"].links)
                if len(links) != 1 or links[0].from_node.type != "BSDF_PRINCIPLED":
                    raise RuntimeError("One direct native Principled closure required")
                whole.append(_hash(dict(surface=_Graph(bpy.path.abspath).node(links[0].from_node),
                    output=_scalar_rna(output), cycles=_scalar_rna(material.cycles), material=flags)))
            changed = part == 1 and index == 0
            decision = classify(*signatures)
            if changed:
                if decision.mode != "diffuse_transfer_pilot":
                    raise RuntimeError("Actual fixed-paint closure is unsupported: " + repr(decision))
                if any(bool(m.get("team_colour")) for m in pair):
                    raise RuntimeError("Fixed heraldry unexpectedly becomes team eligible")
            elif whole[0] != whole[1]:
                raise RuntimeError("Non-paint source surface differs: part/slot" + str((part, index)))
            if aov_signature(mats[0]) != aov_signature(mats[1]):
                raise RuntimeError("Native Z/TEAM/WEIGHT semantics differ across source pair")
            rows.append(dict(part=part, slot=index, source_objects=names,
                source_materials=[dict(name=m.name, pointer=m.as_pointer()) for m in pair],
                render_materials=[dict(name=m.name, pointer=m.as_pointer()) for m in mats],
                changed=changed, surface_sha256=whole, signatures=[asdict(s) for s in signatures],
                decision=asdict(decision), material_surface_flags=material_flags, native_aovs=aov_signature(mats[0])))
            if changed:
                rows[-1]["actual_original_graphs"] = [material_description(m) for m in mats]
                rows[-1]["actual_texture_payloads"] = [[dict(node=node.name,
                    **_image_token(node.image, bpy.path.abspath)) for node in m.node_tree.nodes
                    if node.type == "TEX_IMAGE"] for m in mats]
    return dict(parts=parts, evaluated_geometry=geometry, slots=rows, evaluated_geometry_exact=True,
        shared_secondary_actor_objects=len(shared[0]), changed_material_slots=1,
        fixed_pattern="almond_kite/chevrons_gold", source_catalog=catalog[0])


class _Forward:
    """Synchronous instrumentation boundary; returned RNA values stay native."""
    def __init__(self, target, **overrides):
        object.__setattr__(self, "_target", target)
        object.__setattr__(self, "_overrides", overrides)
    def __getattr__(self, name):
        return self._overrides[name] if name in self._overrides else getattr(self._target, name)
    def __setattr__(self, name, value): setattr(self._target, name, value)


class _Created:
    """Record the exact result of each existing installer's creation call."""
    def __init__(self, target, record): self.target, self.record = target, record
    def __iter__(self): return iter(self.target)
    def __getattr__(self, name): return getattr(self.target, name)
    def new(self, *args, **kwargs):
        value = self.target.new(*args, **kwargs); self.record(value); return value
    def add(self, *args, **kwargs):
        value = self.target.add(*args, **kwargs); self.record(value); return value


class Observations:
    """Use only constructor-created copies; restore their exact shader graphs."""
    def __init__(self, cap, bpy):
        from aov_probe import ALBEDO, PASSES
        from hybrid_probe import shader_signature, aov_signature
        self.cap, self.bpy, self.output, self.closed = cap, bpy, None, False
        self.view = bpy.context.view_layer
        self.flags = {flag: getattr(self.view, flag) for flag, _ in PASSES.values()}
        if self.view.aovs.get(ALBEDO) is not None:
            raise RuntimeError("Observation AOV already exists; refuse foreign ownership")
        originals = {m.as_pointer() for case in cap.cases.values() for slots in case["slots"].values() for m in slots if m}
        self.mats = list(cap.materials.values())
        if any(m.as_pointer() in originals or m.users for m in self.mats):
            raise RuntimeError("Observations require unused original-render material copies")
        self.before = {m.as_pointer(): (shader_signature(m), {n.as_pointer() for n in m.node_tree.nodes}, aov_signature(m)) for m in self.mats}
        self.comp_nodes = {n.as_pointer() for n in cap.s.node_tree.nodes}
        self.original_aovs = {a.as_pointer(): (a.name, a.type) for a in self.view.aovs}
        self.aov = None
        self.created_nodes = {m.as_pointer(): [] for m in self.mats}
        self.created_compositor = []
        self.created_aovs = []

    def install(self):
        from aov_probe import install_observations, ALBEDO
        material_proxies = {}
        for key, material in self.cap.materials.items():
            material_proxies[key] = _Forward(material, node_tree=_Forward(material.node_tree,
                nodes=_Created(material.node_tree.nodes, self.created_nodes[material.as_pointer()].append)))
        def compositor_created(node):
            self.created_compositor.append(node); self.output = node
        def aov_created(aov):
            self.created_aovs.append(aov); self.aov = aov
        cap_proxy = _Forward(self.cap, materials=material_proxies,
            s=_Forward(self.cap.s, node_tree=_Forward(self.cap.s.node_tree,
                nodes=_Created(self.cap.s.node_tree.nodes, compositor_created))))
        bpy_proxy = _Forward(self.bpy, context=_Forward(self.bpy.context,
            view_layer=_Forward(self.view, aovs=_Created(self.view.aovs, aov_created))))
        output, materials = install_observations(cap_proxy, bpy_proxy)
        if output is not self.output or len(self.created_compositor) != 1 or len(self.created_aovs) != 1:
            raise RuntimeError("Existing installer returned an untracked native creation")
        if self.aov is None:
            raise RuntimeError("Actual color observation AOV was not created")
        rows = []
        for material in self.mats:
            if not materials[material.name]["base_color_aov_supported"]:
                continue
            bsdf = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            nodes = [n for n in material.node_tree.nodes if n.type == "OUTPUT_AOV" and n.aov_name == ALBEDO]
            if len(nodes) != 1:
                raise RuntimeError("Actual sampled Base Color requires one owned AOV writer")
            base, actual = bsdf.inputs["Base Color"], nodes[0].inputs["Color"]
            origin = lambda socket: [(l.from_node.as_pointer(), l.from_socket.identifier) for l in socket.links]
            if origin(base) != origin(actual) or (not base.is_linked and list(base.default_value) != list(actual.default_value)):
                raise RuntimeError("Observation does not read the actual final Base Color shader output")
            rows.append(dict(material=material.name, pointer=material.as_pointer(),
                base_color_upstream=origin(base), actual_aov_upstream=origin(actual),
                sampled_final_shader_output=True))
        return dict(actual_base_color_writers=rows, material_descriptions=materials,
            target_color_source="Original texture/predicate/luma/clamp graph output, evaluated by original Cycles")

    def close(self):
        if self.closed:
            return dict(complete=True, already_closed=True)
        from aov_probe import ALBEDO
        from hybrid_probe import shader_signature, aov_signature
        # Preflight every owned addition before the first destructive operation.
        additions = []
        for material in self.mats:
            before = self.before[material.as_pointer()][1]
            current = {n.as_pointer() for n in material.node_tree.nodes}
            nodes = [n for n in material.node_tree.nodes if n.as_pointer() not in before]
            tracked = self.created_nodes[material.as_pointer()]
            if (not before <= current or {n.as_pointer() for n in nodes} != {n.as_pointer() for n in tracked}
                    or any(n.type != "OUTPUT_AOV" or n.aov_name != ALBEDO for n in nodes) or len(nodes) > 1
                    or aov_signature(material) != self.before[material.as_pointer()][2]):
                raise RuntimeError("Unclassified material node ownership; preserve observations")
            additions.append((material, nodes))
        compositor = [n for n in self.cap.s.node_tree.nodes if n.as_pointer() not in self.comp_nodes]
        if ({n.as_pointer() for n in compositor} != {n.as_pointer() for n in self.created_compositor}
                or len(compositor) > 1 or any(n.type != "OUTPUT_FILE" for n in compositor)):
            raise RuntimeError("Unclassified compositor node ownership")
        current_aovs = {a.as_pointer(): (a.name, a.type) for a in self.view.aovs}
        expected_aovs = dict(self.original_aovs)
        expected_aovs.update({a.as_pointer(): (ALBEDO, "COLOR") for a in self.created_aovs})
        if (len(self.created_aovs) > 1 or current_aovs != expected_aovs
                or (self.created_aovs and self.aov is not self.created_aovs[0])):
            raise RuntimeError("Unclassified view AOV ownership")
        for material, nodes in additions:
            for node in nodes:
                material.node_tree.nodes.remove(node)
        for node in compositor:
            self.cap.s.node_tree.nodes.remove(node)
        if self.aov is not None:
            self.view.aovs.remove(self.aov)
        for flag, value in self.flags.items():
            setattr(self.view, flag, value)
        self.bpy.context.view_layer.update()
        if any(shader_signature(m) != self.before[m.as_pointer()][0]
                or aov_signature(m) != self.before[m.as_pointer()][2] for m in self.mats):
            raise RuntimeError("Original render-copy shader restoration failed")
        self.closed = True
        return dict(complete=True, original_render_copy_shaders_exact=True,
            removed_nodes=sum(len(nodes) for _, nodes in additions) + len(compositor),
            observation_aov_removed=self.view.aovs.get(ALBEDO) is None)


def measure(a, b, np):
    from variant_field_probe import numeric_comparison
    if a.shape != b.shape:
        raise RuntimeError("Fixed original crop shape changed")
    return numeric_comparison(a, b, np)


def response_analysis(base, yellow, np):
    """Measured lobes only: no Combined-derived residual or guessed albedo."""
    from aov_probe import calibrate
    from transfer import Association, combine_lobe
    for name in ("coverage", "team", "depth"):
        if base[name].shape != yellow[name].shape:
            raise RuntimeError("Original pair native fields differ in shape")
    calibration = calibrate(base, np)
    options = calibration[0]
    kwargs = dict(color_association=Association(options["color_association"]),
        direct_association=Association(options["light_association"]),
        indirect_association=Association(options["light_association"]))
    def lobe(source, kind, *, color=None, direct=None, indirect=None):
        return combine_lobe(source[kind + "_color"] if color is None else color,
            source[kind + "_direct"] if direct is None else direct,
            source[kind + "_indirect"] if indirect is None else indirect,
            source["rgba"][:, :, 3], source["coverage"], **kwargs).rgba
    def sum_lobes(diffuse, glossy):
        result = diffuse.copy(); result[:, :, :3] += glossy[:, :, :3]
        return result
    bg, yg = lobe(base, "glossy"), lobe(yellow, "glossy")
    bd, yd = lobe(base, "diffuse"), lobe(yellow, "diffuse")
    prediction = sum_lobes(lobe(base, "diffuse", color=yellow["diffuse_color"]), bg)
    hypotheses = dict(reused_diffuse_transport_and_glossy=prediction,
        diagnostic_actual_target_diffuse_transport_base_glossy=sum_lobes(yd, bg),
        diagnostic_base_direct_actual_target_indirect_base_glossy=sum_lobes(
            lobe(base, "diffuse", color=yellow["diffuse_color"], indirect=yellow["diffuse_indirect"]), bg),
        diagnostic_reused_diffuse_transport_actual_target_glossy=sum_lobes(
            lobe(base, "diffuse", color=yellow["diffuse_color"]), yg))
    rows = {name: measure(value, yellow["rgba"], np) for name, value in hypotheses.items()}
    return dict(association_calibration=options, all_reference_calibrations=calibration,
        convention_identifiability="Color/Light coverage factors can commute; best numerical reconstruction does not independently identify pass association",
        same_source_base_reconstruction=measure(sum_lobes(bd, bg), base["rgba"], np),
        same_source_yellow_reconstruction=measure(sum_lobes(yd, yg), yellow["rgba"], np),
        target_independent_calibration=calibrate(yellow, np), hypotheses=rows,
        preserved_fields={name: measure(base[name], yellow[name], np) for name in ("coverage", "team", "depth")},
        alpha=measure(base["rgba"][:, :, 3], yellow["rgba"][:, :, 3], np),
        target_color_is_rendered_oracle=True, target_transfer_qualified=False,
        limitation="Target DiffCol came from target render; no cheap albedo extraction, material-edge factorization, GI invariance or speed claim"), hypotheses


def loaded_paths():
    return [Path(m.__file__) for m in list(sys.modules.values())
        if isinstance(getattr(m, "__file__", None), str)
        and Path(m.__file__).is_relative_to(ROOT) and Path(m.__file__).suffix == ".py"]


def main_owners(bpy):
    """Images have their separate existing renderer-aware packed bookend."""
    return {str(value.as_pointer()): dict(type=type(value).__name__, name=value.name,
        users=int(value.users), fake=bool(value.use_fake_user)) for value in bpy.data.user_map()
        if not isinstance(value, bpy.types.Image)}


def api_fixture(args, out, bpy, pins, execution):
    """Asset-free proof of tracked existing AOV construction/removal only."""
    from hybrid_batch_probe import pin_sources
    from hybrid_probe import shader_signature, aov_signature
    if bpy.data.filepath:
        raise RuntimeError("Observation API fixture requires untouched factory Main")
    if json.loads(args.start_token.read_text())["jobCommitLimitBytes"] > 2 * 2**30:
        raise RuntimeError("Observation API fixture requires at most2GiB hard Job")
    out.mkdir(parents=True, exist_ok=True)
    before = {value.as_pointer(): value.users for value in bpy.data.user_map()}
    scene = source = copy = scope = None
    result = dict(schema="cat-shield-observation-api/1", complete=False, render_attempts=0,
        source_ref=args.source_ref, errors=[], cleanup_errors=[], original_assets_written=False)
    try:
        scene = bpy.data.scenes.new("CAT_Shield_Observation_API")
        scene.render.engine = "CYCLES"; scene.use_nodes = True
        source = bpy.data.materials.new("CAT_Shield_API_Protected"); source.use_nodes = True
        copy = source.copy(); copy.name = "CAT_Shield_API_Owned_Copy"
        # Same constructor-owned AOV layout as the real native render copies.
        for material in (source, copy):
            for name in ("CAT_NATIVE_Z", "CAT_NATIVE_TEAM", "CAT_NATIVE_WEIGHT"):
                node = material.node_tree.nodes.new("ShaderNodeOutputAOV"); node.aov_name = name
        source_before = (shader_signature(source), aov_signature(source))
        cap = SimpleNamespace(s=scene, scratch=out,
            cases={"fixture": dict(slots={"panel": (source,)})}, materials={source.as_pointer(): copy})
        with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
            for name in ("CAT_NATIVE_Z", "CAT_NATIVE_TEAM", "CAT_NATIVE_WEIGHT"):
                aov = bpy.context.view_layer.aovs.add(); aov.name = name; aov.type = "VALUE"
            scope = Observations(cap, bpy)
            result["installation"] = scope.install()
            result["restoration"] = scope.close()
        if (shader_signature(source), aov_signature(source)) != source_before:
            raise RuntimeError("Protected source material changed during API observations")
        result["protected_source_shader_exact"] = True
        result["complete"] = True
    except BaseException as error:
        result["errors"].append(repr(error))
        if hasattr(error, "diagnostic"): result["failure_diagnostic"] = error.diagnostic
        (out / "FAILED.log").write_text(traceback.format_exc(), encoding="utf-8")
    finally:
        if scope is not None and not scope.closed and scene is not None:
            try:
                with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
                    result["restoration"] = scope.close()
            except BaseException as error:
                result["complete"] = False; result["cleanup_errors"].append(repr(error))
        try:
            users = bpy.data.user_map(); owned = [value for value in users if value.as_pointer() not in before]
            owned_ids = {value.as_pointer() for value in owned}
            if any(user.as_pointer() not in owned_ids for value in owned for user in users[value]):
                raise RuntimeError("Owned API fixture acquired a protected/foreign Main user")
            bpy.data.batch_remove(ids=tuple(owned))
            if {value.as_pointer(): value.users for value in bpy.data.user_map()} != before:
                raise RuntimeError("Factory original Main/users changed after observation fixture")
            result["owned_cleanup"] = dict(complete=True, removed_ids=len(owned), factory_ids_and_users_exact=True)
        except BaseException as error:
            result["complete"] = False; result["cleanup_errors"].append(repr(error))
        try:
            pins.update(pin_sources(args.source_ref, paths=loaded_paths()))
            if pin_sources(args.source_ref, paths=[ROOT / p for p in pins]) != pins:
                raise RuntimeError("Observation fixture source pins changed")
            execution.verify("api-final-close")
        except BaseException as error:
            result["complete"] = False; result["cleanup_errors"].append(repr(error))
        result.update(source_files=pins, execution_inputs=execution.receipt())
        publish(out, result)
    if not result["complete"]:
        raise RuntimeError("Observation API fixture incomplete; inspect SHIELD_RESPONSE.json")
    print(json.dumps(dict(complete=True, render_attempts=0, evidence=str(out / "SHIELD_RESPONSE.json"))))
    return result


def main():
    parser = argparse.ArgumentParser()
    for name in ("start-token", "out", "scratch", "cache"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--source-ref", required=True)
    parser.add_argument("--api-only", action="store_true")
    parser.add_argument("--face", type=int, choices=range(8), default=0)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    sys.path.insert(0, str(HERE))
    from hybrid_batch_probe import validate_paths, pin_sources, source_paths, StageLog, current_memory_sampler
    from execution_inputs import ExecutionInputs
    from material_probe import await_start
    out, scratch, cache = validate_paths(args.out, args.scratch, args.cache)
    extra = [Path(__file__), HERE / "aov_probe.py", HERE / "transfer.py", HERE / "variant_field_probe.py"]
    pins = pin_sources(args.source_ref, paths=source_paths() + extra)
    execution = ExecutionInputs(ROOT, args.source_ref, "lance_walk")
    await_start(args.start_token)
    budget = validate_budget(json.loads(args.start_token.read_text())["jobCommitLimitBytes"])
    import bpy
    if args.api_only:
        return api_fixture(args, out, bpy, pins, execution)
    import numpy as np
    from selective import SelectiveCapture, staged
    from assembly_probe import freeze_snapshot_boundary, clear_owned_snapshot
    from source_refs import load_prepared
    from view_probe import verified_preparation
    from buffers import NativeFieldReader
    from image_residency import ImageResidency
    from aov_probe import PASS_NAMES, assign_output_paths, calibrate
    from samefilm_probe import render_state
    out.mkdir(parents=True, exist_ok=True); scratch.mkdir(parents=True, exist_ok=True)
    sample, startup = current_memory_sampler()
    if sample()["job_limit_bytes"] != budget:
        raise RuntimeError("Actual native hard Job differs from START")
    stages = StageLog(out / "stages.jsonl", sample)
    result = dict(schema="cat-one-shield-response/1", complete=False, passes=[], errors=[], cleanup_errors=[],
        source_ref=args.source_ref, cases=CASES, phase=96, facing=args.face, hard_job_limit_bytes=budget,
        memory_startup=startup, promoted=False, quality_equivalence_verified=False,
        target_transfer_qualified=False, complete_bank=False, installed=False)
    cap = boundary = observations = images = main_before = None
    began = time.monotonic(); arrays_by_label = {}; written = 0
    identity = lambda: (bpy.data.filepath, tuple((s.name, s.as_pointer()) for s in bpy.data.scenes))
    try:
        pins.update(pin_sources(args.source_ref, paths=loaded_paths()))
        loadout = sys.modules["loadout"]
        def hit_only(path, root, module, **kwargs):
            def refuse(): raise RuntimeError("Verified existing prepared-cache HIT required")
            return load_prepared(path, root, module, discovery_context_factory=refuse)
        prepared, result["preparation"] = verified_preparation(hit_only, cache, ROOT, loadout, identity)
        item = next(x for x in json.loads((ROOT / "art/cataphract/production/full_variants_20261028/inputs.json").read_text())["actions"] if x["action"] == "lance_walk")
        stages("before_constructor")
        cap = SelectiveCapture(item, scratch, selected=CASES, prepared=prepared)
        execution.verify("after-construction")
        result["source_guard_before"] = cap.verify()
        boundary = freeze_snapshot_boundary(cap, objects=bpy.data.objects, meshes=bpy.data.meshes, main_identity=identity)
        main_before = main_owners(bpy)
        images = ImageResidency(lambda: bpy.data.images, lambda: cap.images.keys, lambda: cap.s,
            materials_getter=lambda: bpy.data.materials, main_identity=identity)
        result["image_bookend_before"] = images.begin_bookend()
        stages("before_snapshot")
        # Existing original snapshot implementation, no eager tiled geometry.
        staged.StagedNativeCapture.snapshot(cap, item["frames"][96])
        execution.verify("after-snapshot")
        result["pair_preflight"] = preflight(cap, np, bpy)
        observations = Observations(cap, bpy)
        result["observations"] = observations.install()
        reader = NativeFieldReader(lambda: bpy.data.images, max_pixels=MAX_PIXELS)
        canvas = cap.native_cfg["canvas"]
        if (cap.cam.W != 2 * canvas["width"] or cap.cam.H != 2 * canvas["height"]
                or cap.cam.W * cap.cam.H > MAX_PIXELS):
            raise RuntimeError("Original fixed2x canvas exceeds the finite pixel contract")
        same_state = origin = None
        for label, key in SEQUENCE:
            if (cap.s.render.engine != "CYCLES" or cap.s.cycles.device != "GPU" or cap.s.cycles.samples != 64
                    or cap.s.cycles.use_denoising or cap.s.cycles.use_adaptive_sampling or cap.s.render.threads != 2):
                raise RuntimeError("Original PBR2x64 renderer settings changed")
            prefix = "fast_shield_response_" + label + "_"
            assign_output_paths(observations.output, prefix)
            stages("before_original_render", label=label, case=key)
            packet, info, (rgba, depth, team) = cap.render(key, args.face)
            state = render_state(cap)
            if same_state is None: same_state, origin = state, info["origin"]
            elif state != same_state or info["origin"] != origin:
                raise RuntimeError("Original pair seed/camera/film/crop changed")
            arrays = dict(rgba=rgba, depth=depth, team=team)
            for name in PASS_NAMES:
                paths = list(scratch.glob(prefix + name + "_*.exr"))
                if len(paths) != 1: raise RuntimeError("Expected one original observation field: " + name)
                arrays[name] = (reader.read_scalar if name == "coverage" else reader.read_rgba)(paths[0], (rgba.shape[1], rgba.shape[0]))
            if rgba.shape[0] * rgba.shape[1] > MAX_PIXELS:
                raise RuntimeError("Original field exceeds one-megapixel bound")
            path = out / (label + ".npz")
            reserve = sum(value.nbytes for value in arrays.values()) + 1024 * len(arrays)
            if written + reserve > MAX_OUTPUT_BYTES:
                raise RuntimeError("One-pattern conservative archive reservation exceeds128MiB")
            np.savez_compressed(path, **arrays)
            written += path.stat().st_size
            if written > MAX_OUTPUT_BYTES: raise RuntimeError("One-pattern evidence exceeds128MiB")
            row = dict(label=label, case=key, native_info=info, same_film_sha256=digest(state),
                actual_lobe_calibration=calibrate(arrays, np), file=path.name,
                sha256=hashlib.sha256(path.read_bytes()).hexdigest())
            if key in arrays_by_label:
                row["versus_same_source_first"] = {name: measure(arrays[name], arrays_by_label[key][name], np) for name in arrays}
            else: arrays_by_label[key] = arrays
            result["passes"].append(row); publish(out, result)
            stages("after_original_render", label=label, case=key)
            cap.assert_render_isolation(); cap.verify()
        result["analysis"], hypotheses = response_analysis(*(arrays_by_label[key] for key in CASES), np)
        if written + sum(value.nbytes for value in hypotheses.values()) + 4096 > MAX_OUTPUT_BYTES:
            raise RuntimeError("One-pattern conservative hypothesis reservation exceeds128MiB")
        np.savez_compressed(out / "response_hypotheses.npz", **hypotheses)
        written += (out / "response_hypotheses.npz").stat().st_size
        if written > MAX_OUTPUT_BYTES: raise RuntimeError("One-pattern evidence exceeds128MiB")
        result["complete"] = True
    except BaseException as error:
        result["errors"].append(repr(error))
        if hasattr(error, "diagnostic"): result["failure_diagnostic"] = error.diagnostic
        (out / "FAILED.log").write_text(traceback.format_exc(), encoding="utf-8")
    finally:
        def clean(name, fn):
            try: result[name] = fn()
            except BaseException as error:
                result["complete"] = False; result["cleanup_errors"].append(name + ": " + repr(error))
                if hasattr(error, "diagnostic"): result[name + "_failure_diagnostic"] = error.diagnostic
        if observations is not None: clean("observation_cleanup", observations.close)
        if cap is not None: clean("source_guard_after", cap.verify)
        if cap is not None and boundary is not None:
            clean("snapshot_cleanup", lambda: clear_owned_snapshot(cap, boundary,
                objects=bpy.data.objects, meshes=bpy.data.meshes, main_identity=identity))
        if main_before is not None:
            def verify_main():
                after = main_owners(bpy)
                if after != main_before:
                    refuse("Postconstruction non-image Main IDs/users changed", dict(stage="final-main-ownership",
                        missing=[key for key in main_before if key not in after],
                        added={key: row for key, row in after.items() if key not in main_before},
                        changed={key: dict(before=row, after=after[key]) for key, row in main_before.items()
                            if key in after and row != after[key]}))
                return dict(complete=True, exact_original_nonimage_ids_users=True, protected_ids=len(after))
            clean("main_owner_bookend", verify_main)
        if images is not None:
            clean("image_bookend_after", images.finish_bookend)
            if result.get("image_bookend_after", {}).get("preserved") is not True:
                result["complete"] = False
        try:
            pins.update(pin_sources(args.source_ref, paths=loaded_paths()))
            if pin_sources(args.source_ref, paths=[ROOT / p for p in pins]) != pins:
                raise RuntimeError("Executed source files changed")
            execution.verify("final-close")
        except BaseException as error:
            result["complete"] = False; result["cleanup_errors"].append("source_inputs: " + repr(error))
        result.update(source_files=pins, execution_inputs=execution.receipt(),
            output_bytes=written, total_seconds=time.monotonic() - began, stage_memory=stages.summary())
        stages.close(); publish(out, result)
    if not result["complete"]:
        raise RuntimeError("One-pattern response incomplete; inspect SHIELD_RESPONSE.json")
    print(json.dumps(dict(complete=True, evidence=str(out / "SHIELD_RESPONSE.json"), target_transfer_qualified=False)))
    return result


if __name__ == "__main__":
    main()
