"""Real native graph/hash source with fake Image RNA; no Blender or art writes."""
import ast
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
import threading
from types import ModuleType, SimpleNamespace as NS
import unittest
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
# Explicit source selection lets the same existing suite compare old production
# and a private assembly postimage; it grants no native or constructor authority.
for option in ("--production-source", "--assembly-source", "--pool-source"):
    if option in sys.argv:
        at = sys.argv.index(option)
        value = Path(sys.argv[at + 1]).resolve()
        if option == "--production-source": HERE = value
        elif option == "--assembly-source": assembly_source = value
        else: pool_source = value
        del sys.argv[at:at + 2]
ROOT = HERE.parents[1]
ASSEMBLY = globals().get("assembly_source", HERE / "assembly_probe.py")
POOL = globals().get("pool_source", HERE / "hybrid_batch.py")
spec = importlib.util.spec_from_file_location("guard_cache_subject", HERE / "guard_cache.py")
subject = importlib.util.module_from_spec(spec)
spec.loader.exec_module(subject)
spec = importlib.util.spec_from_file_location("guard_cache_original_policy",
    ROOT / "runtime/cataphract-low-memory-pilot-20261029/policy.py")
policy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(policy)


class Image:
    def __init__(self, pointer=1):
        self.pointer, self.source, self.colorspace_settings = pointer, "FILE", NS(name="sRGB")
        self.packed_file, self.dimensions = NS(data=b"source image bytes"), [1024, 1024]
        self.has_data, self.is_dirty, self.decodes, self.evictions = False, False, 0, 0

    def as_pointer(self): return self.pointer

    @property
    def size(self):
        if not self.has_data:
            self.decodes += 1
            self.has_data = True
        return self.dimensions

    def buffers_free(self):
        self.has_data = False
        self.evictions += 1


class Images:
    def image(self, image): return image


def actual_native_helpers():
    path = ROOT / "art/cataphract/review/relaxed_idle_r109/native.py"
    tree = ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
    bodies = [node for node in tree.body if isinstance(node, ast.FunctionDef)
              and node.name in ("graph", "sha_image")]
    assert len(bodies) == 2
    module = ModuleType("actual_native_guard_source")
    module.__dict__.update(hashlib=hashlib, c=NS(digest=lambda x:
        hashlib.sha256(json.dumps(x, sort_keys=True).encode()).hexdigest()))
    exec(compile(ast.Module(body=bodies, type_ignores=[]), str(path), "exec"), module.__dict__)
    return module


def material(image):
    return NS(diffuse_color=[1., 1., 1., 1.], use_nodes=True,
        node_tree=NS(links=[], nodes=[NS(name="Texture"+str(i), bl_idname="ShaderNodeTexImage",
            type="TEX_IMAGE", image=image, inputs=[], outputs=[], interpolation="Linear") for i in range(3)]))


