"""Actual frozen-helper refusal controls; adapters do not emulate Blender fidelity.

No Blender, source scene, native writer/loader or render is run. Native copies,
dormant RNA material slots and the complete roundtrip remain fixture obligations.
"""
from contextlib import contextmanager, nullcontext
from dataclasses import FrozenInstanceError, replace
import ast
import hashlib
import inspect
import json
from pathlib import Path
import subprocess
import tempfile
import textwrap
from types import SimpleNamespace as NS
import unittest
from unittest.mock import Mock, patch

import frozen_pose as frozen


class ID:
    sequence = 100

    def __init__(self, name="id", **values):
        ID.sequence += 1
        self.pointer = ID.sequence
        self.name, self.session_uid = name, ID.sequence
        self.users = 0
        self.use_fake_user = self.use_extra_user = False
        self.library = self.animation_data = None
        self.custom = {}
        self.__dict__.update(values)

    def as_pointer(self):
        return self.pointer

    def items(self):
        return self.custom.items()


class RNA:
    def __init__(self, **values):
        self.custom = {}
        self.bl_rna = NS(properties=[])
        self.__dict__.update(values)

    def items(self):
        return self.custom.items()


class SchemaProperty:
    """Only common schema fields actually read by the scalar receipt helper."""
    __slots__ = ("identifier", "is_readonly", "type")

    def __init__(self, kind):
        self.identifier, self.is_readonly, self.type = "value", False, kind


class StringProperty(SchemaProperty):
    __slots__ = ()  # StringProperty exposes neither numeric array field.


class EnumProperty(SchemaProperty):
    __slots__ = ()  # EnumProperty exposes neither numeric array field.


class NumericProperty(SchemaProperty):
    __slots__ = ("is_array", "_array_length", "length_reads")

    def __init__(self, kind, is_array, length):
        super().__init__(kind)
        self.is_array, self._array_length, self.length_reads = is_array, length, 0

    @property
    def array_length(self):
        self.length_reads += 1
        return self._array_length


class ScalarSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Exact failed committed production function; no reimplementation or
        # guard ablation. Other helper globals are unchanged receipt primitives.
        reference = "f8c0687e109fe73724e2a8be2bb051ce61a64f5f"
        root = Path(__file__).resolve().parents[2]
        relative = "runtime/cataphract-fast-export-20261102/frozen_pose.py"
        source = subprocess.check_output(["git", "-C", str(root), "show", reference + ":" + relative],
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), timeout=20)
        parsed = ast.parse(source)
        functions = [value for value in parsed.body
                     if isinstance(value, ast.FunctionDef) and value.name == "scalars"]
        if len(functions) != 1:
            raise AssertionError("Failed production scalar function must be uniquely present")
        namespace = {}
        exec(compile(ast.Module(body=functions, type_ignores=[]), reference + ":" + relative, "exec"),
             vars(frozen), namespace)
        cls.failed_scalars = staticmethod(namespace["scalars"])

    def test_failed_production_string_and_enum_schema_red_current_green(self):
        for prop, value, expected in ((StringProperty("STRING"), "literal", "literal"),
                                      (EnumProperty("ENUM"), {"Z", "A"}, ["A", "Z"])):
            with self.subTest(kind=prop.type):
                self.assertFalse(hasattr(prop, "is_array"))
                self.assertFalse(hasattr(prop, "array_length"))
                owner = NS(bl_rna=NS(properties=[prop]), value=value)
                with self.assertRaisesRegex(AttributeError, "is_array"):
                    self.failed_scalars(owner)
                self.assertEqual(frozen.scalars(owner), {"value": expected})

    def test_numeric_scalar_metadata_never_reads_array_length(self):
        for kind, value in (("BOOLEAN", True), ("INT", 7), ("FLOAT", 1.25)):
            with self.subTest(kind=kind):
                prop = NumericProperty(kind, False, 0)
                owner = NS(bl_rna=NS(properties=[prop]), value=value)
                self.assertEqual(frozen.scalars(owner), {"value": value})
                self.assertEqual(prop.length_reads, 0)

    def test_all_numeric_array_schemas_retain_exact64_limit_and65_refusal(self):
        for kind, item in (("BOOLEAN", True), ("INT", 7), ("FLOAT", 1.25)):
            for reader in (self.failed_scalars, frozen.scalars):
                with self.subTest(kind=kind, reader=reader.__name__):
                    prop = NumericProperty(kind, True, 64)
                    owner = NS(bl_rna=NS(properties=[prop]), value=(item,) * 64)
                    self.assertEqual(reader(owner), {"value": [item] * 64})
                    self.assertEqual(prop.length_reads, 1)
                    prop = NumericProperty(kind, True, 65)
                    owner = NS(bl_rna=NS(properties=[prop]), value=(item,) * 65)
                    with self.assertRaisesRegex(RuntimeError, "exceeds64"):
                        reader(owner)
                    self.assertEqual(prop.length_reads, 1)


class DataStateOrderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        reference = "3fa20300624947f19f3063fb5dba002463a04cc4"
        root = Path(__file__).resolve().parents[2]
        relative = "runtime/cataphract-fast-export-20261102/frozen_pose.py"
        source = subprocess.check_output(["git", "-C", str(root), "show", reference + ":" + relative],
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), timeout=20)
        functions = [value for value in ast.parse(source).body
                     if isinstance(value, ast.FunctionDef) and value.name == "_data_state"]
        if len(functions) != 1:
            raise AssertionError("Failed production data-state function must be uniquely present")
        namespace = {}
        exec(compile(ast.Module(body=functions, type_ignores=[]), reference + ":" + relative, "exec"),
             vars(frozen), namespace)
        cls.failed_data_state = staticmethod(namespace["_data_state"])

    @staticmethod
    def data(kind):
        class IDPropertyGroup(dict):
            """Stored mapping consumed by the actual _custom/_custom_value readers."""

        class Light(ID):
            def __init__(self):
                super().__init__("source " + kind, node_tree=None, bl_rna=NS(properties=[]))
            @property
            def cycles(self):
                self.custom.setdefault("cycles", IDPropertyGroup())
                return RNA()

        class World(Light):
            @property
            def cycles_visibility(self):
                self.custom.setdefault("cycles_visibility", IDPropertyGroup())
                return RNA()

        return World() if kind == "World" else Light()

    def test_committed_data_state_first_custom_witness_is_stale_current_first_is_complete(self):
        for kind in ("Light", "World"):
            with self.subTest(kind=kind):
                old = self.data(kind)
                first_old = self.failed_data_state(old)
                materialized = frozen._custom(old)
                self.assertEqual(first_old["custom"], {})
                self.assertEqual(materialized, {"cycles": {}, **(
                    {"cycles_visibility": {}} if kind == "World" else {})})
                self.assertNotEqual(first_old, self.failed_data_state(old))

                current = self.data(kind)
                first = frozen._data_state(current)
                self.assertEqual(first["custom"], materialized)
                self.assertEqual(first["custom"], frozen._custom(current))
                self.assertEqual(first, frozen._data_state(current))

    def test_nonempty_custom_fields_are_preserved_and_changes_remain_visible(self):
        for kind in ("Light", "World"):
            with self.subTest(kind=kind):
                current = self.data(kind)
                current.custom.update(artist=dict(version=7, enabled=False, note=None),
                                      cycles=dict(max_bounces=3))
                if kind == "World":
                    current.custom["cycles_visibility"] = dict(camera=False)
                first = frozen._data_state(current)
                self.assertEqual(first["custom"], frozen._custom(current))
                self.assertEqual(first["custom"]["artist"], dict(version=7, enabled=False, note=None))
                self.assertEqual(first["custom"]["cycles"], dict(max_bounces=3))
                self.assertEqual(first, frozen._data_state(current))
                current.custom["cycles"]["max_bounces"] = 4
                changed = frozen._data_state(current)
                self.assertNotEqual(first, changed)
                self.assertEqual(first["custom"]["cycles"]["max_bounces"], 3)
                self.assertEqual(changed["custom"]["cycles"]["max_bounces"], 4)
                self.assertEqual(changed["custom"], frozen._custom(current))


class SequencerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        reference = "f65172e77564c09ecbc0e33e7db8675e706b339a"
        root = Path(__file__).resolve().parents[2]
        relative = "runtime/cataphract-fast-export-20261102/frozen_pose.py"
        old = subprocess.check_output(["git", "-C", str(root), "show", reference + ":" + relative],
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), timeout=20)
        def guard(source, filename):
            parsed = ast.parse(source)
            require = next(value for value in ast.walk(parsed) if isinstance(value, ast.Call)
                and isinstance(value.func, ast.Name) and value.func.id == "require"
                and any(isinstance(arg, ast.Constant) and arg.value ==
                        "Frozen Scene has unsupported library/animation/sequencer/layers" for arg in value.args))
            module = ast.fix_missing_locations(ast.Module(body=[ast.Expr(value=require)], type_ignores=[]))
            return compile(module, filename, "exec")
        cls.old_guard = guard(old, reference + ":SceneGuard")
        cls.current_guard = guard(textwrap.dedent(inspect.getsource(frozen.FrozenPoseBuilder.build)), "current:SceneGuard")

    @staticmethod
    def scene(*, present=True, enabled=False, strips=(), collection="strips"):
        class Scene(ID):
            def sequence_editor_clear(self):
                self.clear_calls.append(self.sequence_editor)
                self.sequence_editor = None
        editor = ID("stored editor", **{collection: list(strips)}) if present else None
        return Scene("source scene", sequence_editor=editor, render=NS(use_sequencer=enabled),
                     view_layers=[NS(name="one")], clear_calls=[])

    def test_absent_default_parity_and_builder_copy_checks_precede_owned_clear(self):
        source, copied = self.scene(present=False, enabled=True), self.scene(present=False, enabled=True)
        exec(self.old_guard, dict(vars(frozen), s=source))
        exec(self.current_guard, dict(vars(frozen), s=source))
        self.assertEqual(frozen.sequencer_contract(source), dict(present=False, use_sequencer=True, admissible=True))
        receipt = frozen.clear_owned_sequencer(copied, source)
        self.assertTrue(receipt["source_unchanged"])
        self.assertEqual(source.clear_calls + copied.clear_calls, [])
        parsed = ast.parse(textwrap.dedent(inspect.getsource(frozen.FrozenPoseBuilder.build)))
        calls = [value for value in ast.walk(parsed) if isinstance(value, ast.Call)]
        admission = next(value for value in calls if ast.unparse(value.func) == "sequencer_contract")
        copy = next(value for value in calls if ast.unparse(value.func) == "s.copy")
        clear = next(value for value in calls if ast.unparse(value.func) == "clear_owned_sequencer")
        independent = next(value for value in calls if ast.unparse(value.func) == "require"
                           and any(isinstance(arg, ast.Constant) and arg.value ==
                                   "Native Scene.copy aliases protected compositor nodes" for arg in value.args))
        self.assertLess(admission.lineno, copy.lineno)
        self.assertLess(independent.lineno, clear.lineno)

    def test_empty_disabled_strips_and_legacy_sequences_clear_only_independent_copy(self):
        for collection in ("strips", "sequences"):
            with self.subTest(collection=collection):
                source, copied = self.scene(collection=collection), self.scene(collection=collection)
                original_editor, copied_editor = source.sequence_editor, copied.sequence_editor
                with self.assertRaisesRegex(RuntimeError, "unsupported library/animation/sequencer/layers"):
                    exec(self.old_guard, dict(vars(frozen), s=source))
                exec(self.current_guard, dict(vars(frozen), s=source))
                original = frozen.sequencer_contract(source)
                self.assertTrue(original["admissible"])
                self.assertEqual((original["collection"], original["strip_count"]), (collection, 0))
                receipt = frozen.clear_owned_sequencer(copied, source)
                self.assertEqual(receipt["source_before"], original)
                self.assertEqual(receipt["source_after"], original)
                self.assertTrue(receipt["source_unchanged"])
                self.assertFalse(receipt["copied_after"]["present"])
                self.assertIs(source.sequence_editor, original_editor)
                self.assertEqual(source.clear_calls, [])
                self.assertEqual(copied.clear_calls, [copied_editor])
                self.assertIsNone(copied.sequence_editor)
                self.assertFalse(source.render.use_sequencer or copied.render.use_sequencer)

    def test_enabled_empty_nonempty_or_mismatched_editor_presence_refuses_before_clear(self):
        for fault in ("enabled source", "enabled copy", "nonempty source", "nonempty copy", "presence"):
            with self.subTest(fault=fault):
                source, copied = self.scene(), self.scene()
                if fault == "enabled source": source.render.use_sequencer = True
                if fault == "enabled copy": copied.render.use_sequencer = True
                if fault == "nonempty source": source.sequence_editor.strips.append(object())
                if fault == "nonempty copy": copied.sequence_editor.strips.append(object())
                if fault == "presence": copied.sequence_editor = None
                original_editor = source.sequence_editor
                with self.assertRaises(RuntimeError): frozen.clear_owned_sequencer(copied, source)
                self.assertEqual(source.clear_calls + copied.clear_calls, [])
                self.assertIs(source.sequence_editor, original_editor)

    def test_aliased_scene_or_native_editor_pointer_refuses_before_any_clear(self):
        for fault in ("same Scene", "Scene pointer", "editor pointer"):
            with self.subTest(fault=fault):
                source, copied = self.scene(), self.scene()
                if fault == "same Scene": copied = source
                if fault == "Scene pointer": copied.pointer = source.pointer
                if fault == "editor pointer":
                    self.assertIsNot(copied.sequence_editor, source.sequence_editor)
                    copied.sequence_editor.pointer = source.sequence_editor.pointer
                with self.assertRaisesRegex(RuntimeError, "aliases source"):
                    frozen.clear_owned_sequencer(copied, source)
                self.assertEqual(source.clear_calls + copied.clear_calls, [])

    def test_clear_readback_or_changed_source_is_detected_without_restoring_source(self):
        source, copied = self.scene(), self.scene()
        copied.sequence_editor_clear = Mock()  # Controlled failed native clear readback.
        with self.assertRaisesRegex(RuntimeError, "did not clear"):
            frozen.clear_owned_sequencer(copied, source)
        copied.sequence_editor_clear.assert_called_once()
        self.assertEqual(source.clear_calls, [])
        source, copied = self.scene(), self.scene()
        def changed_source():
            copied.sequence_editor = None
            source.render.use_sequencer = True
        copied.sequence_editor_clear = changed_source
        with self.assertRaisesRegex(RuntimeError, "changed source"):
            frozen.clear_owned_sequencer(copied, source)
        self.assertTrue(source.render.use_sequencer)


