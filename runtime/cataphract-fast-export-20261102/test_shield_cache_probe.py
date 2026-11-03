"""Delegated test author buffer_peer; Root independently reviews candidate.

Stdlib metadata/entry tests and real NumPy field hashing use controlled images,
collections and Blender ownership fakes. No Blender, image decoder, renderer,
target DLL or saved asset is used. Native geometry/equivalence/RAM are unproven.
"""
import ast
from contextlib import nullcontext
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import Mock, patch

import numpy as np
import shield_cache_probe as probe
from test_shield_library_cache import Environment, Mesh, Object


class Blob:
    def __init__(self, data): self.value, self.reads, self.size = data, 0, len(data)
    @property
    def data(self): self.reads+=1; return self.value


class Image:
    def __init__(self, pointer, payloads=(b"encoded",), *, alpha="STRAIGHT"):
        self.pointer,self.name,self.source,self.type=pointer,"image"+str(pointer),"FILE","IMAGE"
        self.colorspace_settings=NS(name="sRGB");self.alpha_mode=alpha
        self.use_view_as_render,self.use_multiview=False,False
        self.filepath="image.png"
        self.packed_files=[NS(packed_file=Blob(data),filepath="entry"+str(i),view=i,tile_number=1001+i) for i,data in enumerate(payloads)]
        self.packed_file=self.packed_files[0].packed_file if self.packed_files else None
    def as_pointer(self): return self.pointer
    @property
    def size(self): raise AssertionError("Image.size would decode")
    @property
    def channels(self): raise AssertionError("Image.channels would decode")
    @property
    def pixels(self): raise AssertionError("Image.pixels would decode")
    @property
    def is_float(self): raise AssertionError("Image.is_float would decode")


class Fields:
    def __init__(self, count, **values): self.count,self.values=count,values
    def __len__(self): return self.count
    def foreach_get(self, name, target):
        values=self.values[name]
        if len(values)!=target.size:raise AssertionError("Wrong native field buffer")
        target[:]=values


def mesh_fields():
    return NS(vertices=Fields(2,co=[0.,0.,0.,1.,.5,.25]),edges=Fields(2,vertices=[0,1,1,0]),loops=Fields(3,vertex_index=[0,1,0]),
        polygons=Fields(1,material_index=[1],use_smooth=[True]),
        corner_normals=Fields(3,vector=[0.,0.,1.]*3),
        attributes={"sharp_edge":NS(data=Fields(1,value=[True])),"sharp_face":NS(data=Fields(1,value=[False])),"sprite_team":NS(data=Fields(1,value=[.25]))},
        uv_layers=[NS(name="UVMap",active_render=True,active_clone=False,data=Fields(3,uv=[0.,0.,1.,0.,0.,1.]))],
        use_auto_texspace=True,texspace_location=(0.,0.,0.),texspace_size=(1.,1.,1.))


class OwnedMesh(Mesh):
    @property
    def users(self): return sum(ob.data is self for ob in self.env.data.objects)


def source_capture(library_name="Library.001", *, duplicate_origin=False):
    actor=NS(name="NativeActor",as_pointer=lambda:1)
    shield=NS(name=library_name,as_pointer=lambda:2)
    sources={actor.name:actor,shield.name:shield}
    origins={2:("almond_kite/pattern",0)}
    if duplicate_origin:
        another=NS(name="AnotherLibrary",as_pointer=lambda:3);sources[another.name]=another;origins[3]=origins[2]
    case=dict(objects=set(sources),groups={name:"core" if name==actor.name else "shield" for name in sources})
    return NS(sources=sources,cases={"shield_00":case},session=NS(objects=[actor]),shield_cache=NS(origins=origins))


