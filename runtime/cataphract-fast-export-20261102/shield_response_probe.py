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


def validate_memory_options(args):
    if args.image_residency not in ("off", "observe", "inactive"):
        raise ValueError("Explicit existing image residency mode required")
    if args.api_only and (args.image_residency != "off" or args.metadata_oracle is not None):
        raise ValueError("Asset-free API proof cannot exercise actor memory policies")


def prepare_residency_render(cap, residency, *, key, face, label):
    """Protect the complete current indirect actor before the existing sweep."""
    if residency is not None:
        cap.facing(face)
        cap.activate(key)
        cap.assert_render_isolation()
        residency("pre_render", label=label, case=key)


def finish_metadata_option(option, path, stages):
    """Monitoring failures cannot skip the existing wrapper restoration."""
    errors, report = [], None
    for action in (lambda: stages("before_metadata_close"), option.finish,
                   lambda: stages("after_metadata_close")):
        try:
            action()
        except BaseException as error:
            errors.append(error)
    try:
        report = option.report()
        option.publish(path)
    except BaseException as error:
        errors.append(error)
    if errors:
        error = BaseExceptionGroup("Qualified metadata close incomplete", errors)
        error.diagnostic = report
        raise error
    return report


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


def render_layer_context(cap, bpy, *, require_owned=True):
    """Read the actual source ID: a tree owner alone does not bind RLayers."""
    scene = cap.s; tree = scene.node_tree
    layers = [n for n in tree.nodes if n.type == "R_LAYERS"] if tree else []
    if len(scene.view_layers) != 1 or len(layers) != 1:
        raise RuntimeError("One owned scene view layer and RenderLayers node required")
    node, view = layers[0], scene.view_layers[0]
    ptr = lambda value: value.as_pointer() if value is not None else 0
    row = dict(scene=ptr(scene), tree=ptr(tree), embedded=bool(tree.is_embedded_data),
        render_layer=ptr(node), node_tree=ptr(node.id_data), source_scene=ptr(node.scene),
        selected_layer=node.layer, expected_layer=view.name, view_layer=ptr(view),
        context_scene=ptr(bpy.context.scene), context_view_layer=ptr(bpy.context.view_layer),
        engine=scene.render.engine,
        source_engine=node.scene.render.engine if node.scene is not None else None,
        outputs=[dict(name=s.name, identifier=s.identifier) for s in node.outputs])
    owned = (row["embedded"] and row["node_tree"] == row["tree"] and row["source_scene"] == row["scene"]
        and row["selected_layer"] == row["expected_layer"] and row["context_scene"] == row["scene"]
        and row["context_view_layer"] == row["view_layer"])
    row["owned_source_context_exact"] = owned
    if require_owned and not owned:
        refuse("RenderLayers source scene/layer/context differs from owned observation scene", row)
    return row


def create_owned_render_layer(cap, bpy):
    """Create one new owned node under the context its initializer consumes."""
    if any(node.type == "R_LAYERS" for node in cap.s.node_tree.nodes):
        raise RuntimeError("Owned RenderLayers creation cannot replace an existing node")
    with bpy.context.temp_override(scene=cap.s, view_layer=cap.s.view_layers[0]):
        node = cap.s.node_tree.nodes.new("CompositorNodeRLayers")
        receipt = render_layer_context(cap, bpy)
    return node, receipt


