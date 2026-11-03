"""Real cProfile/NumPy receipts; explicit fake actor/RNA boundaries, no Blender."""
import ast
import cProfile
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import assembly_probe as assembly
spec = importlib.util.spec_from_file_location("snapshot_profile_subject", HERE/"snapshot_profile.py")
worker = importlib.util.module_from_spec(spec); spec.loader.exec_module(worker)
WORK = HERE.parents[1]/"_work/cataphract-fast-export-20261102/snapshot_profile_source/tests"


class RNA:
    def __init__(self, pointer, *, data=None, users=0):
        self.pointer, self.data, self.users = pointer, data, users
    def as_pointer(self): return self.pointer


class Collection(list):
    def remove(self, value, **kwargs):
        if value.data is not None: value.data.users -= 1
        super().remove(value)


class Mesh(RNA): pass
class Object(RNA):
    type = "MESH"


def production_bulk_method(api):
    """Compile the unchanged production class body with explicit fake RNA only.

    The substituted base is never reached: bulk mode is seeded before snapshot.
    No implementation statement is rewritten, and no Blender import occurs.
    """
    path=HERE.parent/"cataphract-export-speed-20261029/speed_capture.py"
    tree=ast.parse(path.read_text())
    cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=="LowMemoryCapture")
    cls.bases=[ast.Name(id="object",ctx=ast.Load())]
    module=ast.fix_missing_locations(ast.Module(body=[cls],type_ignores=[]))
    namespace={"bpy":api};exec(compile(module,str(path),"exec"),namespace)
    return namespace["LowMemoryCapture"].clear_tiles


def world_geometry(mesh, matrix):
    p = mesh.points @ np.array(matrix)[:3,:3].T + np.array(matrix)[:3,3]
    return p.copy(), mesh.triangles.copy()


