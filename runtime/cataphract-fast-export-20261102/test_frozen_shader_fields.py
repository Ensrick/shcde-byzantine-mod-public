"""Source-derived controls; RNA/storage boundaries below are explicitly fake.

These tests do not prove native copying, serialization, rendering or cleanup.
Root's tiny project-material write/load fixture supplies that separate gate.
"""
import ast
import copy
import hashlib
import json
from pathlib import Path
import subprocess
from types import SimpleNamespace as NS
import unittest

import frozen_shader_fields as subject


ROOT = Path(__file__).resolve().parents[2]
BASELINE = "f65172e77564c09ecbc0e33e7db8675e706b339a"


class Native:
    """Read-only native metadata boundary; setters and IDProps are tripwires."""
    def __init__(self, pointer=11, **values):
        object.__setattr__(self, "_pointer", pointer)
        self.change(**values)

    def as_pointer(self):
        return self._pointer

    def change(self, **values):
        for name, value in values.items():
            object.__setattr__(self, name, value)

    def __setattr__(self, name, value):
        raise AssertionError("native setter called: " + name)

    def items(self):
        raise AssertionError("non-ID custom property storage was accessed")


def prop(name, kind):
    return NS(identifier=name, type=kind, is_readonly=kind == "POINTER",
        fixed_type=NS(identifier="Struct") if name == "rna_type" else None,
        is_array=False)


def schema(value, name, fields):
    rna = Native(pointer=100 + value.as_pointer(), identifier=name,
        properties=[prop("rna_type", "POINTER")] + [prop(k, v) for k, v in fields])
    value.change(bl_rna=rna, rna_type=rna)
    return value


class ImageUser(Native):
    pass


class ColorRamp(Native):
    pass


class Image(Native):
    @property
    def size(self):
        raise AssertionError("decoded Image.size acquired")

    @property
    def channels(self):
        raise AssertionError("decoded Image.channels acquired")

    @property
    def pixels(self):
        raise AssertionError("decoded Image.pixels acquired")


class Mesh(Native):
    pass


class ColorAttributes(list):
    def __init__(self):
        super().__init__([NS(name="Active"), NS(name="Render")])
        self.active_color_name, self.default_color_name = "Active", "Render"
        self.active_color_index, self.render_color_index = 0, 1


def fixture():
    tree = schema(Native(pointer=7, is_embedded_data=True), "ShaderNodeTree", [])
    fields = {name: False if name in subject.IMAGE_USER_BOOLEANS else 0
        for name in subject.IMAGE_USER_FIELDS}
    fields.update(frame_duration=100, frame_start=1, tile=1001)
    user = schema(ImageUser(pointer=8, id_data=tree, **fields), "ImageUser",
        [(name, "BOOLEAN" if name in subject.IMAGE_USER_BOOLEANS else "INT")
            for name in subject.IMAGE_USER_FIELDS])
    ramp = schema(ColorRamp(pointer=9, id_data=tree, color_mode="RGB", interpolation="LINEAR",
        hue_interpolation="NEAR", elements=[NS(position=0., color=(0., .2, .4, 1.)),
            NS(position=1., color=(2., .5, 0., .7))]), "ColorRamp",
        [("elements", "COLLECTION"), ("color_mode", "ENUM"),
            ("interpolation", "ENUM"), ("hue_interpolation", "ENUM")])
    raw = b"explicit fake encoded-payload boundary"
    packed = Native(pointer=12, size=len(raw), data=raw)
    entry = NS(packed_file=packed, filepath="//texture.png", view=0, tile_number=1001)
    image = schema(Image(pointer=13, library=None, source="FILE", type="IMAGE", name="Fixture",
        filepath="//texture.png", use_fake_user=False, colorspace_settings=NS(name="sRGB"),
        alpha_mode="STRAIGHT", is_dirty=False, is_multiview=False, is_stereo_3d=False,
        use_multiview=False, use_half_precision=True, use_view_as_render=False,
        packed_files=[entry], packed_file=packed), "Image", [])
    mesh = schema(Mesh(pointer=14, color_attributes=ColorAttributes()), "Mesh", [])
    bpy = NS(types=NS(ImageUser=ImageUser, ColorRamp=ColorRamp, Image=Image, Mesh=Mesh, NodeTree=Native))
    return NS(tree=tree, user=user, ramp=ramp, image=image, mesh=mesh, bpy=bpy)


