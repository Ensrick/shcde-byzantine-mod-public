"""One canonical native pose and immutable case bindings; no case activation.

The old finite frozen-pose implementation owns native copying, append, metadata
restoration and cleanup. This opt-in catalogue adds a union-root witness rather
than repeating geometry/material/image witnesses for every cosmetic case.
Importing this module does not import Blender or load source assets.
"""
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path

import frozen_pose as native

SCHEMA = "cat-frozen-catalogue-input/1"
MAX_OBJECTS = 256
MAX_CASES = 78  # 74 color cases plus four original whole-assembly shadow definitions.
MAX_MATERIALS = native.MAX_MATERIALS
CATALOGUE_CASE = "__canonical_catalogue__"


def digest(value):
    return hashlib.sha256(native.canonical(value).encode("utf-8")).hexdigest()


def seal(value):
    """Return an owned, bounded JSON value with a digest of every manifest field."""
    result = json.loads(native.canonical(value))
    native.require("catalogue_sha256" not in result, "Catalogue already sealed")
    result["catalogue_sha256"] = digest(result)
    return native.bounded(result)


def validate_manifest(value):
    """Validate the sealed plain-data contract without touching native RNA."""
    value = native.bounded(json.loads(native.canonical(value)))
    required = {"schema", "native", "scene_name", "file", "fields", "cases", "object_aliases",
        "material_names", "conservative_input_bytes", "catalogue_sha256",
        "quality_equivalence_verified", "complete_bank", "installed"}
    native.require(type(value) is dict and set(value) == required and value["schema"] == SCHEMA,
        "Exact catalogue schema required")
    recorded = value.pop("catalogue_sha256")
    native.require(type(recorded) is str and len(recorded) == 64 and digest(value) == recorded,
        "Catalogue manifest seal differs")
    value["catalogue_sha256"] = recorded
    native.require(all(value[key] is False for key in
        ("quality_equivalence_verified", "complete_bank", "installed")),
        "A finite catalogue is not a quality/export/installation certificate")
    fields, aliases, cases = value["fields"], value["object_aliases"], value["cases"]
    native.require(type(fields) is dict and type(aliases) is dict and 0 < len(aliases) <= MAX_OBJECTS
        and all(type(k) is str and k and type(v) is str and v for k, v in aliases.items())
        and len(set(aliases.values())) == len(aliases), "Unique bounded source/object aliases required")
    names = value["material_names"]
    native.require(type(names) is list and 0 < len(names) <= MAX_MATERIALS
        and all(type(k) is str and k for k in names) and names == sorted(set(names))
        and set(names) == set(fields["materials"]), "Exact union material-root inventory required")
    mesh_objects = {key for key, row in fields["objects"].items() if row["type"] == "MESH"}
    native.require(set(aliases.values()) == mesh_objects and all(
        row["flags"]["hide_render"] is True and row["flags"]["visible_camera"] is False
        and all(slot[0] == "DATA" for slot in row["slots"])
        for key, row in fields["objects"].items() if key in mesh_objects),
        "Canonical prototypes must stay hidden with fixed DATA material bindings")
    native.require(type(cases) is dict and 0 < len(cases) <= MAX_CASES,
        "Bounded explicit catalogue cases required")
    covered = set()
    for key, rows in cases.items():
        native.require(type(key) is str and 0 < len(key) <= 96 and type(rows) is list
            and 0 < len(rows) <= MAX_OBJECTS, "Bounded explicit case binding rows required")
        seen = set()
        for row in rows:
            native.require(type(row) is dict and set(row) == {"object", "materials", "visible_camera"}
                and type(row["object"]) is str and row["object"] in mesh_objects
                and row["object"] not in seen and type(row["visible_camera"]) is bool,
                "Case contains an unknown/repeated object or visibility value")
            materials = row["materials"]
            native.require(type(materials) is list
                and len(materials) == len(fields["objects"][row["object"]]["slots"])
                and all(m is None or type(m) is str and m in names for m in materials),
                "Case material slots differ from declared union roots")
            seen.add(row["object"])
        covered.update(seen)
    native.require(covered == mesh_objects, "Catalogue cases omit declared prototype geometry")
    file = value["file"]
    native.require(type(file) is dict and set(file) == {"bytes", "sha256"}
        and type(file["bytes"]) is int and 0 < file["bytes"] <= native.MAX_INPUT_BYTES
        and type(file["sha256"]) is str and len(file["sha256"]) == 64
        and all(c in "0123456789abcdef" for c in file["sha256"]), "Bounded native file pin required")
    native.require(type(value["conservative_input_bytes"]) is int
        and 0 < value["conservative_input_bytes"] <= native.MAX_INPUT_BYTES,
        "Bounded conservative input allocation required")
    return value


