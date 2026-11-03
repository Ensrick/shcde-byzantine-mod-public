"""Bounded native frozen-pose serialization pilot, never a renderer.

Only already-evaluated static meshes enter this transaction. Native ID.copy
preserves their storage; native libraries.write preserves shader/scene policy.
There is no modifier evaluation, graph reconstruction, UV rewrite or quality
fallback. The first caller is an asset-free two-scene API/roundtrip fixture.
"""
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path

from cycles_callback_probe import KINDS as BASE_KINDS, context_state, pointer
from frozen_shader_fields import node_fields, color_attribute_bindings, image_state

KINDS = (*BASE_KINDS, "libraries")

MAX_INPUT_BYTES = 512 * 2**20
MAX_NUMERIC_BYTES = 128 * 2**20
MAX_DIFF_BYTES = 64 * 1024
MAX_IDS = 8192
MAX_OBJECTS = 128
MAX_MATERIALS = 512
VERSION = (4, 4, 0)
BUILD = b"05377985c527"
WORK_ROOT = Path(__file__).resolve().parents[2] / "_work/cataphract-fast-export-20261102"
OBJECT_FLAGS = ("hide_render", "hide_viewport", "visible_camera", "visible_shadow",
    "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter",
    "is_shadow_catcher", "is_holdout", "pass_index", "color")
SHADER_NODES = {"BSDF_PRINCIPLED", "BSDF_DIFFUSE", "BSDF_GLOSSY", "BSDF_TRANSPARENT",
    "BSDF_REFRACTION", "EMISSION", "ADD_SHADER", "MIX_SHADER", "FRESNEL", "LAYER_WEIGHT",
    "TEX_IMAGE", "NORMAL_MAP", "BUMP", "RGB", "VALUE", "MIX_RGB", "MIX", "MATH",
    "VECT_MATH", "RGBTOBW", "SEPRGB", "SEPARATE_COLOR", "COMBINE_COLOR", "MAPPING",
    "TEX_COORD", "UVMAP", "HUE_SAT", "MAP_RANGE", "ATTRIBUTE", "CAMERA", "OBJECT_INFO",
    "REROUTE", "OUTPUT_MATERIAL", "OUTPUT_AOV", "BACKGROUND", "OUTPUT_WORLD",
    "OUTPUT_LIGHT", "LIGHT_PATH", "TEX_NOISE", "TEX_VORONOI", "TEX_GRADIENT",
    "TEX_CHECKER", "VALTORGB", "BRIGHTCONTRAST", "GAMMA", "INVERT", "VECTOR_ROTATE",
    "VECTOR_TRANSFORM", "NEW_GEOMETRY", "SEPARATE_XYZ", "COMBINE_XYZ", "TEX_ENVIRONMENT", "VERTEX_COLOR"}
COMPOSITOR_NODES = {"R_LAYERS", "OUTPUT_FILE", "COMPOSITE"}


def require(value, message):
    if not value:
        raise RuntimeError(message)


def sequencer_contract(scene):
    """Observe only the absent or empty disabled sequencer admission case."""
    editor = scene.sequence_editor
    result = dict(present=editor is not None, use_sequencer=bool(scene.render.use_sequencer))
    if editor is not None:
        name = "strips" if hasattr(editor, "strips") else "sequences"
        strips = getattr(editor, name, None)
        require(strips is not None, "Unknown frozen sequencer strip collection")
        result.update(pointer=pointer(editor), collection=name, strip_count=len(strips))
    result["admissible"] = editor is None or (not result["use_sequencer"] and result["strip_count"] == 0)
    return result


def clear_owned_sequencer(copy, source):
    """Clear a qualified independent empty copy; never mutate the source editor."""
    before, copied = sequencer_contract(source), sequencer_contract(copy)
    require(copy is not source and pointer(copy) != pointer(source), "Frozen sequencer Scene copy aliases source")
    require(before["admissible"] and copied["admissible"], "Frozen sequencer is not absent or empty and disabled")
    require(before["present"] == copied["present"], "Frozen sequencer copy presence differs")
    if before["present"]:
        require(before["pointer"] != copied["pointer"], "Frozen copied sequencer aliases source")
        copy.sequence_editor_clear()
        require(copy.sequence_editor is None, "Owned frozen sequencer did not clear")
    after = sequencer_contract(source)
    require(after == before, "Clearing owned frozen sequencer changed source")
    return dict(source_before=before, copied_before=copied, copied_after=sequencer_contract(copy),
        source_after=after, source_unchanged=True)


def canonical(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":"))


def bounded(value, limit=MAX_NUMERIC_BYTES):
    raw = canonical(value).encode("utf-8")
    require(len(raw) <= limit, "Frozen-pose numeric byte bound exceeded")
    return value


def native_version(bpy):
    require(bpy.app.background and tuple(bpy.app.version) == VERSION and bpy.app.build_hash == BUILD,
        "Frozen pose requires exact background Blender4.4.0 build05377985c527")
    return dict(version=list(VERSION), build_hash=BUILD.decode("ascii"), background=True)


def primitive(value):
    if value is None or type(value) in (str, bool, int):
        return value
    if type(value) is float:
        require(math.isfinite(value), "Nonfinite frozen RNA field")
        return value
    return [primitive(item) for item in value]


def scalars(owner):
    """Read public primitive RNA fields; this is a receipt, never a copier."""
    result = {}
    for prop in owner.bl_rna.properties:
        if (prop.identifier == "rna_type" or prop.is_readonly
                or (hasattr(owner, "use_fake_user") and prop.identifier in
                    ("name", "use_fake_user", "use_extra_user", "tag"))
                or prop.type not in ("BOOLEAN", "INT", "FLOAT", "STRING", "ENUM")):
            continue
        is_array = prop.type in ("BOOLEAN", "INT", "FLOAT") and prop.is_array
        require(not is_array or prop.array_length <= 64, "Frozen RNA array exceeds64 values")
        value = getattr(owner, prop.identifier)
        result[prop.identifier] = sorted(value) if prop.type == "ENUM" and isinstance(value, set) else primitive(value)
    return result