def node(kind="RGB", **values):
    return RNA(type=kind, bl_idname="ShaderNode" + kind, name=kind,
               node_tree=None, object=None, image=None, inputs=[], outputs=[], **values)


def tree(*nodes, **values):
    result = RNA(is_embedded_data=True, animation_data=None, nodes=list(nodes),
                 links=[], interface=NS(items_tree=[]))
    result.__dict__.update(values)
    return result


def specification():
    mesh = ID("mesh", material_slots=[object(), object()])
    coordinate, light = ID("coordinate"), ID("light")
    scene = NS(camera=ID("camera"), world=ID("world"))
    binding = frozen.FrozenBinding(mesh, (ID("material"), None))
    spec = frozen.FrozenPoseSpec(scene, (mesh,), (frozen.FrozenCase("A", (binding,)),),
                                 coordinates=(coordinate,), lights=(light,))
    return spec, binding


class Registry(list):
    def __init__(self, kind, data):
        super().__init__()
        self.kind, self.data = kind, data

    def remove(self, value, *, do_unlink):
        self.data.events.append(("remove", self.kind, value, do_unlink))
        super().remove(value)


class Main:
    """Identity/reference adapter only; native user accounting is not emulated."""
    def __init__(self):
        self.events, self.references = [], {}
        for kind in frozen.KINDS:
            setattr(self, kind, Registry(kind, self))
        self.window_managers = [NS(windows=[])]

    def user_map(self, subset=None):
        live = {value for kind in frozen.KINDS for value in getattr(self, kind)}
        targets = live if subset is None else subset
        return {target: set(self.references.get(target, ())) for target in targets}

    def add(self, kind, **values):
        value = ID(kind, **values)
        getattr(self, kind).append(value)
        return value


class LibraryID(ID):
    """Controlled public extra-user transition; native reference accounting is external."""
    def __init__(self, path):
        self._extra, self.flag_writes = False, []
        super().__init__(Path(path).name, filepath=str(Path(path).resolve()), parent=None,
                         bl_rna=NS(identifier="Library"))
        self.use_extra_user = True
        self.flag_writes.clear()

    @property
    def use_extra_user(self):
        return self._extra

    @use_extra_user.setter
    def use_extra_user(self, value):
        if value != self._extra:
            self.users += 1 if value else -1
            self.flag_writes.append(value)
        self._extra = value


def native_adapter():
    data = Main()
    context = NS(scene=ID("original scene"), view_layer=ID("original view layer"))
    return NS(data=data, context=context,
              app=NS(background=True, version=(4, 4, 0), build_hash=b"05377985c527"))


class SpecTests(unittest.TestCase):
    def test_valid_explicit_binding_preserves_source_and_is_immutable(self):
        spec, binding = specification()
        self.assertIs(spec.validate(), spec)
        self.assertIs(spec.cases[0].bindings[0].source, spec.objects[0])
        self.assertIsNone(binding.materials[1])
        with self.assertRaises(FrozenInstanceError):
            spec.name = "changed"

    def test_container_types_and_finite_population_bounds_refuse(self):
        spec, _ = specification()
        for field, value in (("objects", []), ("objects", ()),
                             ("objects", (spec.objects[0],) * 129),
                             ("coordinates", []), ("coordinates", (ID(),) * 129),
                             ("lights", []), ("lights", ()), ("lights", (ID(),) * 9),
                             ("cases", []), ("cases", ()), ("cases", spec.cases * 3)):
            with self.subTest(field=field, size=len(value)), self.assertRaises(RuntimeError):
                replace(spec, **{field: value}).validate()

    def test_dependencies_must_be_unique_live_and_have_camera_and_world(self):
        spec, _ = specification()
        for change in (dict(coordinates=spec.objects), dict(lights=spec.objects),
                       dict(scene=NS(camera=None, world=spec.scene.world)),
                       dict(scene=NS(camera=spec.scene.camera, world=None))):
            with self.subTest(change=change), self.assertRaises(RuntimeError):
                replace(spec, **change).validate()
        spec.objects[0].pointer = 0
        with self.assertRaisesRegex(RuntimeError, "dead"):
            spec.validate()

    def test_bindings_refuse_foreign_duplicate_visibility_and_wrong_slots(self):
        spec, binding = specification()
        invalid = (replace(binding, source=ID(material_slots=[None, None])),
                   replace(binding, visible_camera=1), replace(binding, materials=[]),
                   replace(binding, materials=(None,)))
        for value in invalid:
            with self.subTest(value=value), self.assertRaises(RuntimeError):
                replace(spec, cases=(frozen.FrozenCase("A", (value,)),)).validate()
        with self.assertRaisesRegex(RuntimeError, "Duplicate"):
            replace(spec, cases=(frozen.FrozenCase("A", (binding, binding)),)).validate()

    def test_case_keys_complete_coverage_and_owned_name_are_bounded(self):
        spec, binding = specification()
        for cases in ((frozen.FrozenCase("A", [binding]),),
                      (frozen.FrozenCase("A", ()),),
                      (frozen.FrozenCase("", (binding,)),),
                      (frozen.FrozenCase("x" * 97, (binding,)),), spec.cases * 2):
            with self.subTest(cases=cases), self.assertRaises(RuntimeError):
                replace(spec, cases=cases).validate()
        with self.assertRaisesRegex(RuntimeError, "omit"):
            replace(spec, objects=(*spec.objects, ID(material_slots=[]))).validate()
        for name in (None, "", "x" * 81):
            with self.subTest(name=name), self.assertRaises(RuntimeError):
                replace(spec, name=name).validate()