class MetadataTests(unittest.TestCase):
    def test_packed_inventory_reads_every_encoded_payload_without_decode_getters(self):
        image=Image(1,(b"first",b"second"));result=probe.packed_inventory([image])
        self.assertEqual(result[0]["pointer"],1)
        self.assertEqual([row["sha256"] for row in result[0]["packed"]],
                         [hashlib.sha256(value).hexdigest() for value in (b"first",b"second")])
        self.assertEqual([row["bytes"] for row in result[0]["packed"]],[5,6])
        self.assertEqual([entry.packed_file.reads for entry in image.packed_files],[1,1])

    def test_packed_inventory_keeps_original_ids_and_interpretation_classes_separate(self):
        first,second=Image(1),Image(2,alpha="CHANNEL_PACKED")
        result=probe.packed_inventory([first,second])
        self.assertEqual(len(result),2)
        self.assertEqual(result[0]["packed"],result[1]["packed"])
        self.assertNotEqual(result[0]["alpha_mode"],result[1]["alpha_mode"])
        self.assertEqual((first.pointer,second.pointer),(1,2))

    def test_packed_inventory_legacy_single_file_and_finite_id_count(self):
        image=Image(1);image.packed_files=[]
        self.assertEqual(len(probe.packed_inventory([image])[0]["packed"]),1)
        with self.assertRaisesRegex(RuntimeError,"4096"):
            probe.packed_inventory(Image(index) for index in range(4097))

    def test_large_encoded_payload_is_refused_before_acquiring_bytes(self):
        class TooLarge:
            size=1024**3
            @property
            def data(self):raise AssertionError("Must bound packed blob before data read")
        image=Image(1);image.packed_files[0].packed_file=TooLarge();image.packed_file=TooLarge()
        with self.assertRaisesRegex(RuntimeError,"payload|Packed|packed"):
            probe.packed_inventory([image])

    def test_entry_count_and_changed_blob_size_refuse_before_further_hashing(self):
        image=Image(1,tuple(b"x" for _ in range(9)))
        with self.assertRaisesRegex(RuntimeError,"entry count"):
            probe.packed_inventory([image])
        self.assertTrue(all(entry.packed_file.reads==0 for entry in image.packed_files))
        image=Image(2);image.packed_file.size+=1
        with self.assertRaisesRegex(RuntimeError,"size changed"):
            probe.packed_inventory([image])

    def test_shader_image_memo_hashes_once_per_original_id_keeps_interpretations(self):
        first,second=Image(1),Image(2,alpha="CHANNEL_PACKED");memo={}
        a=probe.image_semantic(first,memo);b=probe.image_semantic(first,memo)
        c=probe.image_semantic(second,memo)
        self.assertIs(a,b)
        self.assertEqual(first.packed_file.reads,1)
        self.assertEqual(a["packed_sha256"],c["packed_sha256"])
        self.assertNotEqual(a["alpha_mode"],c["alpha_mode"])

    def test_source_origins_ignore_generated_library_names_but_preserve_native_identity(self):
        baseline,candidate=source_capture("Library.001"),source_capture("Library.999")
        first,second=probe.source_tokens(baseline),probe.source_tokens(candidate)
        self.assertEqual(first["Library.001"],second["Library.999"])
        self.assertEqual(first["NativeActor"],second["NativeActor"])
        self.assertNotEqual(first["NativeActor"],first["Library.001"])
        with self.assertRaisesRegex(RuntimeError,"ambiguous"):probe.source_tokens(source_capture(duplicate_origin=True))

    def test_mesh_fields_have_exact_native_dtypes_shapes_and_preserved_metadata(self):
        arrays={};world=np.array([[0.,0.,0.],[1.,.5,.25]],dtype=np.float64);tri=np.array([[0,1,0]],dtype=np.int32)
        row=probe.mesh_record(mesh_fields(),world,tri,np,arrays,"a")
        self.assertEqual(row["positions"],dict(shape=[2,3],dtype="float32",sha256=hashlib.sha256(world.astype(np.float32).tobytes()).hexdigest()))
        self.assertEqual(row["loops"]["dtype"],"int32")
        self.assertEqual(row["edges"]["shape"],[2,2])
        self.assertEqual(row["smooth"]["dtype"],"bool")
        self.assertEqual(row["sharp_faces"]["dtype"],"bool")
        self.assertEqual(row["corner_normals"]["shape"],[3,3])
        self.assertEqual(row["uvs"][0]["data"]["shape"],[3,2])
        self.assertEqual(row["sprite_team"]["dtype"],"float32")
        records={name:row[name] for name in ("world","triangles","positions","loops","edges","material_indices",
            "smooth","corner_normals","sharp_edges","sharp_faces","sprite_team")}
        records["uv0"]=row["uvs"][0]["data"]
        self.assertEqual(set(arrays),{"a_"+name for name in records})
        for name,metadata in records.items():
            raw=arrays["a_"+name]
            self.assertEqual(metadata["shape"],list(raw.shape))
            if "dtype"in metadata:self.assertEqual(metadata["dtype"],str(raw.dtype))
            self.assertEqual(metadata["sha256"],hashlib.sha256(raw.tobytes()).hexdigest())
        np.testing.assert_array_equal(arrays["a_world"],world)
        np.testing.assert_array_equal(arrays["a_triangles"],tri)

    def test_all_raw_geometry_fields_survive_npz_roundtrip_exactly(self):
        arrays={};world=np.array([[0.,0.,0.],[1.,.5,.25]],dtype=np.float64);tri=np.array([[0,1,0]],dtype=np.int32)
        probe.mesh_record(mesh_fields(),world,tri,np,arrays,"s0")
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"phase.npz";np.savez_compressed(path,**arrays)
            with np.load(path,allow_pickle=False) as restored:
                self.assertEqual(set(restored.files),set(arrays))
                for key,expected in arrays.items():
                    actual=restored[key]
                    self.assertEqual((actual.shape,actual.dtype),(expected.shape,expected.dtype))
                    self.assertEqual(actual.tobytes(),expected.tobytes())

    def test_raw_field_and_phase_budgets_refuse_before_allocation_or_native_read(self):
        class HugeField:
            reads=0
            def __len__(self):return 64*2**20//12+1
            def foreach_get(self,*args):self.reads+=1;raise AssertionError("Oversized native read")
        for oversized_field in (True,False):
            with self.subTest(oversized_field=oversized_field):
                mesh=mesh_fields();huge=HugeField()
                if oversized_field:mesh.vertices=huge
                arrays={} if oversized_field else {"prior":NS(nbytes=384*2**20-64)}
                allocator=Mock(side_effect=AssertionError("Budget must precede np.empty"))
                bounded_np=NS(dtype=np.dtype,float64=np.float64,float32=np.float32,int32=np.int32,bool_=np.bool_,asarray=np.asarray,empty=allocator)
                world=np.zeros((2,3),dtype=np.float64);tri=np.array([[0,1,0]],dtype=np.int32)
                with self.assertRaisesRegex(RuntimeError,"64MiB|384MiB"):
                    probe.mesh_record(mesh,world,tri,bounded_np,arrays,"s0")
                allocator.assert_not_called();self.assertEqual(huge.reads,0)

    def test_comparison_reports_case_material_origin_and_geometry_categories_honestly(self):
        expected=dict(cases={"shield":dict(materials=["native"]),"horse":{}},phases={"0":{"token":{"uv":"same"}}})
        self.assertTrue(probe.compare(expected,copy.deepcopy(expected))["exact"])
        actual=copy.deepcopy(expected);del actual["cases"]["horse"]
        actual["cases"]["shield"]["materials"]=["changed"]
        actual["phases"]["0"]["token"]["uv"]="different"
        actual["phases"]["96"]={"other":{}}
        result=probe.compare(expected,actual)
        self.assertFalse(result["exact"])
        self.assertEqual(result["missing_cases"],["horse"])
        self.assertEqual(result["differing_cases"],["shield"])
        self.assertEqual(result["differing_geometry"],[dict(phase="0",source="token"),dict(phase="96",source="other")])