@dataclass(frozen=True)
class CatalogueSpec:
    scene: object
    objects: tuple
    cases: tuple
    coordinates: tuple = ()
    lights: tuple = ()
    extra_materials: tuple = ()
    name: str = "CAT_CanonicalCatalogue"

    def validate(self):
        native.require(type(self.objects) is tuple and 0 < len(self.objects) <= MAX_OBJECTS
            and type(self.cases) is tuple and 0 < len(self.cases) <= MAX_CASES,
            "Explicit bounded catalogue objects/cases required")
        pointers = {native.pointer(ob): ob for ob in self.objects}
        native.require(len(pointers) == len(self.objects) and all(p > 0 for p in pointers),
            "Catalogue source objects alias or are dead")
        covered, keys = set(), set()
        for case in self.cases:
            native.require(isinstance(case, native.FrozenCase) and case.key not in keys
                and type(case.bindings) is tuple and case.bindings,
                "Unique explicit native case bindings required")
            native.require(all(isinstance(row, native.FrozenBinding)
                and native.pointer(row.source) in pointers for row in case.bindings),
                "Catalogue binding references undeclared source geometry")
            # Reuse the existing contract on each small original case; do not
            # widen historical two-case/128-object globals for the full union.
            native.FrozenPoseSpec(self.scene, tuple(row.source for row in case.bindings), (case,),
                coordinates=self.coordinates, lights=self.lights, name=self.name).validate()
            covered.update(native.pointer(row.source) for row in case.bindings)
            keys.add(case.key)
        native.require(covered == set(pointers), "Catalogue cases do not cover its exact source union")
        native.require(type(self.extra_materials) is tuple
            and len(self.extra_materials) <= MAX_MATERIALS
            and len({native.pointer(m) for m in self.extra_materials}) == len(self.extra_materials)
            and all(m is not None and native.pointer(m) > 0 for m in self.extra_materials),
            "Unique explicit extra material roots required")
        return self


def catalogue_fields(bpy, np, scene, materials):
    """Capture geometry once and every declared material/image root once.

    scene_fields sees only currently bound materials. Extending that witness
    explicitly is necessary for unused finish/coat roots saved in the library.
    """
    materials = tuple(materials.values() if isinstance(materials, dict) else materials)
    names = {m.name for m in materials}
    native.require(0 < len(materials) <= MAX_MATERIALS and len(names) == len(materials)
        and len({native.pointer(m) for m in materials}) == len(materials),
        "Unique bounded native material roots required")
    state = native.scene_fields(bpy, np, scene)
    native.require(set(state["materials"]) <= names, "Canonical Scene uses undeclared material roots")
    aliases = {native.pointer(ob): ob.name for ob in scene.objects}
    roots = [m.node_tree for m in materials] + [scene.world.node_tree]
    roots += [ob.data.node_tree for ob in scene.objects if ob.type == "LIGHT"]
    images = dict(state["images"])
    image_ids = {}
    for tree in roots:
        for node in tree.nodes if tree else ():
            image = getattr(node, "image", None)
            if image is not None:
                p = native.pointer(image)
                native.require(image.name not in image_ids or image_ids[image.name] == p,
                    "Material roots alias native image names")
                image_ids[image.name] = p
                aliases[native.pointer(image)] = image.name
                if image.name not in images:
                    images[image.name] = native.image_state(image)
    from variant_materials import material_state
    union = dict(state["materials"])
    for m in materials:
        if m.name not in union:
            union[m.name] = dict(original_recipe=native._normal(material_state(m), aliases),
                settings=native.scalars(m), cycles=native.scalars(m.cycles), custom=native._custom(m),
                full_tree=native._tree(m.node_tree, aliases))
    state["materials"] = union
    state["images"] = images
    return native.bounded(json.loads(native.canonical(state)))