class VersionTests(unittest.TestCase):
    def test_only_exact_background_version_and_build_are_admitted(self):
        bpy = native_adapter()
        self.assertEqual(frozen.native_version(bpy),
                         dict(version=[4, 4, 0], build_hash="05377985c527", background=True))
        for field, value in (("background", False), ("version", (4, 4, 1)),
                             ("version", (4, 3, 0)), ("build_hash", b"different"),
                             ("build_hash", "05377985c527")):
            with self.subTest(field=field), patch.object(bpy.app, field, value), self.assertRaises(RuntimeError):
                frozen.native_version(bpy)


class GraphTests(unittest.TestCase):
    def test_closed_static_graph_accepts_only_declared_coordinate_edge(self):
        coordinate = ID()
        value = node("TEX_COORD")
        value.object = coordinate
        frozen._graph(tree(value), {coordinate.as_pointer()})
        frozen._graph(None, set())

    def test_graph_static_embedded_interface_and_population_bounds(self):
        for changes in (dict(animation_data=object()), dict(is_embedded_data=False),
                        dict(nodes=[node()] * 401), dict(links=[object()] * 1201),
                        dict(interface=NS(items_tree=[object()]))):
            with self.subTest(changes=changes.keys()), self.assertRaises(RuntimeError):
                frozen._graph(tree(**changes), set())

    def test_script_unknown_and_nested_graphs_refuse(self):
        for kind in ("SCRIPT", "GROUP", "FUTURE_UNKNOWN"):
            with self.subTest(kind=kind), self.assertRaises(RuntimeError):
                frozen._graph(tree(node(kind)), set())
        value = node()
        value.node_tree = tree()
        with self.assertRaisesRegex(RuntimeError, "Nested"):
            frozen._graph(tree(value), set())

    def test_unknown_coordinates_instancing_and_identity_random_refuse(self):
        value = node("TEX_COORD")
        value.object = ID()
        with self.assertRaisesRegex(RuntimeError, "coordinate"):
            frozen._graph(tree(value), set())
        for kind in ("TEX_COORD", "UVMAP"):
            with self.subTest(kind=kind), self.assertRaisesRegex(RuntimeError, "instancer"):
                frozen._graph(tree(node(kind, from_instancer=True)), set())
        value = node("OBJECT_INFO")
        value.outputs = {"Random": NS(is_linked=True)}
        with self.assertRaisesRegex(RuntimeError, "random"):
            frozen._graph(tree(value), set())

    def test_id_defaults_custom_properties_and_unknown_id_edges_refuse(self):
        value = node()
        value.inputs = [RNA(default_value=ID())]
        with self.assertRaisesRegex(RuntimeError, "native ID default"):
            frozen._graph(tree(value), set())
        value = node()
        value.custom = {"hidden": {"foreign": ID()}}
        with self.assertRaisesRegex(RuntimeError, "custom property"):
            frozen._graph(tree(value), set())
        value = node()
        value.other_id = ID()
        value.bl_rna.properties = [NS(type="POINTER", identifier="other_id")]
        with self.assertRaisesRegex(RuntimeError, "Unknown frozen node ID"):
            frozen._graph(tree(value), set())

    def test_image_dependencies_must_be_clean_static_single_packed_files(self):
        image = ID(source="FILE", packed_file=object(), packed_files=[object()],
                   is_dirty=False, is_multiview=False, is_stereo_3d=False)
        value = node("TEX_IMAGE")
        value.image = image
        frozen._graph(tree(value), set())
        for field, bad in (("source", "MOVIE"), ("packed_file", None),
                           ("packed_files", [object(), object()]), ("library", object()),
                           ("is_dirty", True), ("is_multiview", True), ("is_stereo_3d", True)):
            with self.subTest(field=field), patch.object(image, field, bad), self.assertRaises(RuntimeError):
                frozen._graph(tree(value), set())