class Tests(unittest.TestCase):
    def setUp(self):
        WORK.mkdir(parents=True, exist_ok=True)
        self.temporary = tempfile.TemporaryDirectory(dir=WORK)
        self.out = Path(self.temporary.name)
    def tearDown(self):
        self.assertTrue(self.out.resolve().is_relative_to(WORK.resolve()))
        self.temporary.cleanup()

    def fixture(self, *, fail_cleanup=None, fail_guard=False, changed_profile=False, bulk=False):
        events, calls, profile_calls = [], [], []
        def update(frame): events.append(("update",frame))
        def advance(frame): events.append(("advance",frame))
        source_meshes = [Mesh(100+i) for i in range(2)]
        sources = {str(i):Object(1+i,data=mesh) for i,mesh in enumerate(source_meshes)}
        cap = NS(s=RNA(9),session=NS(update=update),sources=sources,
            cases={"full":dict(objects=set(sources),advance=advance)},coordinates={},
            clones={},tiles={},tile_geometry={},matrices={},points={},triangles={},
            coordinate_matrices={},phase=None,face=None,maximum=0.)
        objects, meshes = Collection([*sources.values(),cap.s]), Collection(source_meshes)
        cap.s.collection=RNA(10)
        batch_calls=[]
        def batch_remove(*,ids):
            batch_calls.append(tuple(value.as_pointer() for value in ids))
            collection=objects if isinstance(ids[0],Object) else meshes
            for value in ids:collection.remove(value)
        api=NS(types=NS(Object=Object,Mesh=Mesh),data=NS(batch_remove=batch_remove))
        bulk_method=production_bulk_method(api)
        identity = lambda:("fixture.blend",9)
        boundary = assembly.freeze_snapshot_boundary(cap,objects=objects,meshes=meshes,main_identity=identity)
        if bulk:worker.enable_existing_bulk(cap,boundary)
        cap._fixture_bulk_method=bulk_method;cap._fixture_batch_calls=batch_calls
        cap._fixture_objects=objects;cap._fixture_meshes=meshes;cap._fixture_identity=identity
        def snapshot(actual, frame):
            self.assertIs(actual,cap); self.assertFalse(actual.clones)
            calls.append(frame); events.append(("snapshot",frame))
            actual.session.update(frame)
            for case in actual.cases.values(): case["advance"](frame)
            for i,name in enumerate(actual.sources):
                mesh = Mesh(200+len(calls)*10+i,users=1)
                mesh.points = np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]])
                mesh.triangles = np.array([[0,1,2]],dtype=np.int32)
                clone = Object(20+len(calls)*10+i,data=mesh,users=1)
                clone.users_collection=(actual.s.collection,)
                clone.matrix_world = np.eye(4);clone.matrix_world[0,3] = frame/1000
                if changed_profile and len(calls)%2 == 0: clone.matrix_world[0,3] += 1e-8
                actual.clones[name]=clone;objects.append(clone);meshes.append(mesh)
                points,triangles=world_geometry(mesh,clone.matrix_world)
                actual.points[name]=points;actual.triangles[name]=triangles
                actual.matrices[name]=clone.matrix_world.copy()
            actual.phase=frame
        cleanup_calls=[]
        def cleanup(actual,b):
            arm=len(cleanup_calls);cleanup_calls.append(arm)
            # Every actual arm receipt is durable BEFORE first owned removal.
            mode="bare" if arm%2 == 0 else "profiled"
            row=json.loads((self.out/("arm_"+str(arm).zfill(2)+"_"+mode+".json")).read_text())
            self.assertEqual(row["numeric"]["source_objects"],2)
            if mode == "profiled": self.assertTrue((self.out/row["profile"]["archive"]["file"]).exists())
            if fail_cleanup == arm: raise RuntimeError("injected cleanup failure")
            events.append(("cleanup",arm))
            if bulk:return worker.clear_existing_bulk(actual,b,method=bulk_method,objects=objects,meshes=meshes,
                check_boundary=lambda c,b:assembly.assert_snapshot_boundary(c,b,identity))
            return assembly.clear_owned_snapshot(actual,b,objects=objects,meshes=meshes,main_identity=identity)
        def verify(actual):
            self.assertFalse(actual.clones);self.assertEqual(len(calls),6)
            events.append(("verify",))
            if fail_guard: raise RuntimeError("injected final guard failure")
            return {"explicit_fake_guard":True}
        class Profile(cProfile.Profile):
            def runcall(self,function,*args,**kwargs):
                profile_calls.append((function,args));return super().runcall(function,*args,**kwargs)
        runner=worker.SnapshotProfiler(cap,self.out,item={"frames":[i*2+.25 for i in range(128)]},
            source_ref="a"*40,source_files={"test-boundaries":"fake actor/RNA"},snapshot=snapshot,
            boundary=boundary,check_boundary=lambda c,b:assembly.assert_snapshot_boundary(c,b,identity),
            cleanup=cleanup,describe=lambda c:worker.describe_numeric(c,world_geometry),verify=verify,
            callbacks=worker.callback_expectations(cap),geometry_key=worker.code_key(world_geometry),
            boundary_key=worker.code_key(assembly.assert_snapshot_boundary),expected_sources=2,
            expected_contexts=1,profiler_factory=Profile,
            cleanup_strategy="existing_speed_capture_bulk" if bulk else "assembly_individual_control")
        return runner,cap,calls,profile_calls,events,snapshot,cleanup

    def direct_bulk_cleanup(self,runner,cap,*,method=None):
        return worker.clear_existing_bulk(cap,runner.boundary,method=method or cap._fixture_bulk_method,
            objects=cap._fixture_objects,meshes=cap._fixture_meshes,
            check_boundary=lambda c,b:assembly.assert_snapshot_boundary(c,b,cap._fixture_identity))

    def add_facing_boundary(self,cap):
        calls=[]
        def facing(face):
            calls.append(face)
            # Deliberately model actual RNA readback differing from an ideal
            # rotation. The audit must hash this live matrix, not recompute it.
            for name,clone in cap.clones.items():
                clone.matrix_world=cap.matrices[name].copy()
                clone.matrix_world[1,3]=face+.0000002
        cap.facing=facing
        return calls

    def test_default_class_identity_and_explicit_geometry_mixin_are_separate(self):
        class Full:
            def snapshot(self,frame):pass
        class Mixin:
            def world_geometry(self,*args):pass
        self.assertIs(worker.geometry_capture_class(Full,native_float=False),Full)
        candidate=worker.geometry_capture_class(Full,native_float=True,mixin=Mixin)
        self.assertEqual(candidate.__bases__,(Mixin,Full))
        self.assertIs(candidate.snapshot,Full.snapshot)
        with self.assertRaisesRegex(RuntimeError,"Explicit native float"):
            worker.geometry_capture_class(Full,native_float=True)

    def test_all_eight_facing_RNA_fingerprints_are_outside_snapshot_profile_and_repeat_exactly(self):
        runner,cap,*_=self.fixture(bulk=True)
        calls=self.add_facing_boundary(cap)
        runner.facing_audit=lambda c:worker.audit_facings(c,original_geometry=world_geometry,candidate_geometry=world_geometry)
        result=runner.run()
        self.assertEqual(calls,list(range(8))*6)
        self.assertEqual(len(result["facing_arms"]),6)
        self.assertTrue(all(row["exact_all8_facing_numeric_fingerprints_equal"] for row in result["facing_pairs"]))
        self.assertTrue(all(row["phase96_repeat_exact"] for row in result["facing_arms"][-2:]))
        for row in result["facing_arms"]:
            receipt=row["receipt"]
            self.assertEqual(len(receipt["faces"]),8)
            self.assertTrue(receipt["all_candidate_bytes_equal_to_original"])
            self.assertTrue(receipt["actual_clone_RNA_readback"])
            self.assertFalse(receipt["inside_snapshot_timer"])
            self.assertEqual(worker.sha_file(self.out/row["file"]),row["sha256"])
        for row in result["arms"]:
            if row["mode"]=="profiled":
                self.assertEqual(row["profile"]["source_field_counts"]["world_geometry"]["calls"],2)

    def test_facing_bit_mismatch_preserves_snapshot_and_facing_receipts_then_refuses(self):
        runner,cap,*_=self.fixture()
        self.add_facing_boundary(cap)
        def changed(mesh,matrix):
            points,triangles=world_geometry(mesh,matrix)
            points[0,0]+=1e-8
            return points,triangles
        runner.facing_audit=lambda c:worker.audit_facings(c,original_geometry=world_geometry,candidate_geometry=changed)
        with self.assertRaisesRegex(RuntimeError,"actual facing"):runner.run()
        self.assertTrue((self.out/"arm_00_bare.json").exists())
        facing=json.loads((self.out/"arm_00_bare_facings.json").read_text())
        self.assertFalse(facing["all_candidate_bytes_equal_to_original"])
        self.assertGreater(facing["faces"][0]["maximum_candidate_point_difference"],0)
        self.assertEqual(json.loads((self.out/"FAILURE.json").read_text())["stage"],"arm_00_bare_facings")
        self.assertFalse(cap.clones)

    def test_reference_only_facing_record_does_not_claim_a_candidate_comparison(self):
        runner,cap,_,_,_,snapshot,_=self.fixture();snapshot(cap,96)
        self.add_facing_boundary(cap)
        receipt=worker.audit_facings(cap,original_geometry=world_geometry)
        self.assertFalse(receipt["candidate_comparison_executed"])
        self.assertIsNone(receipt["all_candidate_bytes_equal_to_original"])

    def test_live_clone_fingerprint_rejects_signed_zero_bit_difference(self):
        runner,cap,_,_,_,snapshot,_=self.fixture();snapshot(cap,96)
        cap.points["0"][0,1]=-0.
        with self.assertRaisesRegex(RuntimeError,"actual clone RNA"):
            worker.describe_numeric(cap,world_geometry)

    def test_existing_bulk_method_and_individual_protocol_have_identical_six_numeric_receipts(self):
        base=self.out;results=[]
        try:
            for bulk in (False,True):
                self.out=base/str(bulk);self.out.mkdir()
                runner,cap,*_=self.fixture(bulk=bulk)
                results.append(runner.run())
                self.assertEqual(len(cap._fixture_batch_calls),12 if bulk else 0)
                self.assertFalse(cap.clones or cap.points or cap.triangles or cap.matrices)
            self.assertEqual([r["numeric"] for r in results[0]["arms"]],[r["numeric"] for r in results[1]["arms"]])
            self.assertEqual(results[0]["cleanup_strategy"],"assembly_individual_control")
            self.assertEqual(results[1]["cleanup_strategy"],"existing_speed_capture_bulk")
        finally:self.out=base

    def test_existing_bulk_preflights_all_ownership_before_any_batch_removal(self):
        for bad in ("external-object","source-object","source-mesh","duplicate-object","shared-mesh",
                    "foreign-collection","missing-points","original-sets"):
            runner,cap,_,_,_,snapshot,_=self.fixture(bulk=True)
            snapshot(cap,96)
            if bad=="external-object":cap.clones["1"].users=2
            if bad=="source-object":cap.clones["1"]=cap.sources["1"]
            if bad=="source-mesh":cap.clones["1"].data=cap.sources["1"].data
            if bad=="duplicate-object":cap.clones["1"]=cap.clones["0"]
            if bad=="shared-mesh":cap.clones["1"].data=cap.clones["0"].data
            if bad=="foreign-collection":cap.clones["1"].users_collection=(RNA(999),)
            if bad=="missing-points":cap.points.pop("1")
            if bad=="original-sets":cap._speed_original_objects.add(999)
            with self.subTest(bad=bad),self.assertRaises(RuntimeError):self.direct_bulk_cleanup(runner,cap)
            self.assertEqual(cap._fixture_batch_calls,[],bad)

    def test_existing_bulk_checks_exact_remaining_ids_and_empty_cleanup_is_idempotent(self):
        runner,cap,_,_,_,snapshot,_=self.fixture(bulk=True);snapshot(cap,96)
        removed=self.direct_bulk_cleanup(runner,cap)
        self.assertEqual((removed["removed_objects"],removed["removed_meshes"]),(2,2))
        self.assertEqual(self.direct_bulk_cleanup(runner,cap)["removed_objects"],0)
        self.assertEqual(len(cap._fixture_batch_calls),2)
        snapshot(cap,97)
        def unexpected_creation(actual):
            cap._fixture_bulk_method(actual)
            cap._fixture_objects.append(RNA(123456))
        with self.assertRaisesRegex(RuntimeError,"exactly the owned IDs"):
            self.direct_bulk_cleanup(runner,cap,method=unexpected_creation)

    def test_bulk_must_be_enabled_once_before_first_snapshot(self):
        runner,cap,_,_,_,snapshot,_=self.fixture()
        worker.enable_existing_bulk(cap,runner.boundary)
        with self.assertRaisesRegex(RuntimeError,"exactly once"):worker.enable_existing_bulk(cap,runner.boundary)
        other,othercap,_,_,_,othersnapshot,_=self.fixture();othersnapshot(othercap,96)
        with self.assertRaisesRegex(RuntimeError,"before the first"):worker.enable_existing_bulk(othercap,other.boundary)

    def test_six_real_profiles_preserve_control_flow_and_separate_cleanup(self):
        runner,cap,calls,profiles,events,snapshot,cleanup=self.fixture()
        result=runner.run()
        self.assertEqual(calls,[192.25,192.25,194.25,194.25,192.25,192.25])
        self.assertEqual([fn for fn,args in profiles],[snapshot,cleanup]*3)
        self.assertEqual([row["phase"] for row in result["arms"]],[96,96,97,97,96,96])
        self.assertEqual(len(result["pairs"]),3)
        self.assertTrue(all(r["numeric"]["all_numeric_bytes_equal"] for r in result["pairs"]))
        self.assertTrue(all(r["phase96_repeat"]["exact_numeric_receipts_equal"] for r in result["arms"][-2:]))
        self.assertEqual(sum(e[0]=="verify" for e in events),1)
        self.assertFalse(cap.clones);self.assertFalse(result["native_execution"])
        self.assertTrue(result["final_clones_empty"])
        self.assertFalse(result["rgb_rendered"] or result["persistent_cache"] or result["installed"])
        self.assertTrue((self.out/"PROFILE.json").is_file())
        self.assertEqual(len(list(self.out.glob("*.pstats"))),6)
        for row in result["arms"]:
            self.assertEqual(row["includes_profiler_overhead"],row["mode"]=="profiled")
            self.assertFalse(row["cleanup_and_guard_in_snapshot_timer"])
            self.assertFalse(row["cleanup"]["snapshot_profiler_includes_cleanup"])
            if row["mode"]=="profiled":
                report=row["profile"]
                self.assertLessEqual(len(report["top30_self"]),30)
                self.assertLessEqual(len(report["top30_cumulative"]),30)
                self.assertEqual(report["carrier_callbacks"]["expected"],1)
                self.assertEqual(report["carrier_callbacks"]["observed"],1)
                self.assertEqual(report["source_field_counts"]["world_geometry"]["calls"],2)
                self.assertIsNone(report["source_field_counts"]["RNA_operations"]["new_from_object"]["calls"])
                self.assertEqual(row["cleanup"]["profile"]["carrier_callbacks"]["observed"],0)
                self.assertEqual(row["cleanup"]["profile"]["carrier_callbacks"]["expected"],0)

    def test_real_numeric_differences_are_reported_without_tolerance_acceptance(self):
        result=self.fixture(changed_profile=True)[0].run()
        pair=result["pairs"][0]["numeric"]
        self.assertFalse(pair["all_numeric_bytes_equal"])
        self.assertFalse(pair["tolerance_acceptance"])
        self.assertGreater(pair["fields"]["points"]["maximum_abs_difference"],0)
        self.assertEqual(pair["fields"]["triangles"]["byte_equal"],2)

    def test_arm_receipts_survive_later_cleanup_failure(self):
        runner,*_=self.fixture(fail_cleanup=1)
        with self.assertRaisesRegex(RuntimeError,"injected cleanup failure"): runner.run()
        self.assertTrue((self.out/"arm_01_profiled.json").exists())
        self.assertTrue((self.out/"arm_01_profiled_snapshot.pstats").exists())
        self.assertFalse((self.out/"PROFILE.json").exists())
        failure=json.loads((self.out/"FAILURE.json").read_text())
        self.assertEqual(failure["stage"],"arm_01_profiled_cleanup")

    def test_final_guard_failure_preserves_all_six_durable_arm_receipts(self):
        runner,*_=self.fixture(fail_guard=True)
        with self.assertRaisesRegex(RuntimeError,"final guard failure"): runner.run()
        self.assertEqual(len([p for p in self.out.glob("arm_*.json") if "cleanup" not in p.name]),6)
        self.assertFalse((self.out/"PROFILE.json").exists())
        self.assertEqual(json.loads((self.out/"FAILURE.json").read_text())["stage"],"final_source_guard")

    def test_live_clone_geometry_mismatch_refuses_before_fingerprint(self):
        runner,cap,calls,*_=self.fixture()
        runner.snapshot(cap,96)
        cap.points["0"][0,0]+=.01
        with self.assertRaisesRegex(RuntimeError,"actual clone RNA"):
            worker.describe_numeric(cap,world_geometry)

    def test_changed_full_inventory_refuses_before_snapshot(self):
        runner,cap,calls,*_=self.fixture()
        runner.expected_sources=170
        with self.assertRaisesRegex(RuntimeError,"Exact full source"):runner.run()
        self.assertEqual(calls,[])

    def test_profile_source_identity_distinguishes_same_named_functions(self):
        def advance(): return None
        def other(): return None
        other.__name__="advance"
        self.assertNotEqual(worker.code_key(advance),worker.code_key(other))
        with self.assertRaisesRegex(RuntimeError,"source-code"):worker.code_key(len)

    def test_plain_builtin_name_matches_are_not_reported_as_RNA_calls(self):
        def ordinary():
            value={};value.update({"plain":True})
            values=[1];values.remove(1)
        profile=cProfile.Profile();profile.runcall(ordinary)
        callbacks=dict(callbacks=0,code_counts={},session_update=worker.code_key(ordinary))
        result=worker.profile_report(profile,self.out/"ordinary.pstats",callbacks=callbacks,
                                     geometry_key=worker.code_key(ordinary))
        for label in ("update","remove"):
            row=result["source_field_counts"]["RNA_operations"][label]
            with self.subTest(label=label):
                self.assertFalse(row["visible"])
                self.assertIsNone(row["calls"])
                self.assertTrue(row["unqualified_builtin_name_candidates"])

    def test_artifact_bounds_refuse_overwrite_nonfinite_and_excessive_output(self):
        path=self.out/"data.json"
        worker.write_json(path,{"ok":True})
        with self.assertRaises(FileExistsError):worker.write_json(path,{"changed":True})
        with self.assertRaises(ValueError):worker.write_json(self.out/"nan.json",{"bad":float("nan")})
        with patch.object(worker,"MAX_JSON_BYTES",1),self.assertRaisesRegex(RuntimeError,"8MiB"):
            worker.write_json(self.out/"big.json",{"bad":True})
        self.assertFalse((self.out/"big.json").exists())
        profile=cProfile.Profile();profile.runcall(lambda:None)
        callbacks=dict(callbacks=0,code_counts={},session_update=worker.code_key(lambda:None))
        with patch.object(worker,"MAX_PROFILE_BYTES",1),self.assertRaisesRegex(RuntimeError,"16MiB"):
            worker.profile_report(profile,self.out/"big.pstats",callbacks=callbacks,geometry_key=worker.code_key(lambda:None))

    def test_job_cap_requires_real_positive_integer_at_most_four_gib(self):
        self.assertEqual(worker.validate_budget(4*2**30),4*2**30)
        for value in (False,0,-1,4.0*2**30,4*2**30+1):
            with self.subTest(value=value),self.assertRaisesRegex(RuntimeError,"4GiB"):worker.validate_budget(value)

    def test_main_source_and_job_gates_precede_native_imports(self):
        events=[]
        def sources(ref):events.append("sources");return {}
        def gate(token):events.append("job");raise RuntimeError("gate refused")
        argv=["blender","--","--source-ref","a"*40,"--start-token",str(self.out/"START"),
              "--out",str(self.out/"out"),"--scratch",str(self.out/"scratch")]
        with patch.object(worker.sys,"argv",argv),patch.object(worker,"committed_sources",side_effect=sources), \
             patch.object(assembly,"await_budget",side_effect=gate),self.assertRaisesRegex(RuntimeError,"gate refused"):
            worker.main()
        self.assertEqual(events,["sources","job"])
        tree=ast.parse((HERE/"snapshot_profile.py").read_text())
        self.assertFalse(any(alias.name.split(".")[0] in ("bpy","selective","numpy")
            for node in tree.body if isinstance(node,(ast.Import,ast.ImportFrom)) for alias in node.names))
        self.assertFalse((self.out/"out").exists())


if __name__ == "__main__": unittest.main()
