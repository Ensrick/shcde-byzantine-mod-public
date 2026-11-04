"""Pure controls for the finite GPU scheduling probe; never launches Blender.

Tiny arrays and a weak-reference renderer exercise admission, source isolation,
field validation and retention. These are not GPU, shader or performance proof.
"""
import ast
import argparse
import copy
from contextlib import contextmanager, nullcontext
from datetime import datetime, timezone
import gc
import hashlib
import inspect
import json
import linecache
from pathlib import Path
import subprocess
import sys
import tempfile
from types import MappingProxyType, SimpleNamespace as NS
import unittest
from unittest.mock import patch
import weakref

import numpy as np

from buffers import NativeFields
import gpu_queue_probe as subject


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FACTOR = "CYCLES_CONCURRENT_STATES_FACTOR"
SMALL = (3, 2)
REFUSAL = (ValueError, RuntimeError, TypeError)


def tiny_fields(marker=0., *, extent=SMALL):
    width, height = extent
    rgba = np.empty((height, width, 4), np.float32)
    rgba[..., :3] = .25 + marker
    rgba[..., 3] = 1.
    return NativeFields(rgba, np.full((height, width), 3., np.float32),
                        np.ones((height, width), np.float32),
                        np.full((height, width), .25, np.float32))


def primitive(value):
    if isinstance(value, dict):
        return all(isinstance(k, str) and primitive(v) for k, v in value.items())
    if isinstance(value, (tuple, list)):
        return all(primitive(v) for v in value)
    return value is None or type(value) in (bool, int, float, str)


class FactorContract(unittest.TestCase):
    def test_exact_quarter_and_unset_default_are_read_only(self):
        for mode, raw in (("quarter", "0.25"), ("default", None)):
            env = {"UNRELATED": "preserve"}
            if raw is not None:
                env[FACTOR] = raw
            before = dict(env)
            with self.subTest(mode=mode):
                subject.factor_contract(mode, MappingProxyType(env), raw)
                self.assertEqual(env, before)

    def test_mode_and_entry_value_must_match_exactly(self):
        cases = (("quarter", None), ("default", "0.25"),
                 ("quarter", ".25"), ("quarter", "0.250"),
                 ("quarter", "0.0625"), ("quarter", "1"),
                 ("default", ""), ("unknown", None))
        for mode, raw in cases:
            env = {} if raw is None else {FACTOR: raw}
            with self.subTest(mode=mode, raw=raw), self.assertRaises(REFUSAL):
                subject.factor_contract(mode, MappingProxyType(env), raw)

    def test_environment_drift_since_import_is_rejected_without_mutation(self):
        for mode, raw, imported in (("quarter", "0.25", None),
                                    ("default", None, "0.25"),
                                    ("quarter", "0.25", "0.0625")):
            env = {} if raw is None else {FACTOR: raw}
            before = dict(env)
            with self.subTest(mode=mode, imported=imported), self.assertRaises(REFUSAL):
                subject.factor_contract(mode, MappingProxyType(env), imported)
            self.assertEqual(env, before)


class StartContract(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 11, 3, 19, tzinfo=timezone.utc).timestamp()
        self.token = dict(schema="cat-fast-pilot-start/1", pid=23, supervisorPid=17,
                          jobCommitLimitBytes=8 * 2**30,
                          issuedUtc=datetime.fromtimestamp(self.now - 10, timezone.utc).isoformat())
        self.job = dict(inAnyJob=True, memoryLimitsKnown=True,
                        jobMemoryLimitEnabled=True, jobMemoryLimit=8 * 2**30)

    def validate(self, token=None, job=None, now=None):
        return subject.validate_start(self.token if token is None else token, 23, 17,
                                      self.job if job is None else job,
                                      self.now if now is None else now)

    def test_exact_actual_eight_gib_and_bounded_smaller_job(self):
        self.assertEqual(self.validate(), 8 * 2**30)
        token, job = copy.deepcopy(self.token), dict(self.job)
        token["jobCommitLimitBytes"] = job["jobMemoryLimit"] = 2**30
        self.assertEqual(self.validate(token, job), 2**30)

    def test_identity_schema_and_integer_budget_refuse(self):
        for key, value in (("schema", "foreign/1"), ("pid", 24),
                           ("pid", 23.), ("supervisorPid", 18),
                           ("jobCommitLimitBytes", True), ("jobCommitLimitBytes", 0),
                           ("jobCommitLimitBytes", 8 * 2**30 + 1)):
            token = dict(self.token, **{key: value})
            with self.subTest(key=key, value=value), self.assertRaises(REFUSAL):
                self.validate(token)

    def test_matching_enabled_actual_job_is_required(self):
        for changed in (dict(jobMemoryLimitEnabled=False),
                        dict(jobMemoryLimit=8 * 2**30 - 1)):
            with self.subTest(changed=changed), self.assertRaises(REFUSAL):
                self.validate(job=dict(self.job, **changed))

    def test_freshness_boundaries_and_future_token(self):
        issued = datetime.fromisoformat(self.token["issuedUtc"]).timestamp()
        self.assertEqual(self.validate(now=issued), 8 * 2**30)
        self.assertEqual(self.validate(now=issued + 600), 8 * 2**30)
        for now in (issued - .001, issued + 600.001):
            with self.subTest(now=now), self.assertRaises(REFUSAL):
                self.validate(now=now)


class Library:
    """Only the append list resolution boundary is simulated."""
    def __init__(self, materials):
        self.materials, self.calls = materials, []

    def load(self, path, *, link):
        self.calls.append((path, link))
        owner = self

        class Scope:
            def __enter__(self):
                self.dest = NS(materials=[])
                return NS(materials=list(owner.materials)), self.dest

            def __exit__(self, *exc):
                if exc[0] is None:
                    self.dest.materials = [owner.materials[name] for name in self.dest.materials]
                return False

        return Scope()