class OwnerTests(unittest.TestCase):
    def test_qualified_library_closes_only_owned_id_and_preserves_existing_library(self):
        bpy = native_adapter()
        bpy.types = NS(Library=LibraryID)
        existing = LibraryID("preexisting.blend")
        bpy.data.libraries.append(existing)
        owner = frozen._Owner(bpy)
        owned = LibraryID("controlled.blend")
        bpy.data.libraries.append(owned)
        self.assertIs(owner.add_library(owned, Path(owned.filepath)), owned)
        owner.preflight()
        result = owner.close()
        self.assertTrue(result["complete"])
        self.assertEqual(result["library_cleanup"][0]["before_users"], 1)
        self.assertEqual(result["library_cleanup"][0]["after_users"], 0)
        self.assertTrue(result["library_cleanup"][0]["removed"])
        self.assertEqual(bpy.data.events, [("remove", "libraries", owned, False)])
        self.assertEqual(owned.flag_writes, [False])
        self.assertEqual((owned.users, owned.use_extra_user), (0, False))
        self.assertEqual(list(bpy.data.libraries), [existing])
        self.assertEqual((existing.users, existing.use_extra_user, existing.use_fake_user), (1, True, False))
        self.assertEqual(existing.flag_writes, [])

    def test_library_admission_refuses_protected_wrong_path_flags_and_readers_without_mutation(self):
        for fault in ("protected", "path", "relative", "fake", "extra", "users", "foreign reader", "linked reader"):
            with self.subTest(fault=fault):
                bpy = native_adapter()
                bpy.types = NS(Library=LibraryID)
                reader = bpy.data.add("objects")
                lib = LibraryID("controlled.blend")
                if fault == "protected": bpy.data.libraries.append(lib)
                owner = frozen._Owner(bpy)
                if fault != "protected": bpy.data.libraries.append(lib)
                if fault == "fake": lib.use_fake_user = True
                if fault == "extra": lib.use_extra_user = False
                if fault == "users": lib.users = 2
                if fault == "foreign reader": bpy.data.references[lib] = {reader}
                if fault == "linked reader": reader.library = lib
                if fault == "relative": lib.filepath = "controlled.blend"
                expected_path = Path("other.blend") if fault == "path" else Path(lib.filepath)
                lib.flag_writes.clear()
                registered = {kind: dict(values) for kind, values in owner.owned.items()}
                with self.assertRaises(RuntimeError): owner.add_library(lib, expected_path)
                self.assertEqual(owner.owned, registered)
                self.assertEqual(bpy.data.events, [])
                self.assertEqual(lib.flag_writes, [])

    def test_registered_library_requalification_refuses_drift_before_any_delete_or_flag_write(self):
        for fault in ("path", "fake", "extra", "users", "foreign reader", "linked reader", "uid"):
            with self.subTest(fault=fault):
                bpy = native_adapter()
                bpy.types = NS(Library=LibraryID)
                reader = bpy.data.add("objects")
                owner = frozen._Owner(bpy)
                lib = LibraryID("controlled.blend")
                bpy.data.libraries.append(lib)
                owner.add_library(lib, Path(lib.filepath))
                owned_mesh = owner.add("meshes", bpy.data.add("meshes"))
                if fault == "path": lib.filepath = str(Path("other.blend").resolve())
                if fault == "fake": lib.use_fake_user = True
                if fault == "extra": lib.use_extra_user = False
                if fault == "users": lib.users = 2
                if fault == "foreign reader": bpy.data.references[lib] = {reader}
                if fault == "linked reader": reader.library = lib
                if fault == "uid": lib.session_uid += 1
                lib.flag_writes.clear()
                with self.assertRaises(RuntimeError): owner.close()
                self.assertEqual(bpy.data.events, [])
                self.assertEqual(lib.flag_writes, [])
                self.assertIn(owned_mesh, bpy.data.meshes)
                self.assertIn(lib, bpy.data.libraries)
                self.assertFalse(owner.closed)

    def test_add_refuses_protected_duplicate_and_unregistered_rna(self):
        bpy = native_adapter()
        protected = bpy.data.add("meshes")
        owner = frozen._Owner(bpy)
        for kind, value in (("meshes", protected), ("meshes", ID()), ("unknown", ID())):
            with self.subTest(kind=kind), self.assertRaises(RuntimeError):
                owner.add(kind, value)
        mesh = bpy.data.add("meshes")
        self.assertIs(owner.add("meshes", mesh), mesh)
        with self.assertRaises(RuntimeError):
            owner.add("meshes", mesh)

    def test_unknown_missing_and_replaced_main_ids_refuse_before_deletion(self):
        for fault in ("unknown", "missing", "replacement"):
            with self.subTest(fault=fault):
                bpy = native_adapter()
                source = bpy.data.add("meshes")
                owner = frozen._Owner(bpy)
                if fault == "unknown":
                    bpy.data.add("meshes")
                else:
                    bpy.data.meshes.clear()
                    if fault == "replacement":
                        bpy.data.add("meshes", pointer=source.pointer)
                with self.assertRaises(RuntimeError):
                    owner.close()
                self.assertFalse(bpy.data.events)
                self.assertFalse(owner.closed)

    def test_context_and_foreign_incoming_owners_refuse_before_mutation(self):
        for fault in ("context", "foreign owner"):
            with self.subTest(fault=fault):
                bpy = native_adapter()
                source = bpy.data.add("objects")
                owner = frozen._Owner(bpy)
                target = owner.add("meshes", bpy.data.add("meshes"))
                if fault == "context":
                    bpy.context.scene = ID()
                else:
                    bpy.data.references[target] = {source}
                with self.assertRaises(RuntimeError):
                    owner.close()
                self.assertFalse(bpy.data.events)

    def test_outgoing_dependencies_admit_only_original_clean_packed_images(self):
        for valid in (True, False):
            with self.subTest(valid=valid):
                bpy = native_adapter()
                image = bpy.data.add("images", source="FILE", packed_file=object(), is_dirty=not valid)
                owner = frozen._Owner(bpy)
                material = owner.add("materials", bpy.data.add("materials"))
                bpy.data.references[image] = {material}
                if valid:
                    owner.preflight()
                else:
                    with self.assertRaisesRegex(RuntimeError, "external native dependency"):
                        owner.preflight()
                self.assertFalse(bpy.data.events)

    def test_owned_fake_flags_and_appended_image_flags_cannot_drift(self):
        bpy = native_adapter()
        owner = frozen._Owner(bpy)
        mesh = owner.add("meshes", bpy.data.add("meshes"))
        mesh.use_fake_user = True
        with self.assertRaisesRegex(RuntimeError, "fake user"):
            owner.preflight()
        mesh.use_fake_user = False
        image = owner.add("images", bpy.data.add("images", use_fake_user=True))
        owner.preflight()
        image.use_fake_user = False
        with self.assertRaisesRegex(RuntimeError, "image ownership flags"):
            owner.preflight()
        image.use_fake_user = True
        image.use_extra_user = True
        with self.assertRaisesRegex(RuntimeError, "non-Scene ID.*extra user"):
            owner.preflight()

    def test_non_scene_extra_user_refuses_before_partial_object_mesh_cleanup(self):
        def fixture():
            bpy = native_adapter()
            owner = frozen._Owner(bpy)
            mesh = owner.add("meshes", bpy.data.add("meshes", users=2, use_extra_user=True))
            ob = owner.add("objects", bpy.data.add("objects", users=0, data=mesh))
            bpy.data.references[mesh] = {ob}
            remove = bpy.data.objects.remove
            def remove_object(value, *, do_unlink):
                remove(value, do_unlink=do_unlink)
                mesh.users -= 1  # Controlled single Object -> Mesh reference release.
                bpy.data.references[mesh].remove(value)
            bpy.data.objects.remove = remove_object
            return bpy, owner, ob, mesh

        # Causal negative control: execute the current production preflight with
        # only its named extra-user require removed, not a rewritten owner model.
        source = textwrap.dedent(inspect.getsource(frozen._Owner.preflight))
        parsed = ast.parse(source)
        function = parsed.body[0]
        guards = [statement for statement in function.body
                  if isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call)
                  and isinstance(statement.value.func, ast.Name)
                  and statement.value.func.id == "require"
                  and any(isinstance(arg, ast.Constant) and arg.value ==
                          "Frozen non-Scene ID has an unqualified extra user"
                          for arg in statement.value.args)]
        self.assertEqual(len(guards), 1, "Extra-user negative control must remove exactly one named guard")
        function.body.remove(guards[0])
        namespace = {}
        exec(compile(parsed, "<controlled-production-preflight-without-extra-user-guard>", "exec"),
             vars(frozen), namespace)
        old_preflight = namespace[function.name]
        bpy, owner, ob, mesh = fixture()
        old_preflight(owner)  # The uncontrolled extra user was otherwise admitted.
        with patch.object(frozen._Owner, "preflight", old_preflight):
            with self.assertRaisesRegex(RuntimeError, "retained users.*meshes"):
                owner.close()
        self.assertEqual(bpy.data.events, [("remove", "objects", ob, False)])
        self.assertEqual((mesh.users, mesh.use_extra_user), (1, True))

        bpy, owner, ob, mesh = fixture()
        registered = {kind: dict(values) for kind, values in owner.owned.items()}
        with self.assertRaisesRegex(RuntimeError, "non-Scene ID.*extra user"):
            owner.close()
        self.assertFalse(bpy.data.events)
        self.assertEqual(owner.owned, registered)
        self.assertEqual((mesh.users, mesh.use_extra_user), (2, True))
        self.assertIn(ob, bpy.data.objects)
        self.assertIn(mesh, bpy.data.meshes)
        self.assertFalse(owner.closed)

    def test_cleanup_failure_retains_registration_and_exact_close_is_idempotent(self):
        bpy = native_adapter()
        source = bpy.data.add("meshes")
        owner = frozen._Owner(bpy)
        owned = owner.add("meshes", bpy.data.add("meshes", users=1))
        with self.assertRaisesRegex(RuntimeError, "retained users"):
            owner.close()
        self.assertFalse(owner.closed)
        self.assertFalse(bpy.data.events)
        self.assertIn(owned.pointer, owner.owned["meshes"])
        owned.users = 0
        result = owner.close()
        self.assertTrue(result["complete"] and result["all_main_ids_users_and_incoming_exact"])
        self.assertEqual(list(bpy.data.meshes), [source])
        self.assertEqual(bpy.data.events, [("remove", "meshes", owned, False)])
        self.assertTrue(owner.close()["already_closed"])
        with self.assertRaisesRegex(RuntimeError, "closed"):
            owner.preflight()