def legacy_owned_preflight(owner, now):
    """Same finite owner/count/fake admission used by the existing API owner.

    Its protected-source comparison is done separately for the single declared
    borrowed Scene reference. No owned ID is changed before both gates pass.
    """
    ptr = lambda value: value.as_pointer()
    items = [value for values in owner.owned.values() for value in values]
    if len(items) > 64:
        raise RuntimeError("Bounded legacy owned-ID population exceeded")
    allowed = {ptr(value) for value in items} | {ptr(scene.collection) for scene in owner.owned["scenes"]}
    users = owner.bpy.data.user_map(subset=set(items))
    if any(len(incoming) > 64 for incoming in users.values()):
        raise RuntimeError("Bounded legacy incoming-owner population exceeded")
    if any(ptr(user) not in allowed for incoming in users.values() for user in incoming):
        raise RuntimeError("Foreign user before legacy owned node reference release")
    extra = owner.qualified_scene_extra(now, users)
    if any(value.use_fake_user or (value.users != len(users.get(value, set())) and value is not extra) for value in items):
        raise RuntimeError("Unqualified owned users before legacy node reference release")
    return dict(complete=True, owned_ids=len(items), incoming_owners_qualified=True,
        user_counts_and_fake_flags_qualified=True, qualified_scene_extra=ptr(extra) if extra is not None else None,
        before_owned_reference_mutation=True)


def scene_reference_diagnostic(scene, bpy):
    incoming = bpy.data.user_map(subset={scene}).get(scene, set())
    if len(incoming) > 64:
        raise RuntimeError("Scene reference diagnostic exceeds64 incoming owners")
    return dict(pointer=scene.as_pointer(), users=int(scene.users), fake=bool(scene.use_fake_user),
        extra=bool(scene.use_extra_user), incoming_owners=sorted(value.as_pointer() for value in incoming),
        scope="Public users/extra flag and incoming Main-owner SET; private EXTRAUSER_SET is not read")


def source_state_diagnostic(before, actual, expected):
    """Bounded canonical diagnostics; never repair or admit a differing field."""
    encoded = json.dumps(dict(before=before, actual=actual, expected=expected), allow_nan=False)
    if len(encoded.encode("utf-8")) > 1024**2:
        raise RuntimeError("Protected SourceState diagnostic exceeds1MiB")
    values = json.loads(encoded); differences = {}
    def compare(left, right, path, rows):
        if len(rows) >= 512:
            raise RuntimeError("Protected SourceState diagnostic exceeds512 differences")
        if isinstance(left, dict) and isinstance(right, dict) and left.keys() == right.keys():
            for key in left: compare(left[key], right[key], path + [key], rows)
        elif isinstance(left, list) and isinstance(right, list) and len(left) == len(right):
            for index, (a, b) in enumerate(zip(left, right)): compare(a, b, path + [index], rows)
        elif type(left) is not type(right) or left != right:
            rows.append(dict(path=path, left=left, right=right))
    for name in ("before", "expected"):
        rows = []; compare(values[name], values["actual"], [], rows); differences[name + "_versus_actual"] = rows
    return dict(complete=True, original_source_exact=not differences["before_versus_actual"],
        assumed_source_exact=not differences["expected_versus_actual"], differences=differences,
        comparison_scope="Exact canonical existing SourceState values; no user-count adjustment or tolerance")