class OwnershipTests(unittest.TestCase):
    def fixture(self):
        env=Environment();source=Object(env,"Actor",OwnedMesh(env,"SourceMesh",[]))
        clone=Object(env,"Snapshot",OwnedMesh(env,"SnapshotMesh",[]));env.root_collection.objects.link(clone)
        return env,source,clone,NS(sources={"source":source},clones={"source":clone},tiles={},tile_geometry={},shield_cache=env.cache())
    def test_clear_snapshot_removes_only_exclusive_derived_objects_and_meshes(self):
        env,source,clone,cap=self.fixture();mesh=clone.data
        probe.clear_snapshot(cap,env)
        self.assertTrue(clone.deleted and mesh.deleted)
        self.assertFalse(source.deleted or source.data.deleted or env.image.deleted)
        self.assertEqual((cap.clones,cap.tiles,cap.tile_geometry),({},{},{}))
    def test_clear_snapshot_refuses_shared_mesh_or_protected_source_before_deletion(self):
        for shared in (True,False):
            with self.subTest(shared=shared):
                env,source,clone,cap=self.fixture()
                if shared:Object(env,"Foreign",clone.data)
                else:cap.clones={"source":source}
                with self.assertRaisesRegex(RuntimeError,"ownership|exclusive"):probe.clear_snapshot(cap,env)
                self.assertEqual(env.removed_batches,[])
    def test_clear_snapshot_refuses_foreign_object_reference_before_deletion(self):
        env,source,clone,cap=self.fixture();foreign=Object(env,"Foreign");foreign.parent=clone
        with self.assertRaisesRegex(RuntimeError,"foreign|ownership|exclusive"):
            probe.clear_snapshot(cap,env)
        self.assertFalse(clone.deleted);self.assertIs(foreign.parent,clone)
        self.assertEqual(env.removed_batches,[])