class FileBoundaryTests(unittest.TestCase):
    def test_committed_loader_verifies_stale_matrices_current_updates_owned_layer_first(self):
        reference = "4ddf6bf3912abb72c0870ec7cc3dd897bd142483"
        root = Path(__file__).resolve().parents[2]
        relative = "runtime/cataphract-fast-export-20261102/frozen_pose.py"
        source = subprocess.check_output(["git", "-C", str(root), "show", reference + ":" + relative],
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), timeout=20)
        historical_class = next(value for value in ast.parse(source).body
                                if isinstance(value, ast.ClassDef) and value.name == "FrozenPoseLoader")
        function = next(value for value in historical_class.body
                        if isinstance(value, ast.FunctionDef) and value.name == "load")
        namespace = {}
        exec(compile(ast.Module(body=[function], type_ignores=[]), reference + ":" + relative, "exec"),
             vars(frozen), namespace)
        for reader, historical in ((namespace["load"], True), (frozen.FrozenPoseLoader.load, False)):
            with self.subTest(historical=historical):
                events, override = [], []
                identity = [[1., 0., 0., 0.], [0., 1., 0., 0.], [0., 0., 1., 0.], [0., 0., 0., 1.]]
                objects = [ID("mesh " + str(i), type="MESH", data=ID(materials=[]),
                              material_slots=[], location=(i + 1., 0., 0.),
                              matrix_world=json.loads(frozen.canonical(identity))) for i in range(2)]
                expected_matrices = {}
                for ob in objects:
                    value = json.loads(frozen.canonical(identity))
                    value[0][3] = ob.location[0]
                    expected_matrices[ob.name] = value
                world = ID("world", node_tree=None)
                layer = object()
                scene = ID("appended scene", collection=NS(children=[]), objects=objects,
                           world=world, view_layers=[layer])
                target = NS(scenes=[], materials=[])
                class Append:
                    def __enter__(self): return NS(scenes=[scene.name], materials=[]), target
                    def __exit__(self, exc_type, exc, tb):
                        if exc_type is None:
                            target.scenes[:] = [scene]
                            libraries.append(ID("source Library", filepath=str(Path("controlled.blend").resolve()),
                                                users=1, use_extra_user=True))
                        return False
                class Libraries(list):
                    def load(self, path, *, link): return Append()
                libraries = Libraries()
                @contextmanager
                def owned_override(**values):
                    self.assertEqual(values, dict(scene=scene, view_layer=layer))
                    override.append(values)
                    try: yield
                    finally: override.pop()
                def update():
                    self.assertEqual(override, [dict(scene=scene, view_layer=layer)])
                    events.append("owned layer update")
                    for ob in objects:
                        ob.matrix_world = json.loads(frozen.canonical(expected_matrices[ob.name]))
                def read_fields(bpy, np, received):
                    self.assertIs(received, scene)
                    events.append("strict matrix witness")
                    return dict(matrices={ob.name: ob.matrix_world for ob in objects})
                loader = object.__new__(frozen.FrozenPoseLoader)
                loader.scene, loader.path, loader.np, loader.active_case = None, Path("controlled.blend"), None, "A"
                loader.expected = dict(scene_name=scene.name, material_names=[],
                                       case_fields=dict(A=dict(matrices=expected_matrices)))
                loader.materials = {}
                loader.owner = NS(add=lambda kind, value: value, add_library=lambda value, path: value,
                                  before=dict(libraries={}),
                                  preflight=lambda: events.append("owner preflight"))
                loader.bpy = NS(data=NS(libraries=libraries), context=NS(
                    temp_override=owned_override, view_layer=NS(update=update)))
                with patch.object(frozen, "scene_fields", read_fields):
                    if historical:
                        with self.assertRaisesRegex(RuntimeError, "roundtrip changed exact fields"):
                            reader(loader)
                        self.assertEqual(events, ["owner preflight", "strict matrix witness"])
                    else:
                        self.assertIs(reader(loader), scene)
                        self.assertEqual(events, ["owned layer update", "owner preflight", "strict matrix witness"])
                        self.assertEqual([ob.location for ob in objects], [(1., 0., 0.), (2., 0., 0.)])

    def test_loader_verify_keeps_strict_error_and_detached_full_witness_before_cleanup(self):
        expected = dict(objects=dict(mesh=dict(matrix=[[1.0]], uv=dict(sha256="original UV"))),
                        materials=dict(shader=dict(roughness=.7)), images=dict(packed_sha256="original image"),
                        policy=dict(samples=64), custom=dict(cycles={}))
        actual = json.loads(frozen.canonical(expected))
        actual["objects"]["mesh"]["matrix"][0][0] += 1e-12
        first_expected, first_actual = json.loads(frozen.canonical(expected)), json.loads(frozen.canonical(actual))
        loader = object.__new__(frozen.FrozenPoseLoader)
        loader.scene, loader.bpy, loader.np, loader.active_case = object(), object(), None, "A"
        loader.expected = dict(case_fields=dict(A=expected))
        loader.owner = Mock()
        with patch.object(frozen, "scene_fields", return_value=actual) as read_fields:
            with self.assertRaisesRegex(RuntimeError, "^Native frozen-pose roundtrip changed exact fields$") as caught:
                loader.verify()
        loader.owner.preflight.assert_called_once()
        read_fields.assert_called_once_with(loader.bpy, None, loader.scene)
        loader.owner.close.assert_not_called()
        error = caught.exception
        self.assertIs(type(error), RuntimeError)
        self.assertEqual(error.diagnostic["stage"], "frozen_native_roundtrip")
        self.assertEqual(error.diagnostic["case"], "A")
        difference = error.diagnostic["difference"]
        self.assertEqual(difference["difference_count"], 1)
        self.assertEqual(difference["records"][0]["path"], ["objects", "mesh", "matrix", 0, 0])
        self.assertFalse(difference["truncated"])
        self.assertLessEqual(len(json.dumps(error.diagnostic).encode("utf-8")), 64 * 1024)
        self.assertEqual(error.witness["expected"], first_expected)
        self.assertEqual(error.witness["actual"], first_actual)
        self.assertEqual(json.loads(frozen.canonical(error.witness)), error.witness)
        self.assertEqual(expected, first_expected)
        self.assertEqual(actual, first_actual)
        before_cleanup = frozen.canonical(error.witness)
        def cleanup():
            expected["objects"]["mesh"]["matrix"][0][0] = -999
            actual["materials"]["shader"]["roughness"] = -999
            return dict(complete=True)
        loader.owner.close.side_effect = cleanup
        self.assertTrue(loader.close()["complete"])
        self.assertEqual(frozen.canonical(error.witness), before_cleanup)
        self.assertEqual(error.witness["expected"], first_expected)
        self.assertEqual(error.witness["actual"], first_actual)

    def test_loader_verify_equal_fields_keeps_existing_success_and_preflight_boundary(self):
        loader = object.__new__(frozen.FrozenPoseLoader)
        fields = dict(custom=dict(cycles={}), objects=dict(mesh=dict(uv="exact")))
        loader.scene, loader.bpy, loader.np, loader.active_case = object(), object(), None, "A"
        loader.expected, loader.owner = dict(case_fields=dict(A=fields)), Mock()
        with patch.object(frozen, "scene_fields", return_value=json.loads(frozen.canonical(fields))) as read_fields:
            self.assertEqual(loader.verify(), dict(complete=True, native_fields_exact=True,
                closed_native_dependencies=True, source_hash_exact=True, quality_equivalence_verified=False))
            loader.owner.preflight.side_effect = RuntimeError("controlled foreign owner")
            with self.assertRaisesRegex(RuntimeError, "foreign owner"):
                loader.verify()
        self.assertEqual(read_fields.call_count, 1)
        loader.owner.close.assert_not_called()

    def test_committed_loader_append_alias_pollutes_receipt_current_copy_preserves_strings(self):
        reference = "eacef5030c43e298ed02edda9046e173ce6a7f7b"
        root = Path(__file__).resolve().parents[2]
        relative = "runtime/cataphract-fast-export-20261102/frozen_pose.py"
        source = subprocess.check_output(["git", "-C", str(root), "show", reference + ":" + relative],
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), timeout=20)
        historical_class = next(value for value in ast.parse(source).body
                                if isinstance(value, ast.ClassDef) and value.name == "FrozenPoseLoader")
        functions = [value for value in historical_class.body
                     if isinstance(value, ast.FunctionDef) and value.name == "load"]
        self.assertEqual(len(functions), 1)
        namespace = {}
        exec(compile(ast.Module(body=functions, type_ignores=[]), reference + ":" + relative, "exec"),
             vars(frozen), namespace)

        class ControlledStop(RuntimeError):
            """Stop after library exit, before native graph registration/emulation."""

        class Material(ID):
            pass

        for reader, historical in ((namespace["load"], True), (frozen.FrozenPoseLoader.load, False)):
            with self.subTest(historical=historical):
                original_names = ["material A", "material B"]
                expected = dict(scene_name="owned scene", material_names=original_names)
                before = frozen.canonical(expected)
                materials = [Material(name) for name in original_names]
                native_scene = ID("appended scene")
                target = NS(scenes=[], materials=[])
                events = []

                class LibraryAppend:
                    def __enter__(self):
                        events.append("enter")
                        return NS(scenes=["owned scene"], materials=["material A", "material B"]), target
                    def __exit__(self, exc_type, exc, tb):
                        if exc_type is None:
                            events.append("native in-place replacement")
                            target.materials[:] = materials
                            target.scenes[:] = [native_scene]
                            libraries.append(LibraryID("controlled.blend"))
                        return False

                class Libraries(list):
                    def load(self, path, *, link): return LibraryAppend()

                libraries = Libraries()

                def add(kind, value):
                    events.append(("first registration", kind, value))
                    raise ControlledStop("append boundary reached")

                loader = object.__new__(frozen.FrozenPoseLoader)
                loader.scene, loader.path, loader.expected = None, Path("controlled.blend"), expected
                loader.owner = NS(add=add, add_library=lambda value, path: value,
                                  before=dict(libraries={}))
                loader.bpy = NS(data=NS(libraries=libraries))
                with self.assertRaises(ControlledStop):
                    reader(loader)
                self.assertEqual(events, ["enter", "native in-place replacement",
                                          ("first registration", "scenes", native_scene)])
                self.assertEqual(target.materials, materials)
                self.assertIs(loader.expected["material_names"], original_names)
                if historical:
                    self.assertIs(target.materials, original_names)
                    self.assertIs(expected["material_names"][0], materials[0])
                    with self.assertRaisesRegex(TypeError, "Material"):
                        frozen.canonical(expected)
                else:
                    self.assertIsNot(target.materials, original_names)
                    self.assertEqual(original_names, ["material A", "material B"])
                    self.assertEqual(frozen.canonical(expected), before)

    def test_writer_rejects_existing_outside_and_wrong_extension_before_native_calls(self):
        builder = object.__new__(frozen.FrozenPoseBuilder)
        builder.built = True
        builder.owner = Mock()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            existing = root / "existing.blend"
            existing.write_bytes(b"preserve")
            with patch.object(frozen, "WORK_ROOT", root):
                for path in (existing, root / "wrong.txt", root.parent / "foreign.blend"):
                    with self.subTest(path=path), self.assertRaises(RuntimeError):
                        builder.write(path)
            self.assertEqual(existing.read_bytes(), b"preserve")
        builder.owner.preflight.assert_not_called()

    def test_loader_checks_schema_build_and_source_hash_before_owner_or_library_api(self):
        bpy = native_adapter()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "frozen.blend"
            path.write_bytes(b"small source binding witness")
            expected = self.receipt(path, bpy)
            for changes in (dict(schema="other"), dict(native={}),
                            dict(file=dict(bytes=path.stat().st_size, sha256="0" * 64))):
                with self.subTest(changes=changes), patch.object(frozen, "_Owner") as owner:
                    with self.assertRaises(RuntimeError):
                        frozen.FrozenPoseLoader(bpy, None, path, dict(expected, **changes))
                    owner.assert_not_called()
            with patch.object(frozen, "_Owner") as owner:
                loader = frozen.FrozenPoseLoader(bpy, None, path, expected)
                self.assertIsNone(loader.scene)
                owner.assert_called_once_with(bpy)

    @staticmethod
    def receipt(path, bpy):
        return dict(schema="cat-frozen-pose-input/1", native=frozen.native_version(bpy),
                    file=dict(bytes=path.stat().st_size, sha256=hashlib.sha256(path.read_bytes()).hexdigest()),
                    active_case="A")

    def test_missing_empty_size_mismatch_and_capped_input_refuse_without_large_files(self):
        bpy = native_adapter()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "frozen.blend"
            path.write_bytes(b"four")
            expected = self.receipt(path, bpy)
            for size in (0, 3, 5):
                bad = dict(expected, file=dict(expected["file"], bytes=size))
                with self.subTest(size=size), patch.object(frozen, "_Owner") as owner:
                    with self.assertRaises(RuntimeError):
                        frozen.FrozenPoseLoader(bpy, None, path, bad)
                    owner.assert_not_called()
            with patch.object(frozen, "MAX_INPUT_BYTES", 3), patch.object(frozen, "_Owner") as owner:
                with self.assertRaises(RuntimeError):
                    frozen.FrozenPoseLoader(bpy, None, path, expected)
                owner.assert_not_called()
            path.unlink()
            with patch.object(frozen, "_Owner") as owner, self.assertRaises(RuntimeError):
                frozen.FrozenPoseLoader(bpy, None, path, expected)
            owner.assert_not_called()

    def test_numeric_receipts_and_custom_values_are_bounded_and_finite(self):
        with self.assertRaisesRegex(RuntimeError, "numeric byte bound"):
            frozen.bounded({"value": "too long"}, limit=2)
        with self.assertRaises((RuntimeError, ValueError)):
            frozen.bounded({"value": float("nan")})
        with self.assertRaisesRegex(RuntimeError, "Nonfinite"):
            frozen.primitive(float("inf"))
        with self.assertRaisesRegex(RuntimeError, "4096"):
            frozen._custom_value([0] * 4097, 0)
        with self.assertRaisesRegex(RuntimeError, "depth"):
            frozen._custom_value({}, 9)