class GuardCacheTests(unittest.TestCase):
    def setUp(self):
        self.native, self.scene = actual_native_helpers(), ["scene.blend", 123]
        self.original = self.native.sha_image

    def scope(self, **kwargs):
        return subject.ReadOnlyImageHashScope(self.native,
            scene_identity=lambda: tuple(self.scene), **kwargs)

    def test_actual_graph_result_exact_and_immediate_eviction_logical_calls_preserved(self):
        image = Image()
        with policy.ScopedImageBuffers(self.native, Images) as baseline:
            expected = self.native.graph(material(image))
        self.assertEqual((baseline.hashed, image.decodes, image.evictions), (3, 3, 3))
        image.decodes = image.evictions = 0
        with self.scope() as memo:
            with policy.ScopedImageBuffers(self.native, Images) as existing:
                actual = self.native.graph(material(image))
        self.assertEqual(expected, actual)
        self.assertEqual((existing.hashed, image.decodes, image.evictions), (3, 1, 1))
        self.assertEqual((memo.logical_calls, memo.original_calls, memo.hits), (3, 1, 2))
        self.assertEqual(memo.report()["retained_image_references"], 0)
        self.assertIsNone(memo.native)
        self.assertIsNone(memo.scene_identity)
        self.assertIs(self.native.sha_image, self.original)

    def test_distinct_images_are_not_content_deduplicated(self):
        a, b = Image(1), Image(2)
        with self.scope() as memo:
            self.assertEqual(self.native.sha_image(a), self.native.sha_image(b))
        self.assertEqual(memo.original_calls, 2)

    def test_each_new_guard_reads_changed_size_source_colorspace_or_packed_bytes(self):
        changes = [lambda i: i.dimensions.__setitem__(0, 512),
                   lambda i: setattr(i, "source", "GENERATED"),
                   lambda i: setattr(i.colorspace_settings, "name", "Linear"),
                   lambda i: setattr(i.packed_file, "data", b"different packed bytes")]
        for change in changes:
            with self.subTest(change=change):
                image = Image()
                with self.scope(): old = self.native.sha_image(image)
                change(image)
                with self.scope() as fresh: new = self.native.sha_image(image)
                self.assertNotEqual(old, new)
                self.assertEqual(fresh.original_calls, 1)

    def test_scope_exception_restores_function_clears_references_and_preserves_error(self):
        with self.assertRaisesRegex(ValueError, "original failure"):
            with self.scope() as memo:
                self.native.sha_image(Image())
                raise ValueError("original failure")
        self.assertIs(self.native.sha_image, self.original)
        self.assertEqual(memo.report()["retained_image_references"], 0)

    def test_original_hash_exception_is_not_cached(self):
        def fail(image): raise ValueError("original hash failed")
        self.native.sha_image = fail
        with self.assertRaisesRegex(ValueError, "original hash failed"):
            with self.scope() as memo: self.native.sha_image(Image())
        self.assertIs(self.native.sha_image, fail)
        self.assertEqual(memo.original_calls, 1)
        self.assertEqual(memo.report()["retained_image_references"], 0)

    def test_scene_change_refuses_before_touching_old_image(self):
        with self.assertRaisesRegex(RuntimeError, "Main/scene"):
            with self.scope():
                self.scene[1] += 1
                self.native.sha_image(NS(as_pointer=lambda: self.fail("stale Image touched")))
        self.assertIs(self.native.sha_image, self.original)

    def test_scene_change_inside_original_hash_refuses_result(self):
        def change(image):
            self.scene[1] += 1
            return self.original(image)
        self.native.sha_image = change
        with self.assertRaisesRegex(RuntimeError, "Main/scene"):
            with self.scope() as memo: self.native.sha_image(Image())
        self.assertEqual(memo.report()["retained_image_references"], 0)
        self.assertIs(self.native.sha_image, change)

    def test_nesting_refuses_even_inside_existing_eviction_scope(self):
        with self.scope():
            with policy.ScopedImageBuffers(self.native, Images):
                with self.assertRaisesRegex(RuntimeError, "nested"):
                    with self.scope(): self.fail("nested scope entered")
        self.assertIs(self.native.sha_image, self.original)

    def test_scope_reuse_and_saved_hash_after_exit_refuse(self):
        memo = self.scope()
        with memo: retained = self.native.sha_image
        with self.assertRaisesRegex(RuntimeError, "active synchronous"): retained(Image())
        with self.assertRaisesRegex(RuntimeError, "reused"):
            with memo: self.fail("scope entered twice")

    def test_cross_thread_hash_refuses_without_reading_image(self):
        errors = []
        with self.scope():
            def call():
                try: self.native.sha_image(NS(as_pointer=lambda: self.fail("Image touched")))
                except BaseException as error: errors.append(error)
            thread = threading.Thread(target=call)
            thread.start(); thread.join(timeout=5)
            self.assertFalse(thread.is_alive())
        self.assertEqual(len(errors), 1)
        self.assertRegex(str(errors[0]), "active synchronous")

    def test_pointer_collision_and_invalid_pointer_refuse(self):
        with self.scope():
            self.native.sha_image(Image(1))
            with self.assertRaisesRegex(RuntimeError, "pointer was reused"): self.native.sha_image(Image(1))
            for pointer in (0, -1, True):
                with self.subTest(pointer=pointer), self.assertRaisesRegex(RuntimeError, "live Image"):
                    self.native.sha_image(Image(pointer))

    def test_equivalent_rna_wrappers_for_same_identity_reuse_the_exact_result(self):
        image = Image()
        class Wrapper:
            def as_pointer(self): return image.as_pointer()
            def __eq__(self, other): return other is image
        with self.scope() as memo:
            expected = self.native.sha_image(image)
            self.assertEqual(expected, self.native.sha_image(Wrapper()))
        self.assertEqual((memo.original_calls, memo.hits), (1, 1))

    def test_bound_refuses_new_images_but_still_allows_existing_identity(self):
        a, b = Image(1), Image(2)
        with self.scope(maximum_images=1) as memo:
            self.native.sha_image(a)
            with self.assertRaisesRegex(RuntimeError, "population exceeded"): self.native.sha_image(b)
            self.native.sha_image(a)
        self.assertEqual((memo.original_calls, memo.hits), (1, 1))

    def test_foreign_wrapper_is_restored_and_reported(self):
        with self.assertRaisesRegex(RuntimeError, "outlived"):
            with self.scope(): self.native.sha_image = lambda image: "0"*64
        self.assertIs(self.native.sha_image, self.original)

    def test_invalid_identity_and_population_refuse_without_patching(self):
        for cap in (0, 2049, True, 1.5):
            with self.subTest(cap=cap), self.assertRaises(ValueError): self.scope(maximum_images=cap)
        bad = subject.ReadOnlyImageHashScope(self.native, scene_identity=lambda: object())
        with self.assertRaises(TypeError):
            with bad: self.fail("invalid identity entered")
        self.assertIs(self.native.sha_image, self.original)
        with self.scope(): self.native.sha_image(Image())