class EntryTests(unittest.TestCase):
    def test_entry_start_and_hard_budget_precede_native_import_without_render_or_save(self):
        tree=ast.parse(Path(probe.__file__).read_text());main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="main")
        gate=next(n for n in ast.walk(main) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=="await_start")
        imports=[n for n in ast.walk(main) if isinstance(n,ast.Import) and any(a.name in ("bpy","numpy") for a in n.names)]
        self.assertTrue(imports and all(n.lineno>gate.lineno for n in imports))
        self.assertEqual(probe.MAX_JOB,7*2**29)
        for node in ast.walk(tree):
            if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute):
                self.assertNotIn(node.func.attr,("render","save_mainfile","save_as_mainfile","orphans_purge"))
    def test_bad_job_budget_refuses_before_heavy_native_stage(self):
        common=NS(current_memory_sampler=lambda:(_ for _ in ()).throw(AssertionError("No heavy stage")),
            pin_sources=lambda *a,**k:{},failure_traceback=lambda *a:None)
        for budget in (True,0,probe.MAX_JOB+1,float(probe.MAX_JOB)):
            with self.subTest(budget=budget),tempfile.TemporaryDirectory() as directory:
                root=Path(directory);token=root/"START";out=root/"out";token.write_text(json.dumps(dict(jobCommitLimitBytes=budget)))
                common.validate_paths=lambda *a:(out,root/"scratch",root/"cache")
                args=["probe","--","--start-token",str(token),"--out",str(out),"--scratch",str(root/"scratch"),"--source-ref","a"*40]
                with patch.dict(sys.modules,{"hybrid_batch_probe":common,"material_probe":NS(await_start=lambda path:None)}),patch.object(sys,"argv",args):
                    with self.assertRaisesRegex(RuntimeError,"3.5GiB|hard Job"):probe.main()
                self.assertFalse(out.exists())
    def test_cold_python_entry_from_unrelated_workdir_reaches_deliberate_path_guard(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);env=os.environ.copy();env["PYTHONDONTWRITEBYTECODE"]="1"
            result=subprocess.run([sys.executable,"-B",str(Path(probe.__file__).resolve()),"--",
                "--start-token",str(root/"START"),"--out",str(root/"out"),"--scratch",str(root/"scratch"),
                "--cache",str(root/"missing"),"--source-ref","a"*40],cwd=root,env=env,text=True,capture_output=True,timeout=30)
            self.assertNotEqual(result.returncode,0)
            self.assertIn("Separate owned output",result.stderr)
            self.assertNotIn("ModuleNotFoundError",result.stderr)
            self.assertFalse((root/"out").exists())