class AppendIsolation(unittest.TestCase):
    def setUp(self):
        self.material = NS(name="Pinned", use_nodes=True,
                           node_tree=NS(nodes=[NS(type="TEX_COORD", object=None)]))
        self.library = Library({"Pinned": self.material})
        self.bpy = NS(data=NS(filepath="", libraries=self.library, materials={"Pinned": self.material}),
                      context=NS(scene=NS(objects={})))
        source = ROOT / "art/cataphract/production/full_variants_20261028/loadout.py"
        tree = ast.parse(source.read_text(encoding="utf-8"))
        matches = [node for node in tree.body if isinstance(node, ast.FunctionDef)
                   and node.name == "append_materials"]
        self.assertEqual(len(matches), 1)
        self.actual_function = ast.unparse(matches[0])

    def test_exact_existing_function_runs_without_any_module_body(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "isolated_loadout.py"
            path.write_text("raise AssertionError('module body executed')\n"
                            "def unrelated():\n    raise AssertionError('unrelated called')\n"
                            + self.actual_function + "\n", encoding="utf-8")
            function = subject.append_function(path, self.bpy)
            scene = Path(temporary) / "source.blend"
            self.assertEqual(function(scene, ["Pinned"]), [self.material])
            self.assertEqual(self.library.calls, [(str(scene), False)])
            self.assertEqual(function.__name__, "append_materials")
            self.assertEqual(Path(function.__code__.co_filename), path)

    def test_actual_function_missing_name_and_self_append_paths(self):
        source = ROOT / "art/cataphract/production/full_variants_20261028/loadout.py"
        function = subject.append_function(source, self.bpy)
        with self.assertRaises(AssertionError):
            function(Path("missing.blend"), ["Absent"])
        self.library.calls.clear()
        scene = Path("owned_same_source.blend").resolve()
        self.bpy.data.filepath = str(scene)
        self.assertEqual(function(scene, ["Pinned"]), [self.material])
        self.assertEqual(self.library.calls, [])

    def test_missing_or_ambiguous_append_function_refuses_without_execution(self):
        for source in ("raise AssertionError('module executed')\n",
                       self.actual_function + "\n" + self.actual_function + "\n"):
            with self.subTest(duplicate="def append_materials" in source), \
                    tempfile.TemporaryDirectory() as temporary:
                path = Path(temporary) / "unqualified_loadout.py"
                path.write_text(source, encoding="utf-8")
                with self.assertRaises(REFUSAL):
                    subject.append_function(path, self.bpy)
        self.assertEqual(self.library.calls, [])


class FieldContract(unittest.TestCase):
    def test_tiny_native_fields_are_primitive_read_only_metadata(self):
        fields = tiny_fields()
        before = [x.copy() for x in fields]
        record = subject.frame_record(fields, np, extent=SMALL)
        self.assertTrue(primitive(record))
        for old, actual in zip(before, fields):
            np.testing.assert_array_equal(old, actual)

    def test_shape_dtype_and_plain_tuple_refuse(self):
        fields = tiny_fields()
        cases = [tuple(fields), fields._replace(rgba=fields.rgba[..., :3]),
                 fields._replace(aid=fields.aid[..., None]),
                 fields._replace(team=np.zeros((3, 2), np.float32)),
                 fields._replace(weight=fields.weight.astype(np.float64))]
        for index, invalid in enumerate(cases):
            with self.subTest(case=index), self.assertRaises(REFUSAL):
                subject.frame_record(invalid, np, extent=SMALL)

    def test_each_field_rejects_nonfinite_values(self):
        for name in NativeFields._fields:
            fields = tiny_fields()
            changed = getattr(fields, name).copy()
            changed.flat[0] = np.nan if name in ("rgba", "aid") else np.inf
            with self.subTest(field=name), self.assertRaises(REFUSAL):
                subject.frame_record(fields._replace(**{name: changed}), np, extent=SMALL)

    def test_alpha_and_coverage_outside_unit_interval_refuse(self):
        for name, bad in (("rgba", -.01), ("rgba", 1.01),
                          ("weight", -.01), ("weight", 1.01)):
            fields = tiny_fields()
            changed = getattr(fields, name).copy()
            if name == "rgba":
                changed[..., 3] = bad
            else:
                changed[...] = bad
            with self.subTest(field=name, bad=bad), self.assertRaises(REFUSAL):
                subject.frame_record(fields._replace(**{name: changed}), np, extent=SMALL)


class WeakRenderer:
    def __init__(self, markers=(.5, .125, .125), *, fail_at=None):
        self.markers, self.fail_at = markers, fail_at
        self.calls = 0
        self.refs, self.live_before = [], []

    def render(self):
        gc.collect()
        self.live_before.append([sum(ref() is not None for ref in frame) for frame in self.refs])
        self.calls += 1
        if self.calls == self.fail_at:
            raise RuntimeError("controlled render failure")
        fields = tiny_fields(self.markers[self.calls - 1])
        self.refs.append([weakref.ref(value) for value in fields])
        return fields, dict(sequence=self.calls, seconds=.001 * self.calls,
                            render_calls=1, finish_calls=1, errors=[])


class ThreeJobs(unittest.TestCase):
    def test_warmup_then_last_two_repeat_without_archive_or_extra_frames(self):
        manager, emitted = WeakRenderer(), []
        with patch.object(np, "savez", side_effect=AssertionError("archive inside run_frames")), \
                patch.object(np, "savez_compressed", side_effect=AssertionError("archive inside run_frames")):
            last, rows, repeat = subject.run_frames(manager, np, emitted.append, extent=SMALL)
        self.assertEqual(manager.calls, 3)
        self.assertEqual([row["label"] for row in rows], ["warmup", "repeat_0", "repeat_1"])
        self.assertEqual(emitted, rows)
        self.assertTrue(primitive(rows) and primitive(repeat))
        self.assertEqual(set(repeat), set(NativeFields._fields))
        self.assertTrue(all(row["bit_changes"] == 0 and row["max_abs"] == 0 for row in repeat.values()))
        np.testing.assert_array_equal(last.rgba[..., 0], np.full((2, 3), .375, np.float32))
        self.assertEqual(manager.live_before[1], [0])
        self.assertEqual(manager.live_before[2], [0, 4])
        gc.collect()
        self.assertTrue(all(ref() is None for refs in manager.refs[:2] for ref in refs))
        self.assertTrue(all(ref() is not None for ref in manager.refs[2]))

    def test_repeat_compares_measured_jobs_and_reports_real_differences(self):
        last, rows, repeat = subject.run_frames(WeakRenderer((.5, 0., .125)), np,
                                                lambda row: None, extent=SMALL)
        self.assertGreater(repeat["rgba"]["bit_changes"], 0)
        self.assertAlmostEqual(repeat["rgba"]["max_abs"], .125)
        self.assertTrue(all(repeat[name]["bit_changes"] == 0
                            for name in ("aid", "weight", "team")))

    def test_render_failure_stops_without_retry_or_archive(self):
        for failed_job in (1, 2, 3):
            manager, emitted = WeakRenderer(fail_at=failed_job), []
            with self.subTest(job=failed_job), self.assertRaisesRegex(RuntimeError, "controlled render failure"):
                subject.run_frames(manager, np, emitted.append, extent=SMALL)
            self.assertEqual(manager.calls, failed_job)
            self.assertEqual(len(emitted), failed_job - 1)

    def test_invalid_second_frame_stops_before_third_render(self):
        manager, emitted = WeakRenderer(), []
        original = manager.render

        def render():
            fields, receipt = original()
            if manager.calls == 2:
                fields.team.flat[0] = np.nan
            return fields, receipt

        manager.render = render
        with self.assertRaises(REFUSAL):
            subject.run_frames(manager, np, emitted.append, extent=SMALL)
        self.assertEqual(manager.calls, 2)
        self.assertEqual([row["label"] for row in emitted], ["warmup"])

    def test_evidence_failure_stops_before_further_render_jobs(self):
        manager = WeakRenderer()

        def emit(row):
            raise RuntimeError("controlled evidence failure")

        with self.assertRaisesRegex(RuntimeError, "controlled evidence failure"):
            subject.run_frames(manager, np, emit, extent=SMALL)
        self.assertEqual(manager.calls, 1)


class SourceClosure(unittest.TestCase):
    def test_actual_executed_ast_and_readback_dependencies_are_pinned(self):
        import execution_inputs
        seen = []

        def committed(root, ref, path):
            self.assertEqual(root, ROOT)
            self.assertEqual(ref, "a" * 40)
            seen.append(path)
            return (root / path).read_bytes().replace(b"\r\n", b"\n")

        with patch.object(execution_inputs, "git_blob", side_effect=committed):
            rows = subject.source_pins("a" * 40)
        required = {"gpu_queue_probe.py", "cycles_callback_probe.py", "cycles_readback_probe.py",
                    "cycles_readback.py", "buffers.py", "execution_inputs.py",
                    "variant_materials.py", "native_node_groups.py", "shield_library_cache.py",
                    "system_probe.py", "loadout.py"}
        self.assertTrue(required.issubset({Path(path).name for path in rows}))
        self.assertEqual(set(seen), set(rows))

    def test_compiled_append_source_drift_refuses(self):
        import execution_inputs
        appender = subject.APPENDER.relative_to(ROOT).as_posix()

        def committed(root, ref, path):
            if path == appender:
                return b"changed source closure\n"
            return (root / path).read_bytes().replace(b"\r\n", b"\n")

        with patch.object(execution_inputs, "git_blob", side_effect=committed), \
                self.assertRaises(REFUSAL):
            subject.source_pins("a" * 40)


class ImportGuard(unittest.TestCase):
    def test_import_does_not_start_cli_load_blender_or_actor_modules(self):
        code = ("import sys; sys.argv=['gpu_queue_probe.py','--invalid-never-parse']; "
                "import gpu_queue_probe; "
                "assert 'bpy' not in sys.modules; assert 'loadout' not in sys.modules; "
                "assert 'selective' not in sys.modules")
        result = subprocess.run([sys.executable, "-B", "-c", code], cwd=HERE,
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


class RNAOwner:
    """Supported custom-property owner; no Blender RNA is simulated as proof."""
    def __init__(self, identifier, **attributes):
        self.bl_rna = NS(identifier=identifier, properties=[])
        self.bl_rna.as_pointer = lambda: id(self.bl_rna)
        self.custom = {}
        self.__dict__.update(attributes)

    def items(self):
        return self.custom.items()


class RNAID(RNAOwner):
    def as_pointer(self):
        return id(self)


class UnsupportedImageUser(RNAOwner):
    def __init__(self, tree):
        super().__init__("ImageUser", id_data=tree, items_calls=0)
        values = dict(use_auto_refresh=False, frame_current=1, use_cyclic=False,
                      frame_duration=1, frame_offset=0, frame_start=1,
                      multilayer_layer=0, multilayer_pass=0, multilayer_view=0, tile=0)
        self.__dict__.update(values)
        self.bl_rna.properties = [NS(identifier=name, type="BOOLEAN" if type(value) is bool else "INT")
                                  for name, value in values.items()]

    def items(self):
        self.items_calls += 1
        raise TypeError("bpy_struct.items(): this type doesn't support IDProperties")


class SocketList(list):
    def __getitem__(self, key):
        return next(value for value in self if value.name == key) if isinstance(key, str) else super().__getitem__(key)


def material_boundary():
    """Tiny payloads replace only image-hash admission for caller-path tests."""
    bpy = NS(types=NS(ID=RNAID, ImageUser=UnsupportedImageUser))
    tree = RNAID("ShaderNodeTree", is_embedded_data=True, animation_data=None)
    images, payloads = [], {}
    for suffix in (b"first", b"second"):
        raw = b"\x89PNG\r\n\x1a\n" + b"\0" * 8 + b"\0\0\x04\0\0\0\x04\0" + b"\x08" + suffix
        payloads[hashlib.sha256(raw).hexdigest()] = len(raw)
        images.append(RNAID("Image", library=None, use_fake_user=False, is_dirty=False,
                            source="FILE", packed_files=[NS(packed_file=NS(data=raw))]))
    nodes, image_users = [], []
    image_index = 0
    for kind, count in subject.NODE_COUNTS.items():
        for _ in range(count):
            socket = RNAOwner("NodeSocketFloat", name="Value", is_linked=False)
            node = RNAOwner("ShaderNode", type=kind, mute=False, inputs=SocketList([socket]), outputs=[])
            if kind == "OUTPUT_MATERIAL":
                node.is_active_output, node.target = True, "ALL"
                node.inputs = SocketList([RNAOwner("NodeSocketShader", name=name, is_linked=False)
                                          for name in ("Surface", "Volume", "Displacement")])
            elif kind == "TEX_IMAGE":
                node.image = images[image_index]
                image_index += 1
                node.image_user = UnsupportedImageUser(tree)
                image_users.append(node.image_user)
            elif kind == "TEX_COORD":
                node.object, node.from_instancer = None, False
            elif kind == "NORMAL_MAP":
                node.space, node.uv_map = "TANGENT", "UVMap"
            nodes.append(node)
    tree.nodes = nodes
    material = RNAID("Material", name=subject.MATERIAL, library=None, use_nodes=True,
                     animation_data=None, node_tree=tree)
    return material, images, image_users, bpy, payloads


class ImageUserContract(unittest.TestCase):
    def test_exact_public_image_user_scalars_need_no_items_or_public_scene(self):
        tree = RNAID("ShaderNodeTree")
        owner = UnsupportedImageUser(tree)
        record = subject.image_user_proof(owner, tree, NS(types=NS(ID=RNAID, ImageUser=UnsupportedImageUser)))
        self.assertTrue(primitive(record))
        self.assertEqual(set(record["scalars"]), {p.identifier for p in owner.bl_rna.properties})
        self.assertEqual(record["scalars"]["frame_current"], 1)
        self.assertFalse(record["scene_pointer_exposed"])
        self.assertTrue(record["private_scene_not_inspected"])
        self.assertEqual(owner.items_calls, 0)

    def test_wrong_rna_owner_or_hidden_pointer_refuses_without_items(self):
        for fault in ("identifier", "python_type", "id_data", "scene", "unknown_null", "unknown_id"):
            tree = RNAID("ShaderNodeTree")
            owner = UnsupportedImageUser(tree)
            if fault == "identifier":
                owner.bl_rna.identifier = "NotImageUser"
            elif fault == "python_type":
                owner = RNAOwner("ImageUser", id_data=tree, items_calls=0)
            elif fault == "id_data":
                owner.id_data = RNAID("ForeignTree")
            else:
                name = "scene" if fault == "scene" else "unknown_dependency"
                owner.bl_rna.properties.append(NS(identifier=name, type="POINTER"))
                setattr(owner, name, None if fault == "unknown_null" else RNAID("ForeignID"))
            with self.subTest(fault=fault), self.assertRaises(REFUSAL):
                subject.image_user_proof(owner, tree, NS(types=NS(ID=RNAID, ImageUser=UnsupportedImageUser)))
            self.assertEqual(owner.items_calls, 0)

    def test_known_schema_owner_and_optional_null_scene_are_explicit(self):
        tree = RNAID("ShaderNodeTree")
        owner = UnsupportedImageUser(tree)
        owner.rna_type = owner.bl_rna
        owner.scene = None
        owner.bl_rna.properties += [NS(identifier="rna_type", type="POINTER", is_readonly=True,
                                       fixed_type=NS(identifier="Struct")),
                                    NS(identifier="id_data", type="POINTER"),
                                    NS(identifier="scene", type="POINTER")]
        record = subject.image_user_proof(owner, tree, NS(types=NS(ID=RNAID, ImageUser=UnsupportedImageUser)))
        self.assertTrue(record["scene_pointer_exposed"])
        self.assertEqual(owner.items_calls, 0)
        owner.rna_type = NS(as_pointer=lambda: -1)
        with self.assertRaises(REFUSAL):
            subject.image_user_proof(owner, tree, NS(types=NS(ID=RNAID, ImageUser=UnsupportedImageUser)))


class ImageUserCausalRegression(unittest.TestCase):
    OLD_REF = "f8c0687e109fe73724e2a8be2bb051ce61a64f5f"

    @classmethod
    def setUpClass(cls):
        relative = "runtime/cataphract-fast-export-20261102/gpu_queue_probe.py"
        raw = subprocess.check_output(["git", "show", cls.OLD_REF + ":" + relative], cwd=ROOT,
                                      creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        old = ast.parse(raw.decode())
        functions = [node for node in old.body if isinstance(node, ast.FunctionDef)
                     and node.name == "material_proof"]
        if len(functions) != 1:
            raise AssertionError("Expected exact committed failing material_proof")
        cls.old_node = functions[0]
        cls.old_source_sha256 = hashlib.sha256(raw).hexdigest()
        cls.old_filename = "gpu_queue_probe.py@" + cls.OLD_REF
        linecache.cache[cls.old_filename] = (len(raw), None, raw.decode().splitlines(keepends=True), cls.old_filename)

    @classmethod
    def tearDownClass(cls):
        linecache.cache.pop(cls.old_filename, None)

    def old_function(self, payloads):
        namespace = dict(vars(subject), IMAGES=payloads)
        exec(compile(ast.Module(body=[self.old_node], type_ignores=[]),
                     self.old_filename, "exec"), namespace)
        return namespace["material_proof"]

    def test_actual_failed_material_proof_red_and_corrected_path_green(self):
        material, images, users, bpy, payloads = material_boundary()
        with self.assertRaisesRegex(TypeError, "doesn't support IDProperties"):
            self.old_function(payloads)(material, images, bpy)
        self.assertEqual([user.items_calls for user in users], [1, 0])
        for user in users:
            user.items_calls = 0
        with patch.object(subject, "IMAGES", payloads):
            result = subject.material_proof(material, images, bpy)
        self.assertEqual(result["original_nodes"], 13)
        self.assertEqual([user.items_calls for user in users], [0, 0])

    def test_capable_node_socket_custom_id_guard_still_refuses(self):
        material, images, users, bpy, payloads = material_boundary()
        material.node_tree.nodes[0].inputs[0].custom["foreign"] = RNAID("ForeignID")
        with patch.object(subject, "IMAGES", payloads), self.assertRaises(RuntimeError):
            subject.material_proof(material, images, bpy)
        self.assertTrue(all(user.items_calls == 0 for user in users))


class StockFileImage:
    """Fresh FILE image and bulk pixels only; native renderer is not emulated."""
    serial = 5000
    def __init__(self, rgba, *, fail_pixels=False):
        StockFileImage.serial += 1
        self.serial = StockFileImage.serial
        self.type, self.source, self.library = "IMAGE", "FILE", None
        self.users = 0
        self.use_fake_user = self.use_extra_user = False
        self.size = (rgba.shape[1], rgba.shape[0])
        def read(target):
            if fail_pixels: raise RuntimeError("controlled RGBA bulk read failure")
            target[:] = rgba[::-1].reshape(-1)
        self.pixels = NS(foreach_get=read)
    def as_pointer(self): return self.serial


class StockImages(list):
    """Exact native FILE load/remove/user-map boundary for the real bulk reader."""
    def __init__(self, rgba, fault=None):
        self.rgba, self.fault, self.calls, self.removed = rgba, fault, [], []
        super().__init__([StockFileImage(rgba)])  # An existing image is protected.
    def load(self, path, *, check_existing):
        self.calls.append((path, check_existing))
        if self.fault == "preexisting": return self[0]
        image = StockFileImage(self.rgba, fail_pixels=self.fault == "read")
        if self.fault == "users": image.users = 1
        if self.fault == "fake": image.use_fake_user = True
        if self.fault == "extra": image.use_extra_user = True
        if self.fault == "linked": image.library = object()
        self.append(image)
        if self.fault == "foreign_delta": self.append(StockFileImage(self.rgba))
        return image
    def remove(self, image, *, do_unlink):
        self.removed.append((image, do_unlink))
        super().remove(image)


def stock_fixture(folder, fault=None):
    """No production build: supply only stock_beauty/close native boundaries."""
    fixture = object.__new__(subject.QueueFixture)
    fixture.out, fixture.np = Path(folder), np
    rgba = tiny_fields().rgba.copy(); rgba[0, :, 0] = .7
    images = StockImages(rgba, fault)
    render = NS(filepath="original-image-path", use_persistent_data=False,
        image_settings=NS(file_format="PNG", color_mode="RGB", color_depth="8", exr_codec="NONE"))
    fixture.scene = NS(name="owned_stock_scene", render=render,
        view_layers=[NS(name="owned_layer")], cycles=NS(shading_system=False))
    events = []
    def native_render(**kwargs):
        events.append(("render", kwargs))
        Path(render.filepath).write_bytes(b"controlled EXR transport boundary")
        if fault == "render": raise RuntimeError("controlled stock render failure")
        return {"FINISHED"}
    fixture.bpy = NS(data=NS(images=images,
        user_map=lambda subset: {image:({object()} if fault == "incoming" else set()) for image in subset}),
        ops=NS(render=NS(render=native_render)),
        context=NS(temp_override=lambda **kwargs:nullcontext()))
    return fixture, images, rgba, events


class StockBeautyControls(unittest.TestCase):
    def test_exact_old_stock_run_stale_matrix_baseline_red_owned_update_before_semantic_green(self):
        reference="2364924b4a331f2475c6b29237d1b98cd496f8fd"
        path="runtime/cataphract-fast-export-20261102/gpu_queue_probe.py"
        raw=subprocess.check_output(["git","show",reference+":"+path],cwd=ROOT,
            creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0),timeout=20)
        old_class=next(node for node in ast.parse(raw).body if isinstance(node,ast.ClassDef) and node.name=="QueueFixture")
        old=next(node for node in old_class.body if isinstance(node,ast.FunctionDef) and node.name=="run_beauty")
        namespace={}
        exec(compile(ast.Module(body=[old],type_ignores=[]),reference+":run_beauty","exec"),vars(subject),namespace)
        original_frames,original_record=subject.run_beauty_frames,subject.beauty_record
        for failed in (True,False):
            with self.subTest(failed=failed), tempfile.TemporaryDirectory() as folder:
                fixture,images,rgba,events=stock_fixture(folder)
                identity=[[1.,0.,0.,0.],[0.,1.,0.,0.],[0.,0.,1.,0.],[0.,0.,0.,1.]]
                fixture.camera=NS(matrix_world=copy.deepcopy(identity))
                fixture.lights=[NS(matrix_world=copy.deepcopy(identity)) for _ in range(2)]
                desired=copy.deepcopy(identity);desired[2][3]=3.
                def native_update():
                    events.append("owned.update")
                    fixture.camera.matrix_world=copy.deepcopy(desired)
                    for index,light in enumerate(fixture.lights):
                        light.matrix_world=copy.deepcopy(desired);light.matrix_world[0][3]=index+1.
                owned=NS(update=native_update)
                original_view=NS(update=lambda:(_ for _ in ()).throw(AssertionError("unowned view update")))
                fixture.scene.view_layers=[owned];fixture.bpy.context.view_layer=original_view
                @contextmanager
                def override(**values):
                    self.assertEqual(values,dict(scene=fixture.scene,view_layer=owned))
                    events.append("owned.override.enter");fixture.bpy.context.view_layer=owned
                    try:yield
                    finally:fixture.bpy.context.view_layer=original_view;events.append("owned.override.exit")
                fixture.bpy.context.temp_override=override
                def semantic():
                    events.append("semantic")
                    return dict(camera=copy.deepcopy(fixture.camera.matrix_world),
                        lights=[copy.deepcopy(light.matrix_world) for light in fixture.lights])
                fixture.semantic=semantic;fixture.result=dict(candidate=[])
                fixture.shader_saved=False;fixture.factor="quarter";fixture.recipe=None
                fixture.at=lambda label:events.append(label)
                fixture.guard=lambda:fixture.check_semantic("Final stock semantic changed")
                def render(index):
                    events.append("native.render:"+str(index));native_update()
                    return rgba.copy(),dict(seconds=.001)
                fixture.stock_beauty=render
                work=ROOT/"_work/cataphract-fast-export-20261102/test-sync-cache"
                cache=dict(OPTIX_CACHE_PATH=str(work/"optix"),CUDA_CACHE_PATH=str(work/"cuda"),
                    OPTIX_CACHE_MAXSIZE="1048576",CUDA_CACHE_MAXSIZE="1048576")
                with patch.object(subject.os,"environ",MappingProxyType(dict(cache,**{FACTOR:"0.25"}))), \
                        patch.object(subject,"CACHE_AT_IMPORT",cache),patch.object(subject,"FACTOR_AT_IMPORT","0.25"), \
                        patch.object(subject,"run_beauty_frames",lambda render,np,emit:original_frames(render,np,emit,extent=SMALL)), \
                        patch.object(subject,"beauty_record",lambda rgba,np,extent=SMALL:original_record(rgba,np,extent=extent)):
                    if failed:
                        with self.assertRaisesRegex(RuntimeError,"^Beauty render changed fixed project inputs$"):
                            namespace["run_beauty"](fixture)
                    else:fixture.run_beauty()
                self.assertIs(fixture.bpy.context.view_layer,original_view)
                if failed:
                    self.assertEqual(fixture.result["fixed_semantic"]["camera"],identity)
                    self.assertEqual([event for event in events if event.startswith("native.render:")],["native.render:0"])
                    self.assertLess(events.index("semantic"),events.index("owned.update"))
                    self.assertFalse((Path(folder)/"last_beauty.npz").exists())
                else:
                    self.assertLess(events.index("owned.update"),events.index("semantic"))
                    self.assertEqual(fixture.result["owned_layer_update"]["before"],dict(camera=identity,lights=[identity,identity]))
                    self.assertEqual(fixture.result["owned_layer_update"]["after"]["camera"],desired)
                    self.assertEqual(fixture.result["fixed_semantic"]["camera"],desired)
                    self.assertEqual(len(fixture.result["candidate"]),5)
                    self.assertTrue(fixture.result["api_supported"])
                    self.assertTrue((Path(folder)/"last_beauty.npz").exists())
                    detached=copy.deepcopy(fixture.result["owned_layer_update"])
                    fixture.camera.matrix_world[0][0]=999.
                    self.assertEqual(fixture.result["owned_layer_update"],detached)

    def test_strict_semantic_mismatch_retains_first_actual_primitive_or_bounded_hash(self):
        fixture=object.__new__(subject.QueueFixture)
        expected=dict(camera=[[1.,0.],[0.,1.]])
        current=dict(camera=[[1.,3.],[0.,1.]])
        fixture.recipe=subject.digest(expected);fixture.result={}
        fixture.semantic=lambda:copy.deepcopy(current)
        with self.assertRaisesRegex(RuntimeError,"^unchanged strict failure$"):
            fixture.check_semantic("unchanged strict failure")
        first=copy.deepcopy(fixture.result["failed_semantic"])
        self.assertEqual(first,current);self.assertTrue(primitive(first))
        current["camera"][0][1]=9.
        with self.assertRaisesRegex(RuntimeError,"^later close failure$"):
            fixture.check_semantic("later close failure")
        self.assertEqual(fixture.result["failed_semantic"],first)
        self.assertEqual(fixture.result["semantic_failure_message"],"unchanged strict failure")
        fixture.result={};current=dict(large="x"*(64*1024+1))
        with self.assertRaisesRegex(RuntimeError,"^bounded strict failure$"):
            fixture.check_semantic("bounded strict failure")
        row=fixture.result["failed_semantic"]
        raw=json.dumps(current,sort_keys=True,allow_nan=False).encode("utf-8")
        self.assertEqual(row["bytes"],len(raw));self.assertEqual(row["sha256"],hashlib.sha256(raw).hexdigest())
        self.assertLess(len(json.dumps(row).encode()),1024)

    def test_both_stock_modes_keep_original_thirteen_nodes_and_zero_aovs_default_still_adds_three(self):
        owner = next(node for node in ast.parse(Path(subject.__file__).read_text()).body
            if isinstance(node, ast.ClassDef) and node.name == "QueueFixture")
        build = next(node for node in owner.body if isinstance(node,ast.FunctionDef) and node.name=="build")
        setup = next(node for node in build.body if isinstance(node,ast.If)
            and ast.unparse(node.test)=="self.shader_mode is None")
        clear = next(node for node in build.body if isinstance(node,ast.For)
            and ast.unparse(node.iter)=="list(self.scene.view_layers[0].aovs)")
        guard = next(node for node in build.body if isinstance(node,ast.If)
            and ast.unparse(node.test)=="self.shader_mode is not None")
        code = compile(ast.Module(body=[setup,clear,guard],type_ignores=[]),"actual_queue_fair_graph_branches","exec")
        class AOVs(list):
            def get(self,name):return next((row for row in self if row.name==name),None)
            def add(self):
                row=NS(name="",type="VALUE");self.append(row);return row
        class Nodes(list):
            def new(self,kind):
                node=NS(type={"ShaderNodeCameraData":"CAMERA","ShaderNodeOutputAOV":"OUTPUT_AOV"}[kind],
                    outputs={"View Z Depth":object()},inputs={"Value":NS(default_value=0.)})
                self.append(node);return node
        for mode in (None,"svm","osl"):
            nodes=Nodes(NS(type=kind) for kind,count in subject.NODE_COUNTS.items() for _ in range(count))
            original=tuple(nodes);links=[]
            tree=NS(nodes=nodes,links=NS(new=lambda a,b:links.append((a,b))))
            declarations=AOVs(NS(name="CAT_API_"+name,type="VALUE") for name in ("Z","TEAM","WEIGHT"))
            settings=NS(shading_system=False,bl_rna=NS(properties={"shading_system":NS(type="BOOLEAN",is_readonly=False)}))
            scene=NS(view_layers=[NS(aovs=declarations)],cycles=settings)
            fixture=NS(shader_mode=mode,scene=scene,result={},cycles=NS(engine=NS(with_osl=lambda:True,osl_version=lambda:(1,14,4))))
            scope=dict(vars(subject),self=fixture,tree=tree,s=scene)
            exec(code,scope)
            self.assertEqual(tuple(nodes[:13]),original)
            if mode is None:
                self.assertEqual(len(nodes),17)
                self.assertEqual([node.type for node in nodes[13:]],["CAMERA","OUTPUT_AOV","OUTPUT_AOV","OUTPUT_AOV"])
                self.assertEqual([row.name for row in declarations],["CAT_NATIVE_Z","CAT_NATIVE_TEAM","CAT_NATIVE_WEIGHT"])
                self.assertEqual(len(links),1);self.assertNotIn("beauty_graph",fixture.result)
            else:
                self.assertEqual(tuple(nodes),original);self.assertEqual(declarations,[]);self.assertEqual(links,[])
                self.assertEqual(fixture.result["beauty_graph"],dict(node_counts=subject.NODE_COUNTS,nodes=13,
                    aov_declarations=[],original_graph_unchanged=True))
                self.assertEqual(settings.shading_system,mode=="osl")
                declarations.append(NS(name="foreign_AOV",type="VALUE"))
                with self.assertRaisesRegex(RuntimeError,"original13nodes and no AOV"):
                    exec(compile(ast.Module(body=[guard],type_ignores=[]),"actual_queue_aov_guard","exec"),scope)

    def test_public_shader_contract_and_actual_gpu_policy_refuse_unsupported_modes(self):
        def contract(mode="osl", **changed):
            prop = NS(type="BOOLEAN", is_readonly=False)
            setting = NS(shading_system=mode == "osl", bl_rna=NS(properties={"shading_system":prop}))
            engine = NS(with_osl=lambda: True, osl_version=lambda:(1, 14, 4))
            if "setting" in changed: setting.shading_system = changed["setting"]
            if "compiled" in changed: engine.with_osl = lambda:changed["compiled"]
            if "version" in changed: engine.osl_version = lambda:changed["version"]
            if "schema" in changed: prop.type = changed["schema"]
            return subject.shader_contract(mode, NS(cycles=setting), NS(engine=engine))
        for mode in ("svm", "osl"):
            row = contract(mode)
            self.assertEqual(row["shading_system"], mode == "osl")
            self.assertTrue(row["beauty_only"])
            self.assertFalse(row["custom_aovs_supported"] or row["custom_aovs_read"]
                or row["actual_gpu_execution_verified"] or row["export_supported"])
        for changed in (dict(setting=False), dict(setting=1), dict(compiled=False),
                dict(version=(1,12,0)), dict(version=(1,14)), dict(schema="ENUM")):
            with self.subTest(changed=changed), self.assertRaises(REFUSAL): contract(**changed)
        with self.assertRaises(REFUSAL): contract("unknown")
        # Execute the actual first semantic admission block, before unrelated
        # camera/mesh/material witness boundaries, to cover CPU/device fallback.
        owner = next(node for node in ast.parse(Path(subject.__file__).read_text()).body
            if isinstance(node, ast.ClassDef) and node.name == "QueueFixture")
        function = next(node for node in owner.body if isinstance(node, ast.FunctionDef) and node.name == "semantic")
        prefix = []
        for statement in function.body:
            prefix.append(statement)
            if isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call) \
                    and ast.unparse(statement.value.func) == "need": break
        code = compile(ast.Module(body=prefix, type_ignores=[]), "actual_queue_gpu_admission", "exec")
        for fault in (None, "CPU", "CUDA", "two_devices", "wrong_gpu"):
            settings = NS(samples=64, device="CPU" if fault=="CPU" else "GPU", seed=0,
                use_animated_seed=False, use_adaptive_sampling=False, use_denoising=False,
                filter_width=.75, pixel_filter_type="BLACKMAN_HARRIS")
            device = NS(use=True, type="OPTIX", name="wrong" if fault=="wrong_gpu" else "NVIDIA GeForce RTX 3080 Ti")
            prefs = NS(compute_device_type="CUDA" if fault=="CUDA" else "OPTIX", devices=[device])
            if fault == "two_devices": prefs.devices.append(device)
            fixture = NS(scene=NS(cycles=settings, render=NS(resolution_x=subject.FILM[0], resolution_y=subject.FILM[1])),
                owned={"meshes":[object()]}, bpy=NS(context=NS(preferences=NS(addons={"cycles":NS(preferences=prefs)}))))
            scope = dict(vars(subject), self=fixture)
            if fault is None: exec(code, scope)
            else:
                with self.subTest(fault=fault), self.assertRaisesRegex(RuntimeError, "OptiX policy changed"):
                    exec(code, scope)

    def test_optin_defaults_cache_bounds_and_cli_pin_budget_order_preserve_legacy_path(self):
        self.assertIsNone(inspect.signature(subject.QueueFixture).parameters["shader_mode"].default)
        work = ROOT/"_work/cataphract-fast-export-20261102/test-stock-cache"
        cache = dict(OPTIX_CACHE_PATH=str(work/"optix"), CUDA_CACHE_PATH=str(work/"cuda"),
            OPTIX_CACHE_MAXSIZE=str(2**20), CUDA_CACHE_MAXSIZE=str(2**20))
        baseline = copy.deepcopy(cache)
        self.assertTrue(subject.beauty_cache_contract(MappingProxyType(cache), cache)["immutable_process_entry"])
        self.assertEqual(cache, baseline)
        for fault in ("drift", "outside", "nested", "zero", "oversize"):
            env = dict(cache); imported = dict(cache)
            if fault == "drift": env["OPTIX_CACHE_MAXSIZE"] = "7"
            if fault == "outside": env["OPTIX_CACHE_PATH"] = str(ROOT/"outside-owned-cache")
            if fault == "nested": env["CUDA_CACHE_PATH"] = str(work/"optix"/"nested")
            if fault == "zero": env["OPTIX_CACHE_MAXSIZE"] = "0"
            if fault == "oversize": env["OPTIX_CACHE_MAXSIZE"] = str(256*2**20+1)
            if fault != "drift": imported = dict(env)
            with self.subTest(fault=fault), self.assertRaises(REFUSAL):
                subject.beauty_cache_contract(MappingProxyType(env), imported)
        def base_init(owner, *args, **kwargs):
            self.assertEqual(kwargs, dict(separate_jobs_only=True)); owner.result = {}
        for mode in (None, "svm", "osl"):
            with patch.object(subject.Fixture, "__init__", base_init), \
                    patch.object(subject.os, "environ", MappingProxyType(dict(cache, **{FACTOR:"0.25"}))), \
                    patch.object(subject, "FACTOR_AT_IMPORT", "0.25"), patch.object(subject, "CACHE_AT_IMPORT", cache):
                fixture = subject.QueueFixture(None, factor="quarter", execution=None, shader_mode=mode)
            self.assertEqual(fixture.result["fixed"]["jobs"], 3 if mode is None else 5)
            self.assertEqual(fixture.result["mode"], "project-material-gpu-queue" if mode is None else "project-material-gpu-beauty")
        with patch.object(subject.Fixture, "__init__", base_init), \
                patch.object(subject.os, "environ", MappingProxyType(cache)), patch.object(subject, "FACTOR_AT_IMPORT", None), \
                self.assertRaisesRegex(RuntimeError, "original quarter"):
            subject.QueueFixture(None, factor="default", execution=None, shader_mode="osl")
        main = next(node for node in ast.parse(Path(subject.__file__).read_text()).body
            if isinstance(node, ast.FunctionDef) and node.name == "main")
        end = next(i for i,node in enumerate(main.body) if isinstance(node, ast.Assign)
            and any(isinstance(target,ast.Name) and target.id=="args" for target in node.targets))
        for mode in (None, "svm", "osl"):
            args = ["probe", "--", "--out", "owned", "--start-token", "START", "--source-ref", "a"*40, "--factor", "quarter"]
            if mode: args += ["--shader-mode",mode]
            scope = dict(argparse=argparse, Path=Path, sys=sys)
            with patch.object(sys, "argv", args):
                exec(compile(ast.Module(body=main.body[:end+1],type_ignores=[]),"actual_queue_cli","exec"),scope)
            self.assertEqual(scope["args"].shader_mode, mode)
        native_import = min(node.lineno for node in ast.walk(main) if isinstance(node,ast.Import)
            and any(alias.name=="bpy" for alias in node.names))
        for name in ("source_pins","await_budget"):
            call = next(node for node in ast.walk(main) if isinstance(node,ast.Call) and ast.unparse(node.func)==name)
            self.assertLess(call.lineno, native_import)

    def test_exact_five_beauty_jobs_only_rgba_repeats_and_last_array_are_retained(self):
        calls, emitted, refs = [], [], []
        def render(index):
            calls.append(index); rgba = tiny_fields(.5 if index==0 else .125).rgba
            refs.append(weakref.ref(rgba)); return rgba, dict(seconds=.001*(index+1), render_calls=1)
        with patch.object(np,"savez",side_effect=AssertionError("archive inside finite loop")):
            last, rows, repeat = subject.run_beauty_frames(render,np,emitted.append,extent=SMALL)
        self.assertEqual(calls,list(range(5)))
        self.assertEqual([row["label"] for row in rows],["warmup","repeat_0","repeat_1","repeat_2","repeat_3"])
        self.assertEqual(rows,emitted); self.assertEqual(len(repeat),3)
        self.assertTrue(all(set(row["fields"])=={"rgba"} for row in rows))
        self.assertTrue(all(row["rgba"]==dict(bit_changes=0,max_abs=0.) for row in repeat))
        gc.collect(); self.assertTrue(all(ref() is None for ref in refs[:-1])); self.assertIs(refs[-1](),last)
        self.assertTrue(primitive(rows) and primitive(repeat))

    def test_beauty_field_or_job_or_evidence_failures_stop_without_retry(self):
        for fault in ("render", "nan", "dtype", "alpha", "evidence"):
            calls, emitted = [], []
            def render(index):
                calls.append(index)
                if fault=="render" and index==2: raise RuntimeError("controlled stock job failure")
                rgba=tiny_fields().rgba.copy()
                if index==2 and fault=="nan": rgba[0,0,0]=np.nan
                if index==2 and fault=="dtype": rgba=rgba.astype(np.float64)
                if index==2 and fault=="alpha": rgba[:,:,3]=0
                return rgba,dict(seconds=.001)
            def emit(row):
                if fault=="evidence" and row["label"]=="repeat_1": raise RuntimeError("controlled evidence failure")
                emitted.append(row)
            with self.subTest(fault=fault), self.assertRaises(REFUSAL):
                subject.run_beauty_frames(render,np,emit,extent=SMALL)
            self.assertEqual(calls,[0,1,2]); self.assertEqual(len(emitted),2)

    def test_actual_existing_reader_reads_only_rgba_removes_exact_new_image_and_exr(self):
        import buffers
        with tempfile.TemporaryDirectory() as folder:
            fixture, images, expected, events=stock_fixture(folder)
            before=list(images)
            with patch.object(subject,"FILM",SMALL), \
                    patch.object(buffers.NativeFieldReader,"read_scalar",side_effect=AssertionError("scalar read")), \
                    patch.object(buffers.NativeFieldReader,"read_native",side_effect=AssertionError("AOV read")):
                actual,receipt=fixture.stock_beauty(0)
            np.testing.assert_array_equal(actual,expected)
            self.assertEqual(images,before); self.assertEqual(len(images.calls),1)
            self.assertIs(images.calls[0][1],False)
            self.assertEqual(len(images.removed),1); self.assertIs(images.removed[0][1],False)
            self.assertFalse((Path(folder)/"beauty_transport.exr").exists())
            self.assertTrue(receipt["temporary_exr_and_image_removed"])
            self.assertEqual(events,[("render",dict(scene="owned_stock_scene",write_still=True))])

    def test_transport_failure_preserves_file_and_foreign_images_before_any_forced_removal(self):
        for fault in ("read","render","users","fake","extra","linked","incoming","preexisting","foreign_delta"):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as folder:
                fixture,images,expected,events=stock_fixture(folder,fault)
                original=images[0]
                with patch.object(subject,"FILM",SMALL), self.assertRaises(REFUSAL): fixture.stock_beauty(0)
                self.assertIn(original,images)
                self.assertTrue((Path(folder)/"beauty_transport.exr").exists())
                self.assertEqual(len(events),1)
                self.assertEqual(len(images.removed),1 if fault=="read" else 0)
                if fault=="read": self.assertEqual(images,[original])

    def test_actual_close_restores_io_shader_gpu_after_failure_and_guards_before_release(self):
        for foreign in (False,True):
            with self.subTest(foreign=foreign), tempfile.TemporaryDirectory() as folder:
                fixture,images,expected,events=stock_fixture(folder)
                r=fixture.scene.render
                saved=dict(persistent=False,filepath=r.filepath,
                    image={k:getattr(r.image_settings,k) for k in ("file_format","color_mode","color_depth","exr_codec")})
                fixture.manager=None;fixture.result={};fixture.stock_saved=saved;fixture.shader_saved=False
                fixture.scene.cycles.shading_system=True
                r.use_persistent_data=True;r.filepath="temporary-exr-path"
                for name,value in dict(file_format="OPEN_EXR",color_mode="RGBA",color_depth="32",exr_codec="ZIP").items():setattr(r.image_settings,name,value)
                device=NS(id="owned-gpu",type="OPTIX",use=True)
                prefs=NS(compute_device_type="OPTIX",devices=[device])
                fixture.bpy.context.preferences=NS(addons={"cycles":NS(preferences=prefs)})
                fixture.gpu_saved=dict(type="NONE",devices=[(device.id,device.type,False)])
                def guard():
                    events.append("preclose.guard")
                    if foreign: raise RuntimeError("foreign image preclose refusal")
                fixture.guard=guard
                with patch.object(subject.Fixture,"close",lambda owner:events.append("inherited.close")):
                    if foreign:
                        with self.assertRaisesRegex(RuntimeError,"foreign image preclose"):fixture.close()
                    else: fixture.close()
                self.assertEqual(prefs.compute_device_type,"NONE");self.assertFalse(device.use)
                self.assertTrue(fixture.result["gpu_preferences_restored"])
                self.assertEqual(events,["preclose.guard"] if foreign else ["preclose.guard","inherited.close"])
                if foreign:
                    self.assertTrue(r.use_persistent_data);self.assertNotIn("stock_io_restored",fixture.result)
                else:
                    self.assertTrue(fixture.result["stock_io_restored"] and fixture.result["shader_mode_restored"])
                    self.assertFalse(r.use_persistent_data or fixture.scene.cycles.shading_system)
                    self.assertEqual(r.filepath,saved["filepath"])
                    self.assertEqual({k:getattr(r.image_settings,k) for k in saved["image"]},saved["image"])


class BoundedException(unittest.TestCase):
    def test_traceback_preserves_actual_caller_and_error_message(self):
        def failing_items():
            raise TypeError("bpy_struct.items(): this type doesn't support IDProperties")
        try:
            failing_items()
        except TypeError as error:
            record = subject.bounded_exception(error)
        self.assertIsInstance(record, str)
        self.assertIn("failing_items", record)
        self.assertIn("TypeError", record)
        self.assertIn("doesn't support IDProperties", record)
        self.assertLessEqual(len(record.encode("utf-8")), 16384)

    def test_deep_traceback_keeps_innermost_caller(self):
        def deepest_items():
            raise TypeError("controlled inner failure")

        def outer(depth):
            if depth:
                return outer(depth - 1)
            return deepest_items()

        try:
            outer(20)
        except TypeError as error:
            record = subject.bounded_exception(error)
        self.assertIn("deepest_items", record)
        self.assertIn("controlled inner failure", record)
        self.assertLessEqual(len(record.encode("utf-8")), 16384)

    def test_large_unicode_traceback_stays_byte_bounded_and_keeps_tail(self):
        try:
            raise RuntimeError("prefix_" + "\u00e9" * 20000 + "_FINAL_MESSAGE_SENTINEL")
        except RuntimeError as error:
            record = subject.bounded_exception(error)
        self.assertLessEqual(len(record.encode("utf-8")), 16384)
        self.assertIn("_FINAL_MESSAGE_SENTINEL", record)


if __name__ == "__main__":
    unittest.main()