def actual_guard_capture(native, image):
    """Actual full/native/Session verify bodies, existing fake Image RNA only.

    Constructor, Blender Main, object lookup and source-file SHA are explicit fake
    boundaries. Graph serialization, image SHA, eviction and memo are actual code.
    """
    def method(path, owner, name, namespace):
        tree = ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
        node = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == owner)
        body = next(n for n in node.body if isinstance(n, ast.FunctionDef) and n.name == name)
        module = ModuleType("actual_guard_" + owner)
        module.__dict__.update(namespace)
        exec(compile(ast.Module(body=[body], type_ignores=[]), str(path), "exec"), module.__dict__)
        return module.__dict__[name]
    scene = NS(name="Source", as_pointer=lambda: 123)
    mats = {name: material(image) for name in ("First", "Second")}
    native.bpy = NS(data=NS(filepath="source.blend", scenes=[scene], materials=mats,
        objects={"Cataphract_Varangian_Gloved_Hands_R2": NS()}))
    expected = {name: native.graph(mat) for name, mat in mats.items()}
    source_calls = []
    native.sha = lambda path: source_calls.append(path) or "e" * 64
    session_verify = method(ROOT / "art/cataphract/production/full_variants_20261028/loadout.py",
        "Session", "verify", dict(n=native, bpy=native.bpy, R=ROOT,
            sf=NS(coord=lambda hand: NS(tolist=lambda: []))))
    Session = type("ActualSessionGuard", (), {"verify": session_verify})
    session = Session()
    session.geometry, session.actions = {}, {}
    session.source_graphs, session.finger = expected, native.c.digest([])
    session.item = dict(scene="unused.blend", sha256="e" * 64)
    native_verify = method(ROOT / "art/cataphract/production/full_variants_20261028/capture.py",
        "Capture", "verify", {})
    Original = type("ActualNativeGuard", (), {"verify": native_verify})
    cache = NS(frozen=NS(n=native), policy=policy, Images=Images)
    staged = NS(native=Original, efficient=NS(speed_capture=NS(cache=cache)), StagedNativeCapture=object)
    tree = ast.parse(ASSEMBLY.read_text(encoding="utf-8-sig"), filename=str(ASSEMBLY))
    factory = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "full_capture_class")
    module = ModuleType("actual_full_guard_factory")
    with patch.dict(sys.modules, {"guard_cache": subject}):
        exec(compile(ast.Module(body=[factory], type_ignores=[]), str(ASSEMBLY), "exec"), module.__dict__)
        # Evaluate only the existing production class's factory base expression,
        # not the Blender module or pooled renderer implementation.
        pool = ast.parse(POOL.read_text(encoding="utf-8-sig"), filename=str(POOL))
        owner = next(n for n in pool.body if isinstance(n, ast.ClassDef) and n.name == "FullHybridFaceBatchCapture")
        factory_call = owner.bases[1]
        Full = eval(compile(ast.Expression(body=factory_call), str(POOL), "eval"),
            dict(full_capture_class=module.full_capture_class, staged=staged))
    module.fixture_staged = staged
    capture = object.__new__(Full)
    capture._image_reports, capture.session = [], session
    capture.maximum, capture.item = 0., session.item
    capture.native_cfg, capture.coordinates, capture.rows = {"canvas": {"width": 384}}, {}, []
    image.has_data = False
    image.decodes = image.evictions = 0
    return capture, Full, source_calls, module, scene