class MainFailureTests(unittest.TestCase):
    """Actual main control flow; named fake native/source/image/Exec boundaries."""
    def run_main(self, *, mismatched=False, late_pin=False):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);work=root/"_work";work.mkdir()
            out,scratch,token=(work/name for name in ("output","scratch","START"))
            token.write_text(json.dumps(dict(jobCommitLimitBytes=probe.MAX_JOB)))
            expected={"cases":{"shield":{"material":"expected"}},"phases":{"0":{"origin":{"uv":"same"}}}}
            actual=copy.deepcopy(expected)
            if mismatched:actual["cases"]["shield"]["material"]="different"
            baseline=work/"baseline.json";baseline.write_text(json.dumps(expected))
            state=dict(collected=False,closed=False,pin_failed=False,source_calls=0,image_finishes=0,clear_calls=0,close_calls=0,execution=[])
            class SourceBoundary:
                def __init__(self):
                    self.sources,self.cases=dict.fromkeys(range(170)),dict.fromkeys(range(78))
                    self.images,self.clones=NS(keys={}),{}
                    self.shield_cache=NS(verify=lambda:dict(fake_cache=True),close=self.close)
                def verify(self):
                    state["source_calls"]+=1
                    return {"original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged":True}
                def close(self):
                    state["closed"]=True;state["close_calls"]+=1
                    return dict(complete=True,closed=True,fake_owned_cleanup=True)
            class ImageBoundary:
                def begin_bookend(self):return dict(fake_image_baseline=True)
                def finish_bookend(self):
                    state["image_finishes"]+=1
                    return dict(preserved=True,fake_packed_bookend=True)
            class ExecutionBoundary:
                def __init__(self,*args):pass
                def verify(self,label):state["execution"].append(label);return dict(unchanged=True)
                def receipt(self):return dict(fake_execution=True,stages=list(state["execution"]))
            cap=SourceBoundary()
            def collect(*args):state["collected"]=True;return actual
            def clear(*args):state["clear_calls"]+=1;cap.clones={}
            def pins(*args,**kwargs):
                if late_pin and state["collected"] and state["closed"] and not state["pin_failed"]:
                    state["pin_failed"]=True
                    raise RuntimeError("Injected late committed-source pin failure")
                return {}
            native=NS(policy=NS(ScopedImageBuffers=lambda *args:nullcontext()),frozen=NS(n=object()),Images=object())
            common=NS(current_memory_sampler=lambda:(lambda:dict(private_bytes=1),{}),pin_sources=pins,
                validate_paths=lambda *args:(out,scratch,work/"prepared"),failure_traceback=lambda *args:None)
            modules={"hybrid_batch_probe":common,"material_probe":NS(await_start=lambda path:None),
                "execution_inputs":NS(ExecutionInputs=ExecutionBoundary),
                "bpy":NS(data=NS(filepath="fake.blend",scenes=[],images=[],materials=[]),context=NS(scene=object())),
                "selective":NS(staged=NS(efficient=NS(speed_capture=NS(cache=native)))),
                "assembly_probe":NS(full_capture_class=lambda staged:object()),
                "shield_library_cache":NS(capture_class=lambda *args,**kwargs:lambda *a,**k:cap),
                "image_residency":NS(ImageResidency=lambda *args,**kwargs:ImageBoundary()),
                "source_refs":NS(load_prepared=lambda *args,**kwargs:None),
                "view_probe":NS(verified_preparation=lambda *args:({},dict(first=dict(hit=True)))),
                "loadout":NS()}
            args=["probe","--","--start-token",str(token),"--out",str(out),"--scratch",str(scratch),
                "--source-ref","a"*40,"--arm","cached","--baseline-oracle",str(baseline)]
            raised=None
            with patch.dict(sys.modules,modules),patch.object(sys,"argv",args),patch.object(probe,"ROOT",root), \
                    patch.object(probe,"collect",collect),patch.object(probe,"clear_snapshot",clear):
                try:probe.main()
                except RuntimeError as error:raised=error
            result=json.loads((out/"RESULT.json").read_text())
            return result,state,raised

    def test_actual_main_mismatched_baseline_must_stay_incomplete(self):
        result,state,raised=self.run_main(mismatched=True)
        self.assertFalse(result["complete"],"A nonmatching native numeric oracle must fail closed")
        self.assertIsNotNone(raised)
        self.assertFalse(result["comparison"]["exact"])
        self.assertEqual(result["comparison"]["differing_cases"],["shield"])
        self.assertTrue(result["snapshot_cleanup"]["complete"])
        self.assertTrue(result["cache_cleanup"]["complete"])
        self.assertGreaterEqual(state["clear_calls"],1)
        self.assertIn("final_exit",state["execution"])

    def test_actual_main_late_source_pin_error_cannot_retain_complete_true(self):
        result,state,raised=self.run_main(late_pin=True)
        self.assertFalse(result["complete"],"An exception after numeric collection must clear earlier success")
        self.assertIsNotNone(raised)
        self.assertTrue(state["pin_failed"])
        self.assertIn("late committed-source",result["error"])
        self.assertTrue(result["snapshot_cleanup"]["complete"])
        self.assertTrue(result["cache_cleanup"]["complete"])
        self.assertGreaterEqual(state["source_calls"],2)
        self.assertGreaterEqual(state["close_calls"],1)


if __name__=="__main__":unittest.main()
