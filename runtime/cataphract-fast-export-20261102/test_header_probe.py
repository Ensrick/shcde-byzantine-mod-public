"""Actual native oracle/guard/eviction paths at controlled Image RNA boundaries."""
import ast
import copy
import importlib.util
import hashlib
import json
from pathlib import Path
import threading
from types import SimpleNamespace as NS,ModuleType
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


class ProfileTests(unittest.TestCase):
    def test_nested_clock_exact_inclusive_exclusive_and_original_return_identity(self):
        clock=iter([0,10,20,30,40,60,110,120]);owner=NS();marker=object();seen=[]
        def digest(value):seen.append(("digest",value));return marker
        def sha(value):seen.append(("sha",value));return owner.digest(value)
        def graph(value):seen.append(("graph",value));return owner.sha(value)
        owner.digest,owner.sha,owner.graph=digest,sha,graph
        targets=[("graph",owner,"graph"),("sha",owner,"sha"),("digest",owner,"digest")]
        with worker.GuardProfiler(targets,identity=lambda:123,clock_ns=lambda:next(clock)) as profiler:
            held=owner.graph
            self.assertIs(owner.graph(marker),marker)
        self.assertEqual(seen,[("graph",marker),("sha",marker),("digest",marker)])
        self.assertIs(owner.graph,graph);self.assertIs(owner.sha,sha);self.assertIs(owner.digest,digest)
        report=profiler.report();rows=report["functions"]
        self.assertEqual((rows["graph"]["inclusive_ns"],rows["graph"]["exclusive_ns"]),(100,60))
        self.assertEqual((rows["sha"]["inclusive_ns"],rows["sha"]["exclusive_ns"]),(40,30))
        self.assertEqual((rows["digest"]["inclusive_ns"],rows["digest"]["exclusive_ns"]),(10,10))
        self.assertEqual((report["wall_ns"],report["summed_exclusive_ns"],
                          report["uninstrumented_and_wrapper_residual_ns"]),(120,100,20))
        with self.assertRaisesRegex(RuntimeError,"lifetime"):held(marker)

    def test_same_function_recursion_and_exception_identity_restore(self):
        clock=iter([0,10,20,30,40,50,60,70]);owner=NS()
        def digest(n):return owner.digest(n-1) if n else "done"
        owner.digest=digest
        with worker.GuardProfiler([("digest",owner,"digest")],identity=lambda:0,
                clock_ns=lambda:next(clock)) as profiler:
            self.assertEqual(owner.digest(2),"done")
        row=profiler.report()["functions"]["digest"]
        self.assertEqual((row["calls"],row["inclusive_ns"],row["exclusive_ns"]),(3,90,50))
        self.assertEqual(profiler.report()["nested_edges"],[dict(parent="digest",child="digest",calls=2)])
        error=ValueError("native error")
        def fail(value):raise error
        owner.fail=fail
        try:
            with worker.GuardProfiler([("fail",owner,"fail")],identity=lambda:0) as failed:
                owner.fail(object())
        except ValueError as caught:self.assertIs(caught,error)
        else:self.fail("Original native exception disappeared")
        self.assertIs(owner.fail,fail)
        self.assertEqual(failed.report()["functions"]["fail"]["errors"],1)

    def test_foreign_wrapper_notes_primary_exception_and_cross_thread_refuses(self):
        owner=NS();seen=[]
        def function():seen.append(True)
        owner.function=function;error=ValueError("primary")
        with self.assertRaises(ValueError) as caught:
            with worker.GuardProfiler([("target",owner,"function")],identity=lambda:0):
                owner.function=lambda:None
                raise error
        self.assertIs(caught.exception,error);self.assertIs(owner.function,function)
        self.assertTrue(any("Foreign guard wrapper" in n for n in error.__notes__))
        errors=[]
        with worker.GuardProfiler([("target",owner,"function")],identity=lambda:0) as profiler:
            def call():
                try:owner.function()
                except Exception as error:errors.append(error)
            thread=threading.Thread(target=call);thread.start();thread.join(2)
            self.assertFalse(thread.is_alive())
            with self.assertRaisesRegex(RuntimeError,"Nested"):
                with worker.GuardProfiler([("target",owner,"function")],identity=lambda:0):pass
        self.assertEqual(len(errors),1);self.assertFalse(seen)
        self.assertEqual(profiler.report()["functions"]["target"]["calls"],0)

    def test_actual_digest_ast_is_seen_inside_qualified_formatter_and_graph(self):
        native=images.native()
        common_path=HERE.parents[1]/"art/cataphract/candidates/rear_trim_r7/common.py"
        tree=ast.parse(common_path.read_text());assignment=next(n for n in tree.body if isinstance(n,ast.Assign)
            and any(isinstance(v,ast.Name) and v.id=="digest" for v in n.targets))
        common=ModuleType("actual_profile_digest");common.__dict__.update(json=json,hashlib=hashlib)
        exec(compile(ast.Module(body=[assignment],type_ignores=[]),str(common_path),"exec"),common.__dict__)
        native.c=common;original=native.sha_image;image=images.Image()
        registry=headers.VerifiedRegistry.from_native_oracle(images.rows(image,native),images.proof())
        expected=native.graph(images.controls.material(image))
        formatter=headers.HeaderFormatter(original,lambda value:native.c.digest(value),registry,
            scene_identity=lambda:images.proof()["main_identity"])
        image.block_size=True
        with worker.temporary_hash(native,formatter,lambda:0):
            targets=[("digest",common,"digest"),("graph",native,"graph"),("image",native,"sha_image")]
            with worker.GuardProfiler(targets,identity=lambda:0) as profiler:
                actual=native.graph(images.controls.material(image))
        self.assertEqual(actual,expected);self.assertIs(native.sha_image,original)
        rows=profiler.report()["functions"]
        self.assertEqual((rows["digest"]["calls"],rows["graph"]["calls"],rows["image"]["calls"]),(4,1,3))
        self.assertEqual(Path(profiler.report()["source_provenance"]["digest"]["path"]),common_path)

    def test_source_namespace_refusal_and_profile_is_explicitly_opt_in(self):
        with self.assertRaisesRegex(RuntimeError,"Underived"):
            worker.native_profile_targets(NS(c=NS(__file__=str(HERE/"wrong_common.py"))))
        native=images.native()
        native_path=HERE.parents[1]/"art/cataphract/review/relaxed_idle_r109/native.py"
        native_tree=ast.parse(native_path.read_text())
        selected=[n for n in native_tree.body if (isinstance(n,ast.FunctionDef) and n.name=="action_hash")
            or (isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="sha" for t in n.targets))]
        exec(compile(ast.Module(body=selected,type_ignores=[]),str(native_path),"exec"),native.__dict__)
        common_path=HERE.parents[1]/"art/cataphract/candidates/rear_trim_r7/common.py"
        common_tree=ast.parse(common_path.read_text());common=ModuleType("exact_original_profile_common")
        common.__dict__.update(__file__=str(common_path),hashlib=hashlib,json=json)
        selected=[n for n in common_tree.body if (isinstance(n,ast.FunctionDef) and n.name=="mesh_hash")
            or (isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="digest" for t in n.targets))]
        exec(compile(ast.Module(body=selected,type_ignores=[]),str(common_path),"exec"),common.__dict__)
        native.c=common
        with worker.temporary_hash(native,native.sha_image,lambda:0):
            self.assertEqual(len(worker.native_profile_targets(native)),6)
            common.mesh_hash=lambda value:"detached"
            with self.assertRaisesRegex(RuntimeError,"Unexpected actual"):
                worker.native_profile_targets(native)
        text=(HERE/"header_probe.py").read_text();tree=ast.parse(text)
        main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="main")
        profile=next(n for n in main.body if isinstance(n,ast.If) and ast.unparse(n.test)=="args.profile_guard")
        self.assertTrue(any(isinstance(n,ast.Call) and ast.unparse(n.func)=="GuardProfiler"
                            for n in ast.walk(profile)))
        self.assertIn('"--profile-guard",action="store_true"',text)
        self.assertIn('lambda value:native.c.digest(value)',text)

if __name__=="__main__":unittest.main()