class ImageUserControls(unittest.TestCase):
    def test_exact_ten_fields_owner_and_no_custom_properties(self):
        f = fixture()
        state = subject.image_user_state(f.user, tree=f.tree, bpy=f.bpy)
        self.assertEqual(set(state["scalars"]), set(subject.IMAGE_USER_FIELDS))
        self.assertEqual(state["scalars"]["tile"], 1001)
        self.assertTrue(state["owner_tree"])
        self.assertFalse(state["scene_pointer_exposed"])
        self.assertTrue(state["private_scene_not_inspected"])
        json.dumps(state, allow_nan=False)
        self.assertEqual(state, subject.image_user_state(f.user, tree=f.tree))

    def test_all_ten_settings_are_observed_exactly(self):
        for name in subject.IMAGE_USER_FIELDS:
            f = fixture()
            before = subject.image_user_state(f.user, tree=f.tree)
            old = getattr(f.user, name)
            f.user.change(**{name: not old if type(old) is bool else old + 1})
            self.assertNotEqual(before, subject.image_user_state(f.user, tree=f.tree), name)

    def test_foreign_owner_dead_pointer_wrong_rna_and_wrong_python_type(self):
        for name, value in (("id_data", Native(pointer=90)), ("_pointer", 0),
                            ("bl_rna", NS(identifier="Foreign"))):
            f = fixture(); f.user.change(**{name: value})
            with self.subTest(name=name), self.assertRaises(RuntimeError):
                subject.image_user_state(f.user, tree=f.tree)
        f = fixture(); f.bpy.types.ImageUser = ColorRamp
        with self.assertRaises(RuntimeError):
            subject.image_user_state(f.user, tree=f.tree, bpy=f.bpy)

    def test_unknown_pointer_even_null_and_foreign_scene_refuse(self):
        for name, value in (("unknown", None), ("unknown", Native()), ("scene", Native())):
            f = fixture(); f.user.bl_rna.properties.append(prop(name, "POINTER")); f.user.change(**{name: value})
            with self.subTest(name=name, value=value), self.assertRaises(RuntimeError):
                subject.image_user_state(f.user, tree=f.tree)
        f = fixture(); f.user.bl_rna.properties.append(prop("scene", "POINTER")); f.user.change(scene=None)
        self.assertTrue(subject.image_user_state(f.user, tree=f.tree)["scene_pointer_exposed"])

    def test_schema_scalar_names_types_and_values_are_exact(self):
        for mode in ("missing", "unknown", "wrong_type", "wrong_value", "metadata"):
            f = fixture()
            if mode == "missing": f.user.bl_rna.properties.pop()
            elif mode == "unknown": f.user.bl_rna.properties.append(prop("extra", "COLLECTION"))
            elif mode == "wrong_type": f.user.bl_rna.properties[-1].type = "FLOAT"
            elif mode == "wrong_value": f.user.change(tile=True)
            else: f.user.bl_rna.properties[0].is_readonly = False
            with self.subTest(mode=mode), self.assertRaises(RuntimeError):
                subject.image_user_state(f.user, tree=f.tree)