class MaterialTests(unittest.TestCase):
    def test_material_preflight_and_native_copy_alias_refuse_without_source_writes(self):
        spec, _ = specification()
        builder = object.__new__(frozen.FrozenPoseBuilder)
        builder.spec, builder.materials, builder.coordinates = spec, {}, {}
        source = ID("source", use_nodes=True, node_tree=tree())
        source.copy = Mock(return_value=ID("copy", node_tree=source.node_tree))
        builder._own = lambda kind, item, semantic: item
        self.assertIsNone(builder._material(None))
        with patch.object(source, "animation_data", object()), self.assertRaisesRegex(RuntimeError, "animation"):
            builder._material(source)
        source.copy.assert_not_called()
        with self.assertRaisesRegex(RuntimeError, "aliases protected graph"):
            builder._material(source)
        self.assertEqual(source.name, "source")
        self.assertEqual(builder.materials, {})

    def test_material_copy_remaps_only_owned_coordinate_and_reuses_known_copy(self):
        spec, _ = specification()
        original_coordinate = spec.coordinates[0]
        copied_coordinate = ID("owned coordinate")
        original_node, copied_node = node("TEX_COORD"), node("TEX_COORD")
        original_node.object, copied_node.object = original_coordinate, original_coordinate
        original_node.as_pointer, copied_node.as_pointer = lambda: 500, lambda: 501
        original_tree, copied_tree = tree(original_node), tree(copied_node)
        source = ID("source", use_nodes=True, node_tree=original_tree)
        copied = ID("owned material", node_tree=copied_tree)
        source.copy = Mock(return_value=copied)
        builder = object.__new__(frozen.FrozenPoseBuilder)
        builder.spec, builder.materials = spec, {}
        builder.coordinates = {original_coordinate.pointer: copied_coordinate}
        builder._own = lambda kind, value, semantic: value
        def semantic_receipt(value, aliases):
            return {"coordinate": aliases[value.nodes[0].object.pointer]}
        with patch.object(frozen, "_tree", semantic_receipt):
            self.assertIs(builder._material(source), copied)
            self.assertIs(builder._material(source), copied)
        source.copy.assert_called_once()
        self.assertIs(original_node.object, original_coordinate)
        self.assertIs(copied_node.object, copied_coordinate)

    def test_activate_declared_owned_cases_preserves_source_and_none_material_binding(self):
        source = ID("source", material_slots=[NS(link="DATA", material=ID("source material"))])
        copied = ID("owned", material_slots=[NS(link="DATA", material=ID("old owned material"))])
        omitted = ID("omitted", material_slots=[])
        scene = NS(view_layers=[object()])
        builder = object.__new__(frozen.FrozenPoseBuilder)
        builder.built, builder.scene = True, scene
        builder.owner = Mock()
        builder.objects, builder.materials = {1: copied, 2: omitted}, {}
        builder.cases = {"A": (dict(object=copied.name, materials=[None], visible_camera=False),)}
        update = Mock()
        builder.bpy = NS(context=NS(temp_override=lambda **kwargs: nullcontext(),
                                   view_layer=NS(update=update)))
        self.assertEqual(builder.activate("A"), "A")
        self.assertIsNone(copied.material_slots[0].material)
        self.assertEqual(copied.material_slots[0].link, "OBJECT")
        self.assertFalse(copied.hide_render or copied.visible_camera)
        self.assertTrue(omitted.hide_render)
        self.assertFalse(omitted.visible_camera)
        self.assertEqual(source.material_slots[0].link, "DATA")
        builder.owner.preflight.assert_called_once()
        update.assert_called_once()

    def test_loader_activation_uses_owned_material_map_despite_global_name_collision(self):
        owned_material, foreign_material = ID("same name"), ID("same name")
        original = ID("prior material")
        slot = NS(link="DATA", material=original)
        mesh = ID("loaded mesh", type="MESH", material_slots=[slot],
                  hide_render=True, visible_camera=False)
        update = Mock()
        loader = object.__new__(frozen.FrozenPoseLoader)
        loader.scene = NS(objects=[mesh], view_layers=[object()])
        loader.materials = {owned_material.name: owned_material}
        loader.expected = dict(cases={"A": [dict(object=mesh.name,
            materials=[owned_material.name], visible_camera=True)]})
        loader.owner = Mock()
        global_materials = Mock()
        global_materials.__getitem__ = Mock(return_value=foreign_material)
        loader.bpy = NS(data=NS(materials=global_materials),
                        context=NS(temp_override=lambda **kwargs: nullcontext(),
                                   view_layer=NS(update=update)))
        self.assertEqual(loader.activate("A"), "A")
        self.assertIs(slot.material, owned_material)
        self.assertIsNot(slot.material, foreign_material)
        global_materials.__getitem__.assert_not_called()
        loader.owner.preflight.assert_called_once()
        self.assertEqual(slot.link, "OBJECT")
        self.assertTrue(mesh.visible_camera)
        self.assertFalse(mesh.hide_render)

        slot.link, slot.material = "DATA", original
        mesh.hide_render, mesh.visible_camera = True, False
        loader.owner.preflight.side_effect = RuntimeError("controlled foreign dependency")
        with self.assertRaisesRegex(RuntimeError, "foreign dependency"):
            loader.activate("A")
        self.assertEqual(slot.link, "DATA")
        self.assertIs(slot.material, original)
        self.assertTrue(mesh.hide_render)
        self.assertFalse(mesh.visible_camera)
        self.assertEqual(update.call_count, 1)


if __name__ == "__main__":
    unittest.main()