class CatalogueBuilder(native.FrozenPoseBuilder):
    """Native copy/save with exactly one canonical state, never case mutation."""
    def activate(self, key):
        native.require(self.built and key in self.cases, "Unknown/unbuilt catalogue case")
        # FrozenPoseBuilder.build calls this once. A catalogue records only its
        # binding table; it never establishes a mutable active-case Scene.
        self.active_case = CATALOGUE_CASE
        return CATALOGUE_CASE

    def build(self):
        result = super().build()
        for material in self.spec.extra_materials:
            self._material(material)
        for ob in self.objects.values():
            native.require(all(slot.link == "DATA" for slot in ob.material_slots),
                "Native owned canonicalization did not preserve DATA slot links")
            ob.hide_render = True
            ob.visible_camera = False
        with self.bpy.context.temp_override(scene=self.scene, view_layer=self.scene.view_layers[0]):
            self.bpy.context.view_layer.update()
        self.owner.preflight()
        result.update(canonical_prototypes=True, native_case_activation_performed=False,
            union_material_roots=len(self.materials))
        return result

    def write(self, path):
        native.require(self.built, "Catalogue builder is not complete")
        path = Path(path).resolve()
        native.require(path.suffix.lower() == ".blend" and not path.exists()
            and path.is_relative_to(native.WORK_ROOT.resolve()), "Fresh owned-work native file required")
        self.owner.preflight()
        fields = catalogue_fields(self.bpy, self.np, self.scene, self.materials)
        estimated = (32*2**20 + 4*native._field_bytes(fields["objects"])
            + sum(row["bytes"] for row in fields["images"].values())
            + len(self.materials)*65536 + len(self.scene.objects)*32768)
        native.require(estimated <= native.MAX_INPUT_BYTES, "Catalogue exceeds native512MiB input bound")
        self.bpy.data.libraries.write(str(path), {self.scene, *self.materials.values()},
            fake_user=False, compress=True, path_remap="NONE")
        native.require(path.is_file() and 0 < path.stat().st_size <= native.MAX_INPUT_BYTES,
            "Native catalogue output absent or exceeds512MiB")
        value = seal(dict(schema=SCHEMA, native=self.native, scene_name=self.scene.name,
            file=dict(bytes=path.stat().st_size, sha256=native._file_sha(path)), fields=fields,
            cases=self.cases, object_aliases={source.name: self.objects[native.pointer(source)].name
                for source in self.spec.objects},
            material_names=sorted(m.name for m in self.materials.values()), conservative_input_bytes=estimated,
            quality_equivalence_verified=False, complete_bank=False, installed=False))
        return validate_manifest(value)


@dataclass(frozen=True)
class CatalogBinding:
    source_alias: str
    prototype: object
    materials: tuple
    visible_camera: bool


class CatalogueLoader(native.FrozenPoseLoader):
    """Reuse the native append/ownership backend; verify one union-root state."""
    def __init__(self, bpy, np, path, manifest):
        self._catalogue = validate_manifest(manifest)
        self._bindings = None
        # This explicit backend projection contains ONE sealed canonical state,
        # including every material/image root. It is not a rewritten producer
        # witness or an expanded collection of per-case geometry snapshots.
        value = self._catalogue
        projection = dict(schema="cat-frozen-pose-input/1", native=value["native"],
            scene_name=value["scene_name"], file=value["file"], fields=value["fields"],
            case_fields={CATALOGUE_CASE: value["fields"]}, active_case=CATALOGUE_CASE,
            cases={CATALOGUE_CASE: []}, material_names=value["material_names"])
        super().__init__(bpy, np, path, projection)

    def load(self):
        scene = super().load()
        reverse = {value: key for key, value in self._catalogue["object_aliases"].items()}
        self._bindings = {key: tuple(CatalogBinding(reverse[row["object"]], scene.objects[row["object"]],
            tuple(self.materials[m] if m is not None else None for m in row["materials"]), row["visible_camera"])
            for row in rows) for key, rows in self._catalogue["cases"].items()}
        return scene

    def verify(self):
        native.require(self.scene is not None, "Catalogue is not loaded")
        self.owner.preflight()
        expected = validate_manifest(self._catalogue)["fields"]
        actual = catalogue_fields(self.bpy, self.np, self.scene, self.materials)
        if actual != expected:
            error = RuntimeError("Native canonical catalogue roundtrip changed exact fields")
            error.diagnostic = dict(stage="catalogue_union_roundtrip",
                difference=native.source_difference(expected, actual))
            raise error
        return dict(complete=True, union_native_fields_exact=True, native_case_activation_performed=False,
            material_roots=len(actual["materials"]), image_roots=len(actual["images"]),
            quality_equivalence_verified=False)

    def bindings(self, key):
        native.require(self._bindings is not None and not self.owner.closed
            and type(key) is str and key in self._bindings, "Unknown/closed catalogue case")
        return self._bindings[key]

    def activate(self, key):
        raise RuntimeError("Canonical catalogue cases are immutable bindings; scene activation is forbidden")