class RampControls(unittest.TestCase):
    def test_full_ordered_rgba_and_hdr_values(self):
        f = fixture(); state = subject.color_ramp_state(f.ramp, tree=f.tree, bpy=f.bpy)
        self.assertEqual(state["elements"], [dict(position=e.position, color=list(e.color)) for e in f.ramp.elements])
        self.assertEqual(state["elements"][1]["color"][0], 2.)
        for name in ("color_mode", "interpolation", "hue_interpolation"):
            self.assertEqual(state[name], getattr(f.ramp, name))

    def test_position_rgba_order_and_modes_cannot_disappear(self):
        for mode in ("position", "rgba", "order", "mode"):
            f = fixture(); before = subject.color_ramp_state(f.ramp, tree=f.tree)
            if mode == "position": f.ramp.elements[0].position = .1
            elif mode == "rgba": f.ramp.elements[0].color = (.1, .2, .4, 1.)
            elif mode == "order": f.ramp.elements.reverse()
            else: f.ramp.change(interpolation="CONSTANT")
            self.assertNotEqual(before, subject.color_ramp_state(f.ramp, tree=f.tree))

    def test_invalid_storage_foreign_owner_and_schema_refuse(self):
        for mode in ("few", "many", "nonfinite", "position", "mode", "pointer", "field", "owner"):
            f = fixture()
            if mode == "few": f.ramp.elements.pop()
            elif mode == "many": f.ramp.elements.extend([f.ramp.elements[0]] * 31)
            elif mode == "nonfinite": f.ramp.elements[0].color = (float("nan"), 0., 0., 1.)
            elif mode == "position": f.ramp.elements[0].position = -1.
            elif mode == "mode": f.ramp.change(interpolation="UNKNOWN")
            elif mode == "pointer": f.ramp.bl_rna.properties.append(prop("unknown", "POINTER")); f.ramp.change(unknown=None)
            elif mode == "field": f.ramp.bl_rna.properties.append(prop("extra", "INT"))
            else: f.ramp.change(id_data=Native(pointer=90))
            with self.subTest(mode=mode), self.assertRaises(RuntimeError):
                subject.color_ramp_state(f.ramp, tree=f.tree)

    def test_node_wrapper_only_returns_present_known_storage(self):
        f = fixture(); node = Native(id_data=f.tree)
        self.assertEqual(subject.node_fields(node, tree=f.tree), {})
        node.change(image_user=f.user, color_ramp=f.ramp)
        self.assertEqual(set(subject.node_fields(node, tree=f.tree)), {"color_ramp", "image_user"})
        with self.assertRaises(RuntimeError):
            subject.node_fields(node, tree=Native(pointer=90))


class ImageControls(unittest.TestCase):
    def test_payload_interpretation_and_packed_selectors_without_decoding(self):
        f = fixture(); state = subject.image_state(f.image, bpy=f.bpy)
        self.assertEqual(state["sha256"], hashlib.sha256(f.image.packed_file.data).hexdigest())
        self.assertEqual(state["bytes"], f.image.packed_file.size)
        self.assertEqual(state["packed_entry"], dict(filepath="//texture.png", view=0, tile_number=1001))
        self.assertEqual(state["type"], "IMAGE")
        self.assertTrue(state["use_half_precision"])
        json.dumps(state, allow_nan=False)

    def test_ordinary_static_file_contract_refuses_each_unsupported_case(self):
        for name, value in (("source", "TILED"), ("type", "MULTILAYER"), ("library", Native()),
                ("is_dirty", True), ("is_multiview", True), ("is_stereo_3d", True),
                ("use_multiview", True), ("packed_files", []), ("packed_file", None)):
            f = fixture(); f.image.change(**{name: value})
            with self.subTest(name=name), self.assertRaises(RuntimeError): subject.image_state(f.image)

    def test_interpretation_flags_paths_and_packed_selectors_are_witnessed(self):
        for mode in ("half", "colorspace", "path", "view", "tile", "packedpath", "bytes"):
            f = fixture(); before = subject.image_state(f.image)
            if mode == "half": f.image.change(use_half_precision=False)
            elif mode == "colorspace": f.image.colorspace_settings.name = "Non-Color"
            elif mode == "path": f.image.change(filepath="//different.png")
            elif mode == "view": f.image.packed_files[0].view = 1
            elif mode == "tile": f.image.packed_files[0].tile_number = 1002
            elif mode == "packedpath": f.image.packed_files[0].filepath = "//different.png"
            else: f.image.packed_file.change(data=b"x" * f.image.packed_file.size)
            self.assertNotEqual(before, subject.image_state(f.image), mode)

    def test_payload_bounds_and_selected_entry_identity_refuse_before_data_read(self):
        for mode in ("large", "zero", "length", "different", "bool"):
            f = fixture()
            if mode == "large": f.image.packed_file.change(size=subject.MAX_PACKED_BYTES + 1)
            elif mode == "zero": f.image.packed_file.change(size=0)
            elif mode == "length": f.image.packed_file.change(data=b"short")
            elif mode == "different": f.image.packed_files[0].packed_file = Native(pointer=99)
            else: f.image.packed_file.change(size=True)
            with self.subTest(mode=mode), self.assertRaises(RuntimeError): subject.image_state(f.image)