def _file_sha(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(2**20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _custom(owner, depth=0):
    require(depth <= 8, "Frozen custom-property nesting exceeds8")
    def value(item):
        require(not hasattr(item, "use_fake_user"), "Frozen custom property has external native ID")
        if hasattr(item, "items"):
            return {str(key): _custom_value(v, depth + 1) for key, v in item.items()}
        return _custom_value(item, depth + 1)
    return {str(key): value(item) for key, item in owner.items()}


def _custom_value(item, depth):
    require(depth <= 8 and not hasattr(item, "use_fake_user"), "Frozen custom property ID/depth refusal")
    if item is None or type(item) in (str, int, float, bool):
        return primitive(item)
    if hasattr(item, "items"):
        return {str(k): _custom_value(v, depth + 1) for k, v in item.items()}
    require(type(item) in (list, tuple) or type(item).__name__ == "IDPropertyArray",
        "Unsupported frozen custom-property storage")
    require(len(item) <= 4096, "Frozen custom-property array exceeds4096")
    return [_custom_value(v, depth + 1) for v in item]


def _id_state(bpy):
    ids = _main_ids(bpy.data)
    require(sum(map(len, ids.values())) <= MAX_IDS, "Frozen Main identity inventory exceeds8192 IDs")
    incoming = bpy.data.user_map(subset={item for rows in ids.values() for item in rows.values()})
    refs = sum(len(values) for values in incoming.values())
    require(refs <= 131072, "Frozen Main incoming-reference inventory exceeded")
    rows = {kind: {p: dict(name=item.name, users=int(item.users), fake=bool(item.use_fake_user),
        extra=bool(item.use_extra_user), uid=int(item.session_uid),
        incoming=tuple(sorted(pointer(user) for user in incoming.get(item, ()))))
        for p, item in values.items()} for kind, values in ids.items()}
    return ids, rows


def _main_ids(data):
    return {kind: {pointer(item): item for item in getattr(data, kind)} for kind in KINDS}


class _Owner:
    """Explicit static native IDs; no registration from an unexplained Main delta."""
    def __init__(self, bpy):
        self.bpy = bpy
        self.before, self.original = _id_state(bpy)
        self.context = context_state(bpy)
        self.owned = {kind: {} for kind in KINDS}
        self.image_fake = {}
        self.library_proofs = {}
        self.closed = False

    def add(self, kind, item):
        p = pointer(item)
        require(kind != "libraries" or p in self.library_proofs,
            "Frozen Library requires precise append qualification")
        require(kind in self.owned and p > 0 and p not in self.before[kind]
            and p not in self.owned[kind], "Frozen allocation aliases a protected/owned ID")
        require(any(value is item for value in getattr(self.bpy.data, kind)), "Frozen allocation is not current native RNA")
        self.owned[kind][p] = item
        if kind == "images":
            self.image_fake[p] = bool(item.use_fake_user)
        return item

    def _library_check(self, item, proof):
        require(any(value is item for value in self.bpy.data.libraries)
            and item.bl_rna.identifier == "Library" and item.session_uid == proof["uid"]
            and item.name == proof["name"] and item.library is None and item.parent is None
            and Path(item.filepath).is_absolute() and Path(item.filepath).resolve() == proof["path"]
            and item.users == 1 and item.use_extra_user and not item.use_fake_user,
            "Frozen append Library identity/path/user qualification differs")
        users = self.bpy.data.user_map()
        require(not users.get(item) and not any(getattr(value, "library", None) is item for value in users),
            "Frozen append Library has foreign or linked readers")
        live = {pointer(value): value for value in users}
        require(all(live[p] is value and getattr(value, "library", None) is None
            for kind, rows in self.owned.items() if kind != "libraries"
            for p, value in rows.items() if p in live), "Frozen appended IDs must remain local")

    def add_library(self, item, path):
        proof = dict(path=Path(path).resolve(), uid=int(item.session_uid), name=item.name)
        p = pointer(item)
        require(not self.library_proofs and p not in self.before["libraries"],
            "Exactly one new frozen append Library required")
        self._library_check(item, proof)
        self.library_proofs[p] = proof
        try: return self.add("libraries", item)
        except BaseException:
            self.library_proofs.pop(p, None)
            raise

    def preflight(self):
        require(not self.closed, "Frozen owner is closed")
        now = _main_ids(self.bpy.data)
        for kind in KINDS:
            require(set(now[kind]) == set(self.before[kind]) | set(self.owned[kind]),
                "Unknown/missing frozen Main ID: " + kind)
            require(all(now[kind].get(p) is item for p, item in self.before[kind].items()),
                "Frozen protected native identity changed: " + kind)
            require(all(now[kind].get(p) is item for p, item in self.owned[kind].items()),
                "Frozen owned native identity changed: " + kind)
        require(context_state(self.bpy) == self.context, "Frozen transaction changed original context")
        values = {item for rows in self.owned.values() for item in rows.values()}
        allowed = {pointer(item) for item in values} | {
            pointer(scene.collection) for scene in self.owned["scenes"].values()}
        incoming = self.bpy.data.user_map(subset=values)
        require(all(pointer(user) in allowed for users in incoming.values() for user in users),
            "Frozen owned ID has foreign incoming owners")
        image_ids = set(self.owned["images"])
        require(all(not item.use_fake_user or pointer(item) in image_ids for item in values),
            "Frozen owned ID has unqualified fake user")
        scene_ids = set(self.owned["scenes"])
        require(set(self.library_proofs) == set(self.owned["libraries"]), "Frozen Library proof population differs")
        for p, item in self.owned["libraries"].items():
            self._library_check(item, self.library_proofs[p])
        qualified_extra = scene_ids | set(self.library_proofs)
        require(all(not item.use_extra_user or pointer(item) in qualified_extra for item in values),
            "Frozen non-Scene ID has an unqualified extra user")
        require(all(bool(item.use_fake_user) == self.image_fake[p] and not item.use_extra_user
            for p, item in self.owned["images"].items()), "Frozen appended image ownership flags changed")
        # user_map is the native complete MAIN dependency graph. Invert only
        # explicit owned roots; the sole admitted external targets are clean
        # packed source images, borrowed immutably until exact final cleanup.
        all_users = self.bpy.data.user_map()
        require(len(all_users) <= MAX_IDS and sum(map(len, all_users.values())) <= 131072,
            "Frozen outgoing-reference graph exceeds finite bound")
        for target, users in all_users.items():
            if any(pointer(user) in allowed for user in users) and pointer(target) not in allowed:
                require(pointer(target) in self.before["images"] and target.source == "FILE"
                    and target.packed_file is not None and not target.is_dirty and target.library is None,
                    "Frozen graph retains an undeclared external native dependency: " + target.name)
        return incoming

    def close(self):
        if self.closed:
            return dict(complete=True, already_closed=True)
        incoming = self.preflight()
        # Qualified public self-reference/extra-user release from EeveeAPIFixture.
        for scene in self.owned["scenes"].values():
            tree = scene.node_tree
            layers = [n for n in tree.nodes if n.type == "R_LAYERS"] if tree else []
            require(all(n.scene is scene for n in layers), "Frozen compositor retains a foreign Scene reference")
            require(not layers or (len(layers) == 1 and tree.is_embedded_data
                and layers[0].id_data is tree and incoming.get(scene, set()) == {scene}
                and scene.users == 1), "Unknown frozen Scene self-reference state")
        for scene in self.owned["scenes"].values():
            for node in scene.node_tree.nodes if scene.node_tree else ():
                if node.type == "R_LAYERS":
                    node.scene = None
                    require(node.scene is None, "Frozen compositor Scene reference did not clear")
            owners = self.bpy.data.user_map(subset={scene}).get(scene, set())
            require(not owners, "Frozen Scene still has incoming owners after self-reference release")
            if scene.users == 1 and scene.use_extra_user:
                scene.use_extra_user = False
            require(scene.users == 0 and not scene.use_extra_user, "Frozen Scene extra-user release did not reach zero")
        # Every coordinate edge belongs to an owned copied graph. Clear only
        # those known edges AFTER complete identity/foreign-owner preflight.
        roots = [item.node_tree for kind in ("materials", "worlds", "lights")
            for item in self.owned[kind].values() if getattr(item, "node_tree", None)]
        for tree in roots:
            for node in tree.nodes:
                ob = getattr(node, "object", None)
                if ob is not None:
                    require(node.type == "TEX_COORD" and pointer(ob) in self.owned["objects"],
                        "Frozen cleanup found an unowned coordinate edge")
                    node.object = None
                    require(node.object is None, "Frozen coordinate reference did not clear")
        for image in self.owned["images"].values():
            # The exact input receipt qualifies this newly appended image's
            # original fake flag. No source/protected image flag is touched.
            if image.use_fake_user:
                image.use_fake_user = False
        removed = {kind: len(rows) for kind, rows in self.owned.items()}
        for kind in ("scenes", "objects", "collections", "meshes", "materials", "lights", "cameras", "worlds", "images", "node_groups", "actions"):
            for item in reversed(tuple(self.owned[kind].values())):
                require(item.users == 0, "Frozen ID retained users during cleanup: " + kind + "/" + item.name)
                getattr(self.bpy.data, kind).remove(item, do_unlink=False)
        library_cleanup = []
        for p, item in self.owned["libraries"].items():
            self._library_check(item, self.library_proofs[p])
            row = dict(pointer=p, session_uid=item.session_uid, filepath=item.filepath,
                before_users=item.users, before_extra=bool(item.use_extra_user), no_incoming_or_linked_readers=True)
            # rna_ID_extra_user_set -> id_us_clear_real. Never user_clear,
            # never recursive Library deletion; exact zero readback required.
            item.use_extra_user = False
            row.update(after_users=item.users, after_extra=bool(item.use_extra_user))
            require(item.users == 0 and not item.use_extra_user and not item.use_fake_user
                and not self.bpy.data.user_map(subset={item}).get(item),
                "Qualified frozen Library extra-user release did not reach zero")
            self.bpy.data.libraries.remove(item, do_unlink=False)
            row["removed"] = True
            library_cleanup.append(row)
        final, rows = _id_state(self.bpy)
        require(all(set(final[k]) == set(self.before[k]) and all(final[k][p] is item
            for p, item in self.before[k].items()) for k in KINDS), "Frozen cleanup changed original ID identities")
        require(rows == self.original, "Frozen cleanup changed protected users/fake/extra/incoming references")
        require(context_state(self.bpy) == self.context, "Frozen cleanup changed original context")
        self.owned = {kind: {} for kind in KINDS}
        self.image_fake.clear()
        self.library_proofs.clear()
        self.closed = True
        return dict(complete=True, all_main_ids_users_and_incoming_exact=True,
            original_context_exact=True, remaining_owned_ids=0, removed=removed,
            tracked_main_kinds=list(KINDS), library_cleanup=library_cleanup)


@dataclass(frozen=True)
class FrozenBinding:
    source: object
    materials: tuple
    visible_camera: bool = True


@dataclass(frozen=True)
class FrozenCase:
    key: str
    bindings: tuple


@dataclass(frozen=True)
class FrozenPoseSpec:
    scene: object
    objects: tuple
    cases: tuple
    coordinates: tuple = ()
    lights: tuple = ()
    name: str = "CAT_FrozenPose"

    def validate(self):
        require(type(self.objects) is tuple and 0 < len(self.objects) <= MAX_OBJECTS,
            "Finite explicit frozen mesh tuple required")
        require(type(self.coordinates) is tuple and len(self.coordinates) <= MAX_OBJECTS,
            "Finite explicit frozen coordinate tuple required")
        require(type(self.lights) is tuple and 0 < len(self.lights) <= 8,
            "Finite explicit frozen light tuple required")
        require(type(self.cases) is tuple and 1 <= len(self.cases) <= 2,
            "One or two explicit frozen cases required")
        ids = [pointer(ob) for ob in (*self.objects, *self.coordinates, *self.lights)]
        require(len(ids) == len(set(ids)) and all(p > 0 for p in ids), "Aliased/dead frozen dependency IDs")
        require(self.scene.camera is not None and self.scene.world is not None,
            "Explicit native camera/world required")
        keys = []
        covered = set()
        sources = {pointer(ob): ob for ob in self.objects}
        for case in self.cases:
            require(isinstance(case, FrozenCase) and type(case.key) is str and 0 < len(case.key) <= 96,
                "Bounded frozen case key required")
            require(type(case.bindings) is tuple and 0 < len(case.bindings) <= MAX_OBJECTS,
                "Explicit bounded frozen bindings required")
            present = set()
            for binding in case.bindings:
                require(isinstance(binding, FrozenBinding) and sources.get(pointer(binding.source)) is binding.source,
                    "Frozen binding references an undeclared source")
                require(pointer(binding.source) not in present and type(binding.visible_camera) is bool,
                    "Duplicate frozen binding or nonboolean primary visibility")
                require(type(binding.materials) is tuple and len(binding.materials) == len(binding.source.material_slots),
                    "Frozen effective material slot count differs")
                present.add(pointer(binding.source))
            keys.append(case.key)
            covered.update(present)
        require(len(keys) == len(set(keys)) and covered == set(sources), "Frozen cases duplicate keys or omit meshes")
        require(type(self.name) is str and 0 < len(self.name) <= 80, "Bounded owned frozen name required")
        return self


def _static_object(ob, kind):
    require(ob.type == kind and ob.parent is None and ob.animation_data is None
        and not ob.constraints and not ob.modifiers and not ob.particle_systems
        and ob.instance_type == "NONE" and ob.instance_collection is None
        and not ob.rigid_body and not ob.rigid_body_constraint and not ob.soft_body,
        "Frozen input is not an unparented evaluated static " + kind + ": " + ob.name)
    require(ob.library is None and getattr(ob.field, "type", "NONE") == "NONE",
        "Frozen object has library/force-field dependency")
    require(ob.light_linking.receiver_collection is None and ob.light_linking.blocker_collection is None,
        "Frozen pilot requires original unlinked single-context lights/objects")
    if ob.data is not None:
        require(ob.data.animation_data is None and ob.data.library is None,
            "Frozen object data has animation/library dependency")
    if kind == "MESH":
        require(ob.data.shape_keys is None, "Frozen mesh still has shape-key dependency")
    if kind == "CAMERA":
        require(ob.data.dof.focus_object is None and not ob.data.background_images,
            "Frozen camera has external focus/background-image dependency")
    _custom(ob)
    if ob.data is not None:
        _custom(ob.data)


def _graph(tree, coordinates, *, compositor=False):
    if tree is None:
        return
    require(tree.is_embedded_data and tree.animation_data is None and len(tree.nodes) <= 400
        and len(tree.links) <= 1200, "Frozen graph is not bounded static embedded native data")
    require(not len(tree.interface.items_tree), "Frozen pilot does not support graph interfaces")
    _custom(tree)
    for node in tree.nodes:
        require(node.type in (COMPOSITOR_NODES if compositor else SHADER_NODES),
            "Unsupported frozen node: " + node.bl_idname)
        require(getattr(node, "node_tree", None) is None, "Nested frozen shader graphs are not qualified")
        ob = getattr(node, "object", None)
        require(ob is None or (node.type == "TEX_COORD" and pointer(ob) in coordinates),
            "Undeclared frozen shader object coordinate")
        require(not (node.type in ("TEX_COORD", "UVMAP") and getattr(node, "from_instancer", False)),
            "Frozen shader depends on instancer coordinates")
        require(not (node.type == "OBJECT_INFO" and node.outputs["Random"].is_linked),
            "Frozen shader depends on object identity random")
        image = getattr(node, "image", None)
        if image is not None:
            require(image.source == "FILE" and image.packed_file is not None and len(image.packed_files) == 1
                and image.library is None and not image.is_dirty and not image.is_multiview and not image.is_stereo_3d,
                "Frozen image is not a static clean single packed FILE")
        _custom(node)
        for socket in (*node.inputs, *node.outputs):
            _custom(socket)
            require(not hasattr(getattr(socket, "default_value", None), "use_fake_user"),
                "Frozen shader socket has native ID default")
        for prop in node.bl_rna.properties:
            if prop.type != "POINTER" or prop.identifier == "rna_type":
                continue
            value = getattr(node, prop.identifier)
            if hasattr(value, "use_fake_user"):
                allowed = ((prop.identifier == "id_data" and value is tree)
                    or (prop.identifier == "image" and value is image)
                    or (prop.identifier == "object" and value is ob)
                    or (compositor and node.type == "R_LAYERS" and prop.identifier == "scene"))
                require(allowed, "Unknown frozen node ID dependency: " + prop.identifier)


def _mesh(mesh, np):
    from variant_field_probe import mesh_receipt
    result = mesh_receipt(mesh, np)
    result["uv_bindings"] = dict(active_index=mesh.uv_layers.active_index,
        active_render=[u.name for u in mesh.uv_layers if u.active_render],
        active_clone=[u.name for u in mesh.uv_layers if u.active_clone])
    result["color_bindings"] = color_attribute_bindings(mesh)
    return result


def _field_bytes(value):
    if isinstance(value, dict):
        if set(("count", "width", "dtype")) <= value.keys():
            require(value["dtype"] in ("float32", "int32", "bool"), "Unknown frozen numeric field storage")
            return value["count"] * value["width"] * (1 if value["dtype"] == "bool" else 4)
        return sum(_field_bytes(item) for item in value.values())
    if isinstance(value, (tuple, list)):
        return sum(_field_bytes(item) for item in value)
    return 0


def _normal(value, aliases):
    """Convert existing material receipts' pointer fields to explicit semantics."""
    if isinstance(value, dict):
        return {key: (_normal(item, aliases) if key not in ("pointer", "coordinate_object")
            else aliases.get(item, item)) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_normal(item, aliases) for item in value]
    return value


def _tree(tree, aliases):
    from variant_materials import tree_state
    if tree is None:
        return None
    return dict(graph=_normal(tree_state(tree), aliases),
        node_settings={node.name: scalars(node) for node in tree.nodes},
        node_storage={node.name: node_fields(node, tree=tree) for node in tree.nodes},
        custom=_custom(tree), node_custom={node.name: _custom(node) for node in tree.nodes})


def _object_state(ob, np):
    return dict(type=ob.type, matrix=primitive(ob.matrix_world), matrix_basis=primitive(ob.matrix_basis),
        location=primitive(ob.location), rotation_mode=ob.rotation_mode,
        rotation_euler=primitive(ob.rotation_euler), rotation_quaternion=primitive(ob.rotation_quaternion),
        rotation_axis_angle=primitive(ob.rotation_axis_angle), scale=primitive(ob.scale),
        flags={name: primitive(getattr(ob, name)) for name in OBJECT_FLAGS},
        cycles=scalars(ob.cycles), custom=_custom(ob))


def _policy(scene):
    view = scene.view_layers[0]
    return dict(scene=scalars(scene), render=scalars(scene.render), image=scalars(scene.render.image_settings),
        cycles=scalars(scene.cycles), view=scalars(view), view_cycles=scalars(view.cycles),
        view_settings=scalars(scene.view_settings), display_settings=scalars(scene.display_settings),
        sequencer_colorspace=scalars(scene.sequencer_colorspace_settings),
        aovs=[dict(name=a.name, type=a.type) for a in view.aovs])


class FrozenPoseBuilder:
    """Copy only declared static dependencies, retaining native scene policy."""
    def __init__(self, bpy, np, spec):
        self.bpy, self.np, self.spec = bpy, np, spec.validate()
        self.native = native_version(bpy)
        self.owner = _Owner(bpy)
        self.scene = None
        self.objects, self.coordinates, self.materials, self.names = {}, {}, {}, {}
        self.cases = {}
        self.canonicalization = []
        self.built = False
        self.active_case = None

    def _own(self, kind, item, semantic):
        self.owner.add(kind, item)
        item.use_fake_user = False
        item.name = self.spec.name + "_" + semantic
        self.names[semantic] = item.name
        return item

    def _material(self, source):
        if source is None:
            return None
        p = pointer(source)
        if p in self.materials:
            return self.materials[p]
        require(len(self.materials) < MAX_MATERIALS and source.animation_data is None
            and source.use_nodes and source.node_tree is not None,
            "Frozen material capacity/animation refusal")
        _custom(source)
        _graph(source.node_tree, {pointer(o) for o in self.spec.coordinates})
        semantic = "material_" + str(len(self.materials))
        copy = self._own("materials", source.copy(), semantic)
        require(copy.node_tree is not source.node_tree and (copy.node_tree is None or not
            {pointer(n) for n in copy.node_tree.nodes} & {pointer(n) for n in source.node_tree.nodes}),
            "Frozen material copy aliases protected graph")
        before = _tree(source.node_tree, {pointer(o): "coord_" + str(i) for i, o in enumerate(self.spec.coordinates)})
        for node in copy.node_tree.nodes if copy.node_tree else ():
            if node.type == "TEX_COORD" and node.object is not None:
                node.object = self.coordinates[pointer(node.object)]
        after = _tree(copy.node_tree, {pointer(o): "coord_" + str(i) for i, o in enumerate(self.coordinates.values())})
        require(before == after, "Native material copy/remap changed original shader fields")
        self.materials[p] = copy
        return copy

    def build(self):
        require(not self.built and self.scene is None, "Frozen builder cannot rebuild")
        s = self.spec.scene
        require(s.library is None and s.animation_data is None and sequencer_contract(s)["admissible"] and len(s.view_layers) == 1,
            "Frozen Scene has unsupported library/animation/sequencer/layers")
        require(s.render.engine == "CYCLES" and s.cycles.samples == 64
            and not s.cycles.use_adaptive_sampling and not s.cycles.use_denoising
            and not s.cycles.use_animated_seed and not s.render.use_motion_blur
            and not s.render.use_multiview and s.render.resolution_percentage == 100,
            "Frozen pilot requires unchanged fixed64 Cycles, no motion blur/multiview/adaptive/denoise")
        require(s.camera.data.type == "ORTHO", "Frozen pilot requires the original orthographic camera")
        require(s.use_nodes and s.node_tree is not None, "Original native compositor required")
        _custom(s)
        _graph(s.node_tree, set(), compositor=True)
        layers = [n for n in s.node_tree.nodes if n.type == "R_LAYERS"]
        require(len(layers) == 1 and layers[0].scene is s and layers[0].layer == s.view_layers[0].name,
            "Frozen source compositor is not bound to its own single view layer")
        for ob in self.spec.objects:
            _static_object(ob, "MESH")
        for ob in self.spec.coordinates:
            _static_object(ob, "EMPTY")
        for ob in self.spec.lights:
            _static_object(ob, "LIGHT")
        _static_object(s.camera, "CAMERA")
        expected_policy = _policy(s)
        self.scene = self.owner.add("scenes", s.copy())
        self.scene.use_fake_user = False
        self.scene.name = self.spec.name
        self.names["scene"] = self.scene.name
        require(self.scene is not s and self.scene.collection is not s.collection
            and self.scene.node_tree is not s.node_tree and self.scene.node_tree.is_embedded_data,
            "Native Scene.copy aliases protected master collection or compositor")
        require(not {pointer(n) for n in self.scene.node_tree.nodes} & {pointer(n) for n in s.node_tree.nodes},
            "Native Scene.copy aliases protected compositor nodes")
        self.sequencer_canonicalization = clear_owned_sequencer(self.scene, s)
        # Never descend into or mutate a shared source child collection.
        require(all(pointer(c) in self.owner.before["collections"] for c in self.scene.collection.children),
            "Native Scene.copy produced unqualified new child collections")
        for child in tuple(self.scene.collection.children):
            self.scene.collection.children.unlink(child)
        for ob in tuple(self.scene.collection.objects):
            require(pointer(ob) in self.owner.before["objects"], "Native Scene.copy produced an unqualified Object")
            self.scene.collection.objects.unlink(ob)
        require(not self.scene.objects, "Owned frozen Scene did not become isolated")
        for node in self.scene.node_tree.nodes:
            if node.type == "R_LAYERS":
                node.scene = self.scene
                node.layer = self.scene.view_layers[0].name
        for i, source in enumerate(self.spec.coordinates):
            ob = self._own("objects", source.copy(), "coord_" + str(i))
            self.scene.collection.objects.link(ob)
            require(_object_state(ob, self.np) == _object_state(source, self.np),
                "Native coordinate copy changed captured frame")
            self.coordinates[pointer(source)] = ob
        choices = {}
        for case in self.spec.cases:
            for binding in case.bindings:
                choices.setdefault(pointer(binding.source), binding.materials)
        for i, source in enumerate(self.spec.objects):
            ob = self._own("objects", source.copy(), "mesh_object_" + str(i))
            mesh = self._own("meshes", source.data.copy(), "mesh_data_" + str(i))
            ob.data = mesh
            self.scene.collection.objects.link(ob)
            require(_mesh(mesh, self.np) == _mesh(source.data, self.np)
                and _object_state(ob, self.np) == _object_state(source, self.np),
                "Native frozen mesh/Object copy changed captured fields")
            canonical = choices[pointer(source)]
            for index, material in enumerate(canonical):
                data_material = mesh.materials[index]
                slot = ob.material_slots[index]
                old_link, effective = slot.link, slot.material
                try:
                    slot.link = "OBJECT"
                    hidden = slot.material
                finally:
                    slot.link = old_link
                require(slot.link == old_link and slot.material is effective,
                    "Owned dormant-slot observation did not restore effective state")
                self.canonicalization.append(dict(object=ob.name, slot=index, original_link=old_link,
                    original_data_material=data_material.name if data_material else None,
                    original_effective_material=effective.name if effective else None,
                    original_hidden_object_material=hidden.name if hidden else None,
                    canonical_effective_material=material.name if material else None,
                    scope="Owned copy only; dormant OBJECT and unused DATA pointers replaced; polygon indices retained"))
                copied = self._material(material)
                slot.link = "OBJECT"
                slot.material = copied
                mesh.materials[index] = copied
                slot.link = "DATA"
                require(slot.material is copied and mesh.materials[index] is copied,
                    "Frozen owned material canonicalization did not read back")
            require(_mesh(mesh, self.np) == _mesh(source.data, self.np),
                "Frozen material binding changed native mesh/UV/normal fields")
            self.objects[pointer(source)] = ob
        for i, source in enumerate(self.spec.lights):
            ob = self._own("objects", source.copy(), "light_object_" + str(i))
            ob.data = self._own("lights", source.data.copy(), "light_data_" + str(i))
            _graph(ob.data.node_tree, set())
            self.scene.collection.objects.link(ob)
            require(_object_state(ob, self.np) == _object_state(source, self.np)
                and _data_state(ob.data) == _data_state(source.data),
                "Native light copy changed source transform/settings/graph")
            _independent_tree(ob.data.node_tree, source.data.node_tree)
        camera = self._own("objects", s.camera.copy(), "camera_object")
        camera.data = self._own("cameras", s.camera.data.copy(), "camera_data")
        self.scene.collection.objects.link(camera)
        self.scene.camera = camera
        require(_object_state(camera, self.np) == _object_state(s.camera, self.np)
            and _data_state(camera.data) == _data_state(s.camera.data),
            "Native camera copy changed source transform/settings")
        require(s.world.animation_data is None and s.world.library is None,
            "Frozen world has animation/library dependency")
        _custom(s.world)
        self.scene.world = self._own("worlds", s.world.copy(), "world")
        _graph(self.scene.world.node_tree, set())
        require(_data_state(self.scene.world) == _data_state(s.world),
            "Native world copy changed source settings/graph")
        _independent_tree(self.scene.world.node_tree, s.world.node_tree)
        require(_policy(self.scene) == expected_policy, "Native Scene.copy changed original render/AOV policy")
        for case in self.spec.cases:
            self.cases[case.key] = tuple(dict(object=self.objects[pointer(binding.source)].name,
                materials=[self._material(m).name if m else None for m in binding.materials],
                visible_camera=binding.visible_camera) for binding in case.bindings)
        self.built = True
        self.activate(self.spec.cases[0].key)
        self.owner.preflight()
        return dict(complete=True, native=self.native, independent_scene_master_and_compositor=True,
            canonicalization=self.canonicalization, sequencer_canonicalization=self.sequencer_canonicalization,
            cases=self.cases)

    def activate(self, key):
        require(self.built and key in self.cases, "Unknown/unbuilt frozen case")
        self.owner.preflight()
        bindings = {row["object"]: row for row in self.cases[key]}
        materials = {m.name: m for m in self.materials.values()}
        for ob in self.objects.values():
            row = bindings.get(ob.name)
            ob.hide_render = row is None
            ob.visible_camera = row is not None and row["visible_camera"]
            if row is not None:
                for slot, name in zip(ob.material_slots, row["materials"]):
                    slot.link = "OBJECT"
                    slot.material = materials[name] if name is not None else None
        with self.bpy.context.temp_override(scene=self.scene, view_layer=self.scene.view_layers[0]):
            self.bpy.context.view_layer.update()
        self.active_case = key
        return key

    def write(self, path):
        require(self.built, "Frozen builder is not complete")
        path = Path(path).resolve()
        require(path.suffix.lower() == ".blend" and not path.exists() and path.is_relative_to(WORK_ROOT.resolve()),
            "New absolute owned-work .blend path required")
        self.owner.preflight()
        saved = self.active_case
        # Every finite case must establish its owned slot bindings before any
        # case witness is retained, including geometry hidden by the first case.
        for key in self.cases:
            self.activate(key)
        self.activate(saved)
        case_fields = {}
        for key in self.cases:
            self.activate(key)
            case_fields[key] = scene_fields(self.bpy, self.np, self.scene)
        self.activate(saved)
        fields = scene_fields(self.bpy, self.np, self.scene)
        require(fields == case_fields[saved], "Frozen saved-case fields depend on activation history")
        all_images = {name: row for state in case_fields.values() for name, row in state["images"].items()}
        image_bytes = sum(row["bytes"] for row in all_images.values())
        estimated = (32 * 2**20 + 4 * _field_bytes(fields["objects"]) + image_bytes
            + len(self.materials) * 65536 + len(self.scene.objects) * 32768)
        require(estimated <= MAX_INPUT_BYTES, "Conservative frozen input allocation exceeds512MiB")
        # Every image is packed; preserving its literal path also avoids
        # changing existing interpretation metadata during the roundtrip.
        self.bpy.data.libraries.write(str(path), {self.scene, *self.materials.values()},
            fake_user=False, compress=True, path_remap="NONE")
        require(path.is_file() and 0 < path.stat().st_size <= MAX_INPUT_BYTES, "Frozen native input exceeds512MiB or is absent")
        receipt = dict(schema="cat-frozen-pose-input/1", native=self.native, scene_name=self.scene.name,
            file=dict(bytes=path.stat().st_size, sha256=_file_sha(path)),
            fields=fields, case_fields=case_fields, active_case=saved, cases=self.cases,
            material_names=sorted(m.name for m in self.materials.values()),
            conservative_input_bytes=estimated, canonicalization=self.canonicalization,
            quality_equivalence_verified=False, complete_bank=False, installed=False)
        return bounded(receipt)

    def close(self):
        return self.owner.close()


def scene_fields(bpy, np, scene):
    """Semantic, pointer-independent roundtrip witness for the closed pilot graph."""
    sequencer = sequencer_contract(scene)
    require(not sequencer["present"], "Owned frozen scene retained a sequencer")
    aliases = {pointer(ob): ob.name for ob in scene.objects}
    materials = {pointer(slot.material): slot.material for ob in scene.objects
        for slot in ob.material_slots if slot.material}
    materials.update({pointer(m): m for ob in scene.objects if ob.type == "MESH" for m in ob.data.materials if m})
    roots = [m.node_tree for m in materials.values()] + [scene.world.node_tree]
    roots += [ob.data.node_tree for ob in scene.objects if ob.type == "LIGHT"]
    images = {}
    for tree in roots:
        for node in tree.nodes if tree else ():
            image = getattr(node, "image", None)
            if image is not None:
                aliases[pointer(image)] = image.name
                images[image.name] = image_state(image)
    objects = {}
    for ob in sorted(scene.objects, key=lambda item: item.name):
        row = _object_state(ob, np)
        row["data"] = ob.data.name if ob.data else None
        row["slots"] = [(slot.link, slot.material.name if slot.material else None) for slot in ob.material_slots]
        if ob.type == "MESH":
            row["mesh"] = _mesh(ob.data, np)
            row["data_materials"] = [m.name if m else None for m in ob.data.materials]
            row["mesh_custom"] = _custom(ob.data)
        elif ob.data is not None:
            row["data_policy"] = scalars(ob.data)
            if hasattr(ob.data, "cycles"):
                row["data_cycles"] = scalars(ob.data.cycles)
            if ob.type == "CAMERA":
                row["dof"] = scalars(ob.data.dof)
            if getattr(ob.data, "node_tree", None):
                row["tree"] = _tree(ob.data.node_tree, aliases)
        objects[ob.name] = row
    from variant_materials import material_state
    compositor = []
    for node in scene.node_tree.nodes:
        row = dict(name=node.name, type=node.type, settings=scalars(node))
        if node.type == "R_LAYERS":
            require(node.scene is scene and node.layer == scene.view_layers[0].name,
                "Frozen compositor is not self-bound")
            row["scene"] = "self"
        if node.type == "OUTPUT_FILE":
            row["format"] = scalars(node.format)
            row["slots"] = [scalars(slot) for slot in node.file_slots]
        compositor.append(row)
    result = dict(policy=_policy(scene), sequencer=sequencer, objects=objects,
        camera=scene.camera.name, world=_data_state(scene.world, aliases),
        materials={m.name: dict(original_recipe=_normal(material_state(m), aliases),
            settings=scalars(m), cycles=scalars(m.cycles), custom=_custom(m),
            full_tree=_tree(m.node_tree, aliases)) for m in materials.values()}, images=images,
        compositor=dict(nodes=compositor, links=sorted((l.from_node.name, l.from_socket.identifier,
            l.to_node.name, l.to_socket.identifier) for l in scene.node_tree.links)))
    return bounded(json.loads(canonical(result)))


def _data_state(data, aliases=None):
    result = dict(settings=scalars(data),
        tree=_tree(getattr(data, "node_tree", None), aliases or {}))
    for name in ("cycles", "cycles_visibility", "mist_settings", "dof", "stereo"):
        if hasattr(data, name):
            result[name] = scalars(getattr(data, name))
    # Cycles PointerProperty getters can materialize their empty ID-property
    # groups. Capture raw storage after those reads, so this ONE receipt is
    # coherent; every property remains subject to unchanged exact equality.
    result["custom"] = _custom(data)
    return result


def _independent_tree(copy, source):
    require((copy is None and source is None) or (copy is not source and copy.is_embedded_data
        and not {pointer(n) for n in copy.nodes} & {pointer(n) for n in source.nodes}),
        "Native data copy aliases protected embedded graph")


def source_difference(before, after):
    """Bounded primitive evidence only; never suppress a differing field."""
    rows = []; count = 0; used = 0
    missing = object()
    def atom(value):
        if value is missing: return None
        raw = json.dumps(value, sort_keys=True, allow_nan=False).encode("utf-8")
        if len(raw) <= 2048: return json.loads(raw)
        return dict(value_type=type(value).__name__, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
    def record(path, left, right):
        nonlocal count, used
        count += 1
        row = dict(path=list(path), before_exists=left is not missing, after_exists=right is not missing,
            before=atom(left), after=atom(right))
        size = len(json.dumps(row, allow_nan=False).encode("utf-8"))
        if len(rows) < 128 and used + size <= MAX_DIFF_BYTES - 2048:
            rows.append(row); used += size
    def walk(left, right, path=()):
        if type(left) is not type(right): record(path, left, right)
        elif isinstance(left, dict):
            for key in sorted(set(left) | set(right)):
                a, b = left.get(key, missing), right.get(key, missing)
                if a is missing or b is missing: record((*path, key), a, b)
                else: walk(a, b, (*path, key))
        elif isinstance(left, list):
            for i in range(max(len(left), len(right))):
                a = left[i] if i < len(left) else missing
                b = right[i] if i < len(right) else missing
                if a is missing or b is missing: record((*path, i), a, b)
                else: walk(a, b, (*path, i))
        elif left != right: record(path, left, right)
    walk(before, after)
    result = dict(difference_count=count, records=rows, truncated=len(rows) != count,
        maximum_bytes=MAX_DIFF_BYTES, maximum_records=128)
    require(len(json.dumps(result, allow_nan=False).encode("utf-8")) <= MAX_DIFF_BYTES,
        "Bounded source difference overflow")
    return result


class FrozenPoseLoader:
    """Load only a source-bound native Scene; no editable actor/bootstrap imports."""
    def __init__(self, bpy, np, path, expected):
        self.bpy, self.np, self.path, self.expected = bpy, np, Path(path).resolve(), bounded(expected)
        self.native = native_version(bpy)
        require(expected["schema"] == "cat-frozen-pose-input/1" and expected["native"] == self.native,
            "Frozen input schema/native decoder differs")
        require(self.path.is_file() and self.path.stat().st_size == expected["file"]["bytes"]
            and 0 < self.path.stat().st_size <= MAX_INPUT_BYTES
            and _file_sha(self.path) == expected["file"]["sha256"],
            "Frozen input size/source hash differs")
        self.owner = _Owner(bpy)
        self.scene = None
        self.active_case = expected["active_case"]
        self.materials = {}
        self.image_metadata_restoration = []

    def _restore_images(self, images):
        """Restore append-rebased metadata on declared new images, never pixels."""
        if not images:
            return []
        require(len(images) <= MAX_MATERIALS, "Frozen image metadata population exceeds bound")
        wanted = {}
        for state in self.expected["case_fields"].values():
            for name, row in state["images"].items():
                require(name not in wanted or wanted[name] == row, "Frozen image metadata differs across cases")
                wanted[name] = row
        require({image.name for image in images.values()} == set(wanted), "Frozen appended image names differ")
        allowed = {p for kind in ("materials", "worlds", "lights") for p in self.owner.owned[kind]}
        incoming = self.bpy.data.user_map(subset=set(images.values()))
        for p, image in images.items():
            require(p == pointer(image) and p not in self.owner.before["images"]
                and p not in self.owner.owned["images"] and image.library is None and not image.use_extra_user
                and any(value is image for value in self.bpy.data.images)
                and all(pointer(user) in allowed for user in incoming.get(image, ())),
                "Frozen metadata restoration requires exact new local owned-root images")
        records, primary = [], None
        try:
            # All payloads/interpretation fields are checked before ANY setter.
            for image in images.values():
                before, target = image_state(image), wanted[image.name]
                require(set(before) == set(target) and type(target["fake"]) is bool
                    and type(target["filepath"]) is str and all(before[key] == target[key]
                        for key in before if key not in ("fake", "filepath")),
                    "Frozen appended image payload or interpretation differs")
                records.append(dict(name=image.name, pointer=pointer(image), session_uid=int(image.session_uid),
                    before=before, before_users=int(image.users), changed=before != target))
            for image, row in zip(images.values(), records):
                target = wanted[image.name]
                if image.filepath != target["filepath"]: image.filepath_raw = target["filepath"]
                if bool(image.use_fake_user) != target["fake"]: image.use_fake_user = target["fake"]
                row.update(after=image_state(image), after_users=int(image.users))
                require(row["after"] == target and row["after_users"] == row["before_users"]
                    + int(target["fake"]) - int(row["before"]["fake"]),
                    "Frozen owned image metadata restoration did not read back exactly")
        except BaseException as error:
            primary = error
            try: error.diagnostic = bounded(dict(stage="frozen_image_metadata", images=records), MAX_DIFF_BYTES)
            except BaseException:
                error.diagnostic = dict(stage="frozen_image_metadata", observed_images=len(records),
                    detail="Image metadata witness exceeds bounded diagnostic")
        admissions = []
        for image in images.values():
            # These IDs were explicitly qualified above, including on a failed
            # metadata setter. Capture their ACTUAL current fake flag for close.
            try: self.owner.add("images", image)
            except BaseException as error: admissions.append(error)
        if admissions:
            raise BaseExceptionGroup("Frozen image restoration and ownership registration failed",
                ([primary] if primary is not None else []) + admissions)
        if primary is not None:
            raise primary
        return bounded(records)

    def load(self):
        require(self.scene is None, "Frozen loader cannot reload")
        with self.bpy.data.libraries.load(str(self.path), link=False) as (available, target):
            require(available.scenes == [self.expected["scene_name"]], "Frozen library Scene inventory differs")
            require(set(available.materials) == set(self.expected["material_names"]),
                "Frozen library material inventory differs")
            target.scenes = [self.expected["scene_name"]]
            target.materials = list(self.expected["material_names"])
        self.scene = self.owner.add("scenes", target.scenes[0])
        require(not self.scene.collection.children, "Frozen library contains unexpected child collections")
        materials, images = {pointer(m): m for m in target.materials}, {}
        for ob in self.scene.objects:
            self.owner.add("objects", ob)
            kind = {"MESH": "meshes", "LIGHT": "lights", "CAMERA": "cameras", "EMPTY": None}.get(ob.type, "unsupported")
            require(kind != "unsupported", "Frozen library contains unsupported object type")
            if kind is not None:
                self.owner.add(kind, ob.data)
            if ob.type == "MESH":
                for m in (*ob.data.materials, *(slot.material for slot in ob.material_slots)):
                    if m is not None:
                        materials[pointer(m)] = m
        for m in materials.values():
            self.owner.add("materials", m)
            require(m.name not in self.materials, "Frozen material names alias")
            self.materials[m.name] = m
        self.owner.add("worlds", self.scene.world)
        roots = [m.node_tree for m in materials.values()] + [self.scene.world.node_tree]
        roots += [ob.data.node_tree for ob in self.scene.objects if ob.type == "LIGHT"]
        for tree in roots:
            for node in tree.nodes if tree else ():
                image = getattr(node, "image", None)
                if image is not None:
                    images[pointer(image)] = image
        self.image_metadata_restoration = self._restore_images(images)
        libraries = tuple(self.bpy.data.libraries)
        require(all(any(current is original for current in libraries)
            for original in self.owner.before["libraries"].values()), "Frozen append replaced an original Library")
        new_libraries = [item for item in libraries if pointer(item) not in self.owner.before["libraries"]]
        require(len(new_libraries) == 1, "Exactly one new native frozen append Library required")
        self.owner.add_library(new_libraries[0], self.path)
        with self.bpy.context.temp_override(scene=self.scene, view_layer=self.scene.view_layers[0]):
            self.bpy.context.view_layer.update()
        self.verify()
        return self.scene

    def verify(self):
        require(self.scene is not None, "Frozen loader has no native Scene")
        self.owner.preflight()
        expected = self.expected["case_fields"][self.active_case]
        actual = scene_fields(self.bpy, self.np, self.scene)
        if actual != expected:
            error = RuntimeError("Native frozen-pose roundtrip changed exact fields")
            error.diagnostic = dict(stage="frozen_native_roundtrip", case=self.active_case,
                difference=source_difference(expected, actual))
            error.witness = json.loads(canonical(dict(expected=expected, actual=actual)))
            raise error
        result = dict(complete=True, native_fields_exact=True, closed_native_dependencies=True,
            source_hash_exact=True, quality_equivalence_verified=False)
        restoration = getattr(self, "image_metadata_restoration", ())
        if any(row["changed"] for row in restoration):
            result["image_metadata_restoration"] = restoration
        return result

    def activate(self, key):
        require(self.scene is not None and key in self.expected["cases"], "Unknown/unloaded frozen case")
        self.owner.preflight()
        bindings = {row["object"]: row for row in self.expected["cases"][key]}
        for ob in self.scene.objects:
            if ob.type != "MESH":
                continue
            row = bindings.get(ob.name)
            ob.hide_render = row is None
            ob.visible_camera = row is not None and row["visible_camera"]
            if row is not None:
                for slot, name in zip(ob.material_slots, row["materials"]):
                    slot.link = "OBJECT"
                    slot.material = self.materials[name] if name is not None else None
        with self.bpy.context.temp_override(scene=self.scene, view_layer=self.scene.view_layers[0]):
            self.bpy.context.view_layer.update()
        self.active_case = key
        return key

    def close(self):
        return self.owner.close()