def api_fixture(args, out, bpy, pins, execution):
    """Asset-free proof of tracked existing AOV construction/removal only."""
    from hybrid_batch_probe import pin_sources
    from hybrid_probe import shader_signature, aov_signature
    from cycles_callback_probe import main_ids, source_state, context_state, factory_render_results, pointer
    from cycles_readback_probe import ReadbackFixture
    from cycles_readback import official_signature
    from eevee_api_probe import EeveeAPIFixture
    import numpy as np
    import cycles
    official = official_signature(bpy, cycles)
    if bpy.data.filepath:
        raise RuntimeError("Observation API fixture requires untouched factory Main")
    if json.loads(args.start_token.read_text())["jobCommitLimitBytes"] > 2 * 2**30:
        raise RuntimeError("Observation API fixture requires at most2GiB hard Job")
    out.mkdir(parents=True, exist_ok=True)
    pins.update(pin_sources(args.source_ref, paths=loaded_paths()))
    owner = EeveeAPIFixture(bpy, np, cycles, out)
    owner.result["factory_render_result_before"] = factory_render_results(bpy.data)
    source_context = context_state(bpy)
    factory_scene = bpy.context.scene
    factory_users = factory_scene.users
    factory_owners = set(bpy.data.user_map(subset={factory_scene}).get(factory_scene, set()))
    factory_reference_before = scene_reference_diagnostic(factory_scene, bpy)
    scene = source = copy = scope = None
    result = dict(schema="cat-shield-observation-api/1", complete=False, render_attempts=0,
        source_ref=args.source_ref, official_source=official, errors=[], cleanup_errors=[], original_assets_written=False)
    result["factory_reference_before"] = factory_reference_before
    try:
        scene = owner.own("scenes", bpy.data.scenes.new("CAT_Shield_Observation_API")); owner.scene = scene
        # Causal negative: this is the exact failed outside-context creation.
        # Blender's node initializer uses CTX_data_scene(C), not tree ownership.
        scene.render.engine = "CYCLES"; scene.use_nodes = True
        source = owner.own("materials", bpy.data.materials.new("CAT_Shield_API_Protected")); source.use_nodes = True
        copy = owner.own("materials", source.copy()); copy.name = "CAT_Shield_API_Owned_Copy"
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
            result["legacy_context_before"] = render_layer_context(cap, bpy, require_owned=False)
            legacy_layer = next(n for n in scene.node_tree.nodes if n.type == "R_LAYERS")
            if legacy_layer.scene != factory_scene:
                raise RuntimeError("Legacy initializer did not reproduce the actual foreign factory Scene binding")
            scope = Observations(cap, bpy)
            try:
                scope.install()
            except RuntimeError as error:
                if str(error) != "Missing actual render pass socket: DiffCol": raise
                result["legacy_expected_failure"] = dict(error=str(error),
                    context=render_layer_context(cap, bpy, require_owned=False))
            else:
                raise RuntimeError("Legacy outside-context pass-binding negative did not fail as recorded")
            finally:
                result["legacy_restoration"] = scope.close()
        # Qualify exactly one known borrowed reference before clearing it.
        # Its known incoming-owner SET gains this node's owned Scene. Public
        # users and protected SourceState remain EXACT; a SET is not a count.
        now = main_ids(bpy.data)
        if any(set(now[k]) != set(owner.before[k]) | {pointer(x) for x in owner.owned[k]} for k in now):
            raise RuntimeError("Unknown Main ID before releasing legacy owned node reference")
        current = source_state({k: {p: now[k][p] for p in owner.before[k]} for k in now})
        expected = json.loads(json.dumps(owner.protected))
        result["factory_reference_after_legacy"] = scene_reference_diagnostic(factory_scene, bpy)
        result["legacy_source_state_diagnostic"] = source_state_diagnostic(owner.protected, current, expected)
        result["legacy_release_preflight"] = dict(factory_scene=pointer(factory_scene),
            actual_users=factory_scene.users, expected_users=factory_users,
            actual_incoming_owners=sorted(pointer(x) for x in bpy.data.user_map(subset={factory_scene}).get(factory_scene, set())),
            expected_incoming_owners=sorted(pointer(x) for x in factory_owners | {scene}),
            protected_source_except_known_reference_exact=json.loads(json.dumps(current)) == expected,
            original_context_exact=context_state(bpy) == source_context)
        # JSON roundtrip makes only tuple/list graph representations uniform.
        if (json.loads(json.dumps(current)) != expected or context_state(bpy) != source_context
                or factory_scene.users != factory_users
                or set(bpy.data.user_map(subset={factory_scene}).get(factory_scene, set())) != factory_owners | {scene}
                or not scene.node_tree.is_embedded_data or pointer(legacy_layer.id_data) != pointer(scene.node_tree)
                or [n for n in scene.node_tree.nodes if n.type == "R_LAYERS"] != [legacy_layer]
                or legacy_layer.scene != factory_scene):
            raise RuntimeError("Legacy borrowed Scene reference lacks exact source/context/ownership proof")
        result["legacy_owned_users_preflight"] = legacy_owned_preflight(owner, now)
        with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
            legacy_layer.scene = None
            if legacy_layer.scene is not None: raise RuntimeError("Known owned borrowed reference was not released")
            scene.node_tree.nodes.remove(legacy_layer)
        if (factory_scene.users != factory_users
                or set(bpy.data.user_map(subset={factory_scene}).get(factory_scene, set())) != factory_owners):
            raise RuntimeError("Factory Scene users did not restore after explicit borrowed reference release")
        ReadbackFixture.pre_close_guard(owner)
        result["legacy_borrowed_reference_release"] = dict(complete=True, factory_users_exact=True,
            protected_source_context_exact=True, reused_pre_close_guard=True)
        scope = None
        # Corrected creation uses the exact own-scene/own-layer context that
        # the original loaded actor constructor naturally has.
        owner.render_layer, result["owned_context_before"] = create_owned_render_layer(cap, bpy)
        with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
            scope = Observations(cap, bpy)
            result["installation"] = scope.install()
            result["owned_context_after"] = render_layer_context(cap, bpy)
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
            # Reuse the closed EEVEE API cleanup policy: exact embedded self
            # reference qualification/release, then the original complete
            # Main/source/context/owner gates and public extra-user handling.
            owner.close()
            result["owned_compositor_self_reference"] = owner.result.get("owned_compositor_self_reference")
            result["owned_scene_extra_release"] = owner.result.get("owned_scene_extra_release")
            result["owned_cleanup"] = owner.result["cleanup"]
            if context_state(bpy) != source_context:
                raise RuntimeError("Original source context changed after API cleanup")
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
    parser.add_argument("--image-residency", choices=("off", "observe", "inactive"), default="off")
    parser.add_argument("--metadata-oracle", type=Path, default=None)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    validate_memory_options(args)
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
    out.mkdir(parents=True, exist_ok=True); scratch.mkdir(parents=True, exist_ok=True)
    metadata_option = None
    metadata_read_seconds = 0.
    if args.metadata_oracle is not None:
        # Read/pin the original oracle before importing the actor modules.
        from metadata_option import MetadataOption
        started = time.monotonic()
        metadata_option = MetadataOption(args.metadata_oracle, work_root=ROOT / "_work")
        metadata_option.publish(out / "metadata.json")
        metadata_read_seconds = time.monotonic() - started
    import numpy as np
    from selective import SelectiveCapture, staged
    from assembly_probe import freeze_snapshot_boundary, clear_owned_snapshot
    from source_refs import load_prepared
    from view_probe import verified_preparation
    from buffers import NativeFieldReader
    from image_residency import ImageResidency
    from aov_probe import PASS_NAMES, assign_output_paths, calibrate
    from samefilm_probe import render_state
    sample, startup = current_memory_sampler()
    if sample()["job_limit_bytes"] != budget:
        raise RuntimeError("Actual native hard Job differs from START")
    stages = StageLog(out / "stages.jsonl", sample)
    result = dict(schema="cat-one-shield-response/1", complete=False, passes=[], errors=[], cleanup_errors=[],
        source_ref=args.source_ref, cases=CASES, phase=96, facing=args.face, hard_job_limit_bytes=budget,
        memory_startup=startup, promoted=False, quality_equivalence_verified=False,
        target_transfer_qualified=False, complete_bank=False, installed=False,
        memory_policies=dict(image_residency=args.image_residency, qualified_metadata=metadata_option is not None,
            native_memory_fit_verified=False, pristine_shield_cache=False))
    cap = boundary = observations = images = residency = main_before = None
    began = time.monotonic(); arrays_by_label = {}; written = 0
    identity = lambda: (bpy.data.filepath, tuple((s.name, s.as_pointer()) for s in bpy.data.scenes))
    try:
        pins.update(pin_sources(args.source_ref, paths=loaded_paths()))
        loadout = sys.modules["loadout"]
        def hit_only(path, root, module, **kwargs):
            def refuse(): raise RuntimeError("Verified existing prepared-cache HIT required")
            return load_prepared(path, root, module, discovery_context_factory=refuse)
        prepared, result["preparation"] = verified_preparation(hit_only, cache, ROOT, loadout, identity)
        if metadata_option is not None:
            if result["preparation"]["first"]["hit"] is not True:
                raise RuntimeError("Qualified metadata requires the verified prepared-cache HIT")
            stages("before_metadata_activation", oracle_read_seconds=metadata_read_seconds)
            metadata_option.activate(loadout.n, staged.efficient.speed_capture.cache.Images, identity=identity,
                decoder=(bpy.app.version_string, bpy.app.build_hash.hex()),
                native_path=ROOT / "art/cataphract/review/relaxed_idle_r109/native.py",
                image_path=ROOT / "art/cataphract/production/full_variants_20261028/image_reuse.py")
            stages("after_metadata_activation")
        item = next(x for x in json.loads((ROOT / "art/cataphract/production/full_variants_20261028/inputs.json").read_text())["actions"] if x["action"] == "lance_walk")
        stages("before_constructor")
        cap = SelectiveCapture(item, scratch, selected=CASES, prepared=prepared)
        stages("after_constructor")
        execution.verify("after-construction")
        result["source_guard_before"] = cap.verify()
        boundary = freeze_snapshot_boundary(cap, objects=bpy.data.objects, meshes=bpy.data.meshes, main_identity=identity)
        main_before = main_owners(bpy)
        images = ImageResidency(lambda: bpy.data.images, lambda: cap.images.keys, lambda: cap.s,
            materials_getter=lambda: bpy.data.materials, main_identity=identity)
        if args.image_residency == "off":
            result["image_bookend_before"] = images.begin_bookend()
        else:
            from hybrid_batch_probe import ResidencyEvidence
            residency = ResidencyEvidence(images, stages, stages, out / "images.jsonl", args.image_residency,
                max_rows=16, max_row_bytes=2**20, max_bytes=8 * 2**20)
            residency.start()
            result["image_bookend_before"] = residency.begin
        stages("before_snapshot")
        # Existing original snapshot implementation, no eager tiled geometry.
        staged.StagedNativeCapture.snapshot(cap, item["frames"][96])
        execution.verify("after-snapshot")
        result["pair_preflight"] = preflight(cap, np, bpy)
        result["observation_source_context"] = render_layer_context(cap, bpy)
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
            prepare_residency_render(cap, residency, key=key, face=args.face, label=label)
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
            if residency is not None:
                residency("after_field_read", label=label, case=key)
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
            def finish_images():
                if residency is None:
                    return images.finish_bookend()
                result["image_residency"] = residency.finish()
                if result["image_residency"]["monitor_errors"]:
                    raise RuntimeError("Final image residency stage observations failed")
                return result["image_residency"]["bookend_after"]
            clean("image_bookend_after", finish_images)
            if result.get("image_bookend_after", {}).get("preserved") is not True:
                result["complete"] = False
        try:
            pins.update(pin_sources(args.source_ref, paths=loaded_paths()))
            if pin_sources(args.source_ref, paths=[ROOT / p for p in pins]) != pins:
                raise RuntimeError("Executed source files changed")
            execution.verify("final-close")
        except BaseException as error:
            result["complete"] = False; result["cleanup_errors"].append("source_inputs: " + repr(error))
        if metadata_option is not None:
            clean("qualified_metadata", lambda: finish_metadata_option(metadata_option, out / "metadata.json", stages))
        result.update(source_files=pins, execution_inputs=execution.receipt(),
            output_bytes=written, total_seconds=time.monotonic() - began, stage_memory=stages.summary())
        stages.close(); publish(out, result)
    if not result["complete"]:
        raise RuntimeError("One-pattern response incomplete; inspect SHIELD_RESPONSE.json")
    print(json.dumps(dict(complete=True, evidence=str(out / "SHIELD_RESPONSE.json"), target_transfer_qualified=False)))
    return result


if __name__ == "__main__":
    main()
