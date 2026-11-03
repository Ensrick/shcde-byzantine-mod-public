"""Actual native oracle/guard/eviction paths at controlled Image RNA boundaries."""
import ast
import copy
import importlib.util
from pathlib import Path
from types import SimpleNamespace as NS
import unittest

HERE=Path(__file__).resolve().parent
def module(name,file):
    spec=importlib.util.spec_from_file_location(name,HERE/file);value=importlib.util.module_from_spec(spec)
    import sys
    sys.modules[name]=value;spec.loader.exec_module(value);return value
worker=module("header_probe_under_test","header_probe.py")
images=module("header_probe_fixtures","test_image_headers.py")
headers=images.subject

class OracleTests(unittest.TestCase):
    def test_real170_image_oracle_then246_fast_checks_preserve_original_guards(self):
        native=images.native();original=native.sha_image
        observer=worker.NativeObserver(original,native.c.digest,headers)
        population=[images.Image(pointer=i+1) for i in range(170)]
        identity=lambda:("source.blend",123)
        expected=[]
        with worker.temporary_hash(native,observer,identity):
            with images.controls.policy.ScopedImageBuffers(native,images.controls.Images) as oldscope:
                for i in range(246):expected.append(native.sha_image(population[i%170]))
        self.assertEqual((observer.calls,len(observer.rows),oldscope.hashed),(246,170,246))
        self.assertIs(native.sha_image,original)
        registry=headers.VerifiedRegistry.from_native_oracle(list(observer.rows.values()),images.proof())
        formatter=headers.HeaderFormatter(original,native.c.digest,registry,
            scene_identity=lambda:images.proof()["main_identity"])
        reads=sum(i.size_reads for i in population)
        for image in population:image.block_size=True
        with worker.temporary_hash(native,formatter,identity):
            with images.controls.policy.ScopedImageBuffers(native,images.controls.Images) as new_scope:
                actual=[native.sha_image(population[i%170]) for i in range(246)]
        self.assertEqual(actual,expected)
        self.assertEqual((formatter.fast_calls,formatter.fallback_calls,new_scope.hashed),(246,0,246))
        self.assertEqual(sum(i.size_reads for i in population),reads)
        self.assertIs(native.sha_image,original)
    def test_native_dimension_or_hash_mismatch_refuses_registry(self):
        native=images.native();observer=worker.NativeObserver(native.sha_image,native.c.digest,headers)
        population=[images.Image(pointer=i+1) for i in range(170)]
        population[0].dimensions=[8,9]
        for i in range(246):observer(population[i%170])
        self.assertTrue(observer.rows[1]["mismatch"])
        with self.assertRaises(ValueError):headers.VerifiedRegistry.from_native_oracle(list(observer.rows.values()),images.proof())
    def test_identity_changes_and_exceptions_restore_exact_original(self):
        native=images.native();original=native.sha_image;scene=[123]
        with self.assertRaisesRegex(RuntimeError,"Main/scene"):
            with worker.temporary_hash(native,original,lambda:tuple(scene)):
                scene[0]=124;native.sha_image(images.Image())
        self.assertIs(native.sha_image,original)
        with self.assertRaisesRegex(ValueError,"original failure"):
            with worker.temporary_hash(native,lambda i:(_ for _ in ()).throw(ValueError("original failure")),lambda:123):
                native.sha_image(images.Image())
        self.assertIs(native.sha_image,original)
    def test_pointer_reuse_and_population_bound_refuse(self):
        native=images.native();observer=worker.NativeObserver(native.sha_image,native.c.digest,headers)
        observer(images.Image(pointer=1))
        with self.assertRaisesRegex(RuntimeError,"recycled"):observer(images.Image(pointer=1))
        observer=worker.NativeObserver(native.sha_image,native.c.digest,headers)
        for i in range(170):observer(images.Image(pointer=i+1))
        with self.assertRaisesRegex(RuntimeError,"bound"):observer(images.Image(pointer=171))
    def test_main_import_gate_no_draw_and_catalog_after_oracle_only(self):
        tree=ast.parse((HERE/"header_probe.py").read_text())
        main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="main")
        calls=[n for n in ast.walk(main) if isinstance(n,ast.Call)]
        gate=next(n.lineno for n in calls if ast.unparse(n.func)=="await_start")
        imports=[n for n in ast.walk(main) if isinstance(n,(ast.Import,ast.ImportFrom))]
        for node in imports:
            if isinstance(node,ast.Import) and any(n.name in ("bpy","image_headers") for n in node.names):
                self.assertGreater(node.lineno,gate)
        names=[ast.unparse(n.func) for n in calls]
        self.assertFalse(any("render.render" in n or n.endswith(".snapshot") for n in names))
        oracle=next(n.lineno for n in calls if ast.unparse(n.func)=="headers.VerifiedRegistry.from_native_oracle")
        catalog=next(n.lineno for n in calls if ast.unparse(n.func)=="registry.catalog")
        self.assertGreater(catalog,oracle)
        self.assertIn("guard_value",names)

if __name__=="__main__":unittest.main()