class FullProductionGuardTests(unittest.TestCase):
    def setUp(self):
        self.native, self.image = actual_native_helpers(), Image()
        self.original = self.native.sha_image
        self.capture, self.Full, self.source_calls, self.factory_module, self.scene = actual_guard_capture(self.native, self.image)

    def test_actual_full_guard_reuses_shared_image_and_keeps_logical_eviction_calls(self):
        result = self.capture.verify()
        self.assertTrue(result["original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged"])
        self.assertEqual(self.image.decodes, 1, "Full production guard must hash each shared Image once")
        row = self.capture._image_reports[-1]
        self.assertEqual(row["original_hash_calls"], 6)
        self.assertEqual((row["image_hash_memo"]["logical_hash_calls"], row["image_hash_memo"]["original_hash_calls"]), (6, 1))
        self.assertEqual(row["image_hash_memo"]["retained_image_references"], 0)
        self.assertEqual(self.image.evictions, 1)
        self.assertIs(self.native.sha_image, self.original)
        self.assertEqual(len(self.source_calls), 1)

    def test_next_full_guard_rehashes_changed_payload_and_preserves_original_refusal(self):
        self.capture.verify()
        self.image.packed_file.data = b"changed between guards"
        with self.assertRaisesRegex(AssertionError, "shader graph changed"):
            self.capture.verify()
        self.assertEqual(self.image.decodes, 2)
        self.assertIs(self.native.sha_image, self.original)
        # A failed guard never appends a successful image-scope report.
        self.assertEqual(len(self.capture._image_reports), 1)
        self.assertIsNone(subject._active.get(id(self.native)))

    def test_exception_unwinds_both_scopes_without_replacing_primary(self):
        primary = ValueError("actual hash failure")
        def fail(image): raise primary
        self.native.sha_image = fail
        try:
            self.capture.verify()
        except BaseException as error:
            self.assertIs(error, primary)
        else:
            self.fail("Original source hash failure was swallowed")
        self.assertIs(self.native.sha_image, fail)
        self.assertIsNone(subject._active.get(id(self.native)))
        self.assertEqual(self.capture._image_reports, [])

    def test_existing_memo_guard_diagnostic_does_not_nest_full_scope(self):
        tree = ast.parse(ASSEMBLY.read_text(encoding="utf-8-sig"), filename=str(ASSEMBLY))
        main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
        verify = next(n for n in main.body if isinstance(n, ast.FunctionDef) and n.name == "verify")
        with patch.dict(sys.modules, {"guard_cache": subject}):
            Full = self.factory_module.full_capture_class(self.factory_module.fixture_staged)
        standalone = object.__new__(Full)
        standalone.__dict__.update(self.capture.__dict__)
        namespace = dict(args=NS(memo_guards=True), Full=Full,
            ReadOnlyImageHashScope=subject.ReadOnlyImageHashScope, loadout=NS(n=self.native),
            identity=lambda: ("source.blend", ((self.scene.name, self.scene.as_pointer()),)))
        exec(compile(ast.Module(body=[verify], type_ignores=[]), str(ASSEMBLY), "exec"), namespace)
        result = namespace["verify"](standalone)
        self.assertNotIn("image_hash_memo", standalone._image_reports[-1])
        self.assertTrue(result["memo_enabled"])
        self.assertEqual(result["memo"]["original_hash_calls"], 1)
        self.assertEqual(self.image.decodes, 1)
        self.assertIs(self.native.sha_image, self.original)


if __name__ == "__main__": unittest.main()