class ColorBindingControls(unittest.TestCase):
    def test_active_and_default_selection_and_native_empty_state(self):
        f = fixture(); state = subject.color_attribute_bindings(f.mesh, bpy=f.bpy)
        self.assertEqual(state, dict(active_color_name="Active", default_color_name="Render",
            active_color_index=0, render_color_index=1, names=["Active", "Render"]))
        f.mesh.color_attributes.clear(); f.mesh.color_attributes.active_color_name = ""
        f.mesh.color_attributes.default_color_name = ""; f.mesh.color_attributes.active_color_index = -1
        f.mesh.color_attributes.render_color_index = -1
        self.assertEqual(subject.color_attribute_bindings(f.mesh)["render_color_index"], -1)

    def test_each_binding_changes_the_witness_without_touching_attribute_values(self):
        for name, value in (("active_color_name", "Render"), ("default_color_name", "Active"),
                ("active_color_index", 1), ("render_color_index", 0)):
            f = fixture(); before = subject.color_attribute_bindings(f.mesh)
            setattr(f.mesh.color_attributes, name, value)
            self.assertNotEqual(before, subject.color_attribute_bindings(f.mesh))

    def test_bound_and_types_refuse(self):
        f = fixture(); f.mesh.color_attributes.extend([NS(name="x")] * 1023)
        with self.assertRaises(RuntimeError): subject.color_attribute_bindings(f.mesh)
        f = fixture(); f.mesh.color_attributes.render_color_index = False
        with self.assertRaises(RuntimeError): subject.color_attribute_bindings(f.mesh)


class OriginalSourceControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = "runtime/cataphract-fast-export-20261102/frozen_pose.py"
        result = subprocess.run(["git", "show", BASELINE + ":" + path], cwd=ROOT,
            check=True, capture_output=True)
        cls.source = result.stdout.decode("utf-8")
        names = {"_tree", "_normal", "scalars", "primitive", "require"}
        nodes = [n for n in ast.parse(cls.source).body if isinstance(n, ast.FunctionDef) and n.name in names]
        cls.ns = dict(math=__import__("math"), _custom=lambda owner: {})
        exec(compile(ast.Module(body=nodes, type_ignores=[]), "<actual-f651-frozen-source>", "exec"), cls.ns)

    def old_fixture(self):
        f = fixture()
        nodes = [Native(pointer=20, name="Ramp", bl_idname="ShaderNodeValToRGB", color_ramp=f.ramp,
                    inputs=[], outputs=[]),
                 Native(pointer=21, name="Image", bl_idname="ShaderNodeTexImage", image_user=f.user,
                    inputs=[], outputs=[])]
        for n in nodes:
            schema(n, n.bl_idname, [("color_ramp" if n.name == "Ramp" else "image_user", "POINTER")])
            n.change(id_data=f.tree)
        f.tree.change(nodes=nodes, links=[])
        return f

    def test_exact_old_tree_misses_user_and_ramp_changes_new_witness_observes(self):
        f = self.old_fixture(); old = self.ns["_tree"](f.tree, {})
        before = [subject.node_fields(n, tree=f.tree) for n in f.tree.nodes]
        f.user.change(tile=1002); f.ramp.elements[0].color = (.1, .2, .4, 1.)
        self.assertEqual(old, self.ns["_tree"](f.tree, {}))
        self.assertNotEqual(before, [subject.node_fields(n, tree=f.tree) for n in f.tree.nodes])

    def test_no_native_imports_copier_or_mutation_calls(self):
        tree = ast.parse(Path(subject.__file__).read_text())
        self.assertEqual([a.name for n in tree.body if isinstance(n, ast.Import) for a in n.names], ["math"])
        self.assertEqual([(n.module, a.name) for n in tree.body if isinstance(n, ast.ImportFrom)
                          for a in n.names], [("frozen_packed_payload", "packed_digest")])
        self.assertFalse(any(isinstance(n, (ast.Assign, ast.AnnAssign, ast.AugAssign))
            and any(isinstance(x, ast.Attribute) for x in (n.targets if isinstance(n, ast.Assign) else [n.target]))
            for n in ast.walk(tree)))
        self.assertFalse(any(isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
            and (n.func.attr in {"copy", "write", "load", "render", "foreach_set"}
                or (n.func.attr == "items" and not
                    (isinstance(n.func.value, ast.Name) and n.func.value.id == "modes")))
            for n in ast.walk(tree)))


if __name__ == "__main__":
    unittest.main()
