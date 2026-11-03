"""Planner/typed record/worker lifecycle boundaries; no Blender/native render."""
import ast
import copy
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
sys.path.insert(0,str(HERE))
import occluder_join as subject


class Material:
    def __init__(self,pointer): self.pointer = pointer
    def as_pointer(self): return self.pointer


def cases():
    objects = {"body","helmet","brooch","horse","shield","trim"}
    result = {}
    for key,role,variant in (("core","core",0),("horse","horse",0),("shield_a","shield",0),("shield_b","shield",1)):
        groups = {name:("horse" if name == "horse" else "shield" if name == "shield" else "core") for name in objects}
        slots = {name:[Material(100+index+(variant*1000 if name == "trim" else 0))] for index,name in enumerate(sorted(objects))}
        result[key] = dict(objects=objects,groups=groups,role=role,slots=slots)
    return result


class Data:
    def __init__(self,values,field): self.values,self.field = np.array(values),field
    def __len__(self): return len(self.values)
    def foreach_get(self,field,output):
        if field != self.field: raise AssertionError((field,self.field))
        output[:] = self.values.ravel()


class Rows:
    def __init__(self,**columns): self.columns = {key:np.array(value) for key,value in columns.items()}
    def __len__(self): return len(next(iter(self.columns.values())))
    def foreach_get(self,name,target): target[:] = self.columns[name].ravel()


class Attributes(dict):
    def __iter__(self): return iter(self.values())


class UVs(list): active_index = 0


def mesh_object(material=101,tagged=False):
    attrs = Attributes()
    for name,kind,domain,field,values in (
        ("custom_normal","INT16_2D","CORNER","value",[[12,-24]]*3),
        ("sprite_team","FLOAT","FACE","value",[[.5]]),
        ("CAT_Native_Coord_0","FLOAT_VECTOR","POINT","vector",[[1,2,3],[4,5,6],[7,8,9]])):
        attrs[name] = NS(name=name,data_type=kind,domain=domain,data=Data(values,field))
    if tagged:
        for name,domain,values in ((subject.TAGS[0],"FACE",[[7]]),(subject.TAGS[1],"CORNER",[[0],[1],[2]])):
            attrs[name] = NS(name=name,data_type="INT",domain=domain,data=Data(values,"value"))
    uv = NS(name="UVMap",active_render=True,active_clone=True,data=Rows(uv=[[0.,0.],[1.,0.],[0.,1.]]))
    mesh = NS(vertices=Rows(co=[[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]]),edges=Rows(vertices=[[0,1],[1,2],[2,0]]),
        loops=Rows(vertex_index=[0,1,2],edge_index=[0,1,2]),
        polygons=Rows(material_index=[0],loop_start=[0],loop_total=[3]),
        loop_triangles=Rows(loops=[[0,1,2]],polygon_index=[0]),corner_normals=Rows(vector=[[0.,0.,1.]]*3),
        uv_layers=UVs([uv]),attributes=attrs,materials=[Material(material)],calc_loop_triangles=lambda:None)
    return NS(data=mesh,matrix_world=np.diag([1.75,1.75,1.75,1.]))


def record():
    result = NS()
    result.keys = np.array([[1,10],[1,11],[1,12],[2,0],[2,1],[2,2]],np.int32)
    result.position = np.arange(18,dtype=np.float64).reshape(6,3)/10
    result.normal = np.tile([0.,0.,1.],(6,1))
    result.materials = np.array([101]*3+[102]*3,np.uint64)
    result.fields = {"uv:UVMap":np.arange(12,dtype=np.float32).reshape(6,2)/16,
        "attr:custom_normal":np.tile(np.array([42,-12],np.int16),(6,1))}
    result.present = {name:np.ones(6,np.bool_) for name in result.fields}
    result.schema = {"uv:UVMap":("CORNER","FLOAT2"),"attr:custom_normal":("CORNER","INT16_2D")}
    result.bytes = sum(value.nbytes for value in (result.keys,result.position,result.normal,result.materials,*result.fields.values()))
    result.order = subject.canonical_order(result.keys)
    return result


def reorder(result,indices):
    result = copy.deepcopy(result)
    for name in ("keys","position","normal","materials"): setattr(result,name,getattr(result,name)[indices])
    result.fields = {name:values[indices] for name,values in result.fields.items()}
    result.present = {name:values[indices] for name,values in result.present.items()}
    result.order = subject.canonical_order(result.keys)
    return result


worker_spec = importlib.util.spec_from_file_location("occluder_join_probe_subject",HERE/"occluder_join_probe.py")
worker = importlib.util.module_from_spec(worker_spec); worker_spec.loader.exec_module(worker)


class Tests(unittest.TestCase):
    def test_ray_state_reads_scalar_string_enum_and_numeric_array_rna_subclasses(self):
        # Native StringProperty/EnumProperty do not expose numeric is_array.
        props = [NS(identifier="rna_type",type="POINTER"),
            NS(identifier="name",type="STRING"),NS(identifier="mode",type="ENUM")]
        values = dict(name="CyclesVisibilitySettings",mode="AUTO")
        for name,kind,value,is_array in (("enabled","BOOLEAN",True,False),("samples","INT",7,False),
                ("weight","FLOAT",.25,False),("channels","BOOLEAN",(True,False),True),
                ("indices","INT",(2,3),True),("weights","FLOAT",(.25,.75),True)):
            props.append(NS(identifier=name,type=kind,is_array=is_array)); values[name] = value
        cycles = NS(bl_rna=NS(properties=props),**values)
        obj = NS(**{name:False for name in subject.FLAGS},color=(1.,.5,.25,1.),lightgroup="",
            cycles=cycles,light_linking=NS(receiver_collection=Material(811),blocker_collection=None))
        before = subject.ray_key(obj)
        result = json.loads(before)
        self.assertEqual(result["cycles"],values|dict(channels=[True,False],indices=[2,3],weights=[.25,.75]))
        self.assertEqual(result["light_linking"],dict(receiver_collection=811,blocker_collection=None))
        for name,value in (("name","Other"),("mode","MANUAL"),("enabled",False),("samples",8),
                           ("weight",.5),("channels",(False,False)),("indices",(2,4)),("weights",(.5,.5))):
            old = getattr(cycles,name); setattr(cycles,name,value)
            self.assertNotEqual(subject.ray_key(obj),before,name)
            setattr(cycles,name,old)

    def test_ray_state_does_not_guess_missing_numeric_metadata_or_nonfinite_values(self):
        prop = NS(identifier="weight",type="FLOAT")
        obj = NS(**{name:False for name in subject.FLAGS},color=(1.,1.,1.,1.),
            cycles=NS(bl_rna=NS(properties=[prop]),weight=.25))
        with self.assertRaises(AttributeError): subject.ray_key(obj)
        prop.is_array = False; obj.cycles.weight = float("nan")
        with self.assertRaises(ValueError): subject.ray_key(obj)

    def test_empty_complete_mesh_arrays_have_stable_hashes(self):
        import hashlib
        self.assertEqual(subject.digest(np.empty((0,3),np.float32)),hashlib.sha256(b"").hexdigest())

    def test_constant_global_membership_cohorts_do_not_duplicate_body_by_appearance_or_family(self):
        data = cases(); plan = subject.plan_hidden(data,tuple(data))
        self.assertEqual(len(plan["families"]),3)
        self.assertEqual(plan["varying_names"],("trim",))
        grouped = [name for cohort in plan["constant_cohorts"] for name in cohort]
        self.assertEqual(len(grouped),len(set(grouped)))
        self.assertEqual(set(grouped),{"body","helmet","brooch","horse","shield"})
        self.assertTrue(any({"body","helmet","brooch"} <= set(group) for group in plan["constant_cohorts"]))
        self.assertNotIn("trim",grouped)
        self.assertGreater(plan["source_material_assignments"],len(plan["families"]))

    def test_plan_scope_refuses_unknown_fourth_hidden_set_and_duplicate_catalog(self):
        data = cases()
        with self.assertRaises(ValueError): subject.plan_hidden(data,("core","core"))
        data["other"] = copy.deepcopy(data["core"]); data["other"]["groups"]["body"] = "other"
        with self.assertRaises(ValueError): subject.plan_hidden(data,tuple(data))

    def test_transform_classification_retains_nonuniform_mirror_and_singular_per_pose(self):
        self.assertFalse(subject.transform_reasons(np.eye(4)))
        uniform = np.diag([1.75,1.75,1.75,1.]); self.assertFalse(subject.transform_reasons(uniform))
        for matrix in (np.diag([2,1,1,1]),np.diag([-1,1,1,1]),np.diag([0,1,1,1]),np.full((4,4),np.nan)):
            self.assertTrue(subject.transform_reasons(matrix))

    def test_public_attribute_layouts_preserve_signed_short_bool_float_and_byte_colors(self):
        examples = {"FLOAT":("value",[[.1],[.2]]),"FLOAT_VECTOR":("vector",[[1,2,3],[4,5,6]]),
            "FLOAT2":("vector",[[.1,.2],[.3,.4]]),"INT":("value",[[-99],[2**30]]),
            "INT8":("value",[[-128],[127]]),"BOOLEAN":("value",[[True],[False]]),
            "INT16_2D":("value",[[-32768,32767],[4,-5]]),"INT32_2D":("value",[[-2**30,2**30],[4,-5]]),
            "FLOAT_COLOR":("color",[[.1,.2,.3,.4],[.5,.6,.7,.8]])}
        for kind,(field,values) in examples.items():
            attr = NS(name="field",data_type=kind,domain="CORNER",data=Data(values,field))
            result = subject.attribute(attr)
            self.assertEqual(result.dtype,np.dtype(subject.LAYOUT[kind][1]))
            np.testing.assert_array_equal(result,np.array(values,dtype=result.dtype))
        original = np.array([[0,1,127,255],[3,19,128,254]],np.uint8)
        color = NS(name="color",data_type="BYTE_COLOR",domain="POINT",data=Data(original.astype(np.float32)/255,"color_srgb"))
        np.testing.assert_array_equal(subject.attribute(color),original)
        with self.assertRaises(ValueError): subject.attribute(NS(name="unknown",data_type="STRING",domain="POINT"))

    def test_record_sort_preserves_triangle_winding_under_permutation_and_cyclic_order(self):
        original = record(); candidate = reorder(original,[4,5,3,2,0,1])
        result = subject.compare_records(original,candidate)
        self.assertEqual(result["triangles"],2); self.assertTrue(result["winding_and_material_identity_exact"])
        with self.assertRaisesRegex(RuntimeError,"winding"):
            subject.compare_records(original,reorder(original,[2,1,0,3,4,5]))

    def test_world_normal_uv_signed_zero_and_material_changes_fail_instead_of_repairs(self):
        original = record()
        for field in ("position","normal","materials","uv"):
            candidate = copy.deepcopy(original)
            if field == "position": candidate.position[0,0] += 5e-6
            if field == "normal": candidate.normal[0,2] = -1
            if field == "materials": candidate.materials[0] += 1
            if field == "uv": candidate.fields["uv:UVMap"][0,0] = -0.
            with self.assertRaises(RuntimeError): subject.compare_records(original,candidate)
        candidate = copy.deepcopy(original); candidate.position[0,0] += 1e-7
        self.assertTrue(subject.compare_records(original,candidate)["passed"])

    def test_missing_attribute_values_only_ignored_where_original_attribute_absent(self):
        original,candidate = record(),record()
        original.present["attr:custom_normal"][0] = False
        candidate.fields["attr:custom_normal"][0] = [-8,-9]
        self.assertTrue(subject.compare_records(original,candidate)["passed"])
        original.present["attr:custom_normal"][0] = True
        with self.assertRaises(RuntimeError): subject.compare_records(original,candidate)

    def test_typed_population_budget_refuses_before_payload_allocation(self):
        mesh = NS(calc_loop_triangles=lambda:None,loop_triangles=range(2_000_000),attributes=[],uv_layers=[])
        with patch.object(subject.np,"empty",side_effect=AssertionError("No allocation permitted")):
            with self.assertRaisesRegex(ValueError,"128MiB"): subject.CornerRecords([(NS(data=mesh),0)],semantic={})

    def test_actual_reader_and_complete_copy_signature_use_typed_native_rows(self):
        original,candidate = mesh_object(),mesh_object(201,tagged=True)
        semantic = {201:101}
        self.assertEqual(subject.signature(original),subject.signature(candidate,semantic=semantic))
        before = subject.CornerRecords([(original,7)],semantic=semantic)
        after = subject.CornerRecords([(candidate,None)],semantic=semantic)
        proof = subject.compare_records(before,after)
        self.assertEqual(proof["triangles"],1)
        self.assertIn("attr:custom_normal",proof["exact_fields"])
        self.assertIn("attr:CAT_Native_Coord_0",proof["exact_fields"])
        self.assertEqual(after.fields["attr:custom_normal"].dtype,np.dtype("i2"))
        candidate.data.attributes["CAT_Native_Coord_0"].data.values[0,0] += 1
        with self.assertRaisesRegex(RuntimeError,"exact field"):
            subject.compare_records(before,subject.CornerRecords([(candidate,None)],semantic=semantic))

    def test_worker_budget_receipt_and_real_guard_key(self):
        for value in (True,0,-1,worker.MAX_JOB_BYTES+1):
            with self.assertRaises(RuntimeError): worker.validate_budget(value)
        good = dict(complete=True,native_geometry_verified=True,source_hidden_sets=3,source_material_assignments=5,
            geometry_not_duplicated=True,render_calls=0,pool_integrated=False)
        self.assertIs(worker.require_build(good),good)
        for key,value in (("native_geometry_verified",False),("source_hidden_sets",2),("pool_integrated",True),
                          ("geometry_not_duplicated",False)):
            with self.assertRaises(RuntimeError): worker.require_build(good|{key:value})
        source = ast.parse((HERE.parents[1]/"art/cataphract/production/full_variants_20261028/capture.py").read_bytes())
        cls = next(n for n in source.body if isinstance(n,ast.ClassDef) and n.name == "Capture")
        verify = next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name == "verify")
        keys = [n.value for n in ast.walk(verify) if isinstance(n,ast.Constant) and isinstance(n.value,str)]
        self.assertIn(worker.SOURCE_OK,keys)

    def test_worker_failures_still_attempt_cleanup_source_image_and_snapshot_bookends(self):
        for failing in ("build","close","image","none_close","none_image",None):
            events = []
            class Owner:
                def build(self):
                    events.append("build")
                    if failing == "build": raise RuntimeError("injected build")
                    return dict(complete=True,native_geometry_verified=True,source_hidden_sets=3,
                        source_material_assignments=5,geometry_not_duplicated=True,render_calls=0,pool_integrated=False)
                def close(self):
                    events.append("close")
                    if failing == "close": raise RuntimeError("injected close")
                    return None if failing == "none_close" else dict(complete=True)
            class Images:
                def begin_bookend(self): events.append("image_before"); return {"ready":True}
                def finish_bookend(self):
                    events.append("image_after")
                    if failing == "image": raise RuntimeError("injected image")
                    return None if failing == "none_image" else dict(preserved=True)
            def guard(): events.append("source_guard"); return {"preserved":True}
            def clear(): events.append("snapshot_clear"); return {"complete":True}
            with tempfile.TemporaryDirectory() as directory:
                result = worker.run_no_render(adapter_factory=Owner,source_guard=guard,state=lambda:{"identity":1},
                    images=Images(),clear_snapshot=clear,stage=lambda *a:None,out=Path(directory))
                self.assertEqual(result["complete"],failing is None)
                self.assertEqual(events.count("source_guard"),2)
                self.assertIn("snapshot_clear",events); self.assertIn("image_after",events)
                self.assertTrue((Path(directory)/"EXPERIMENT.json").exists())
                self.assertFalse((Path(directory)/"API_PROBE.json").exists())

    def test_worker_start_precedes_assets_and_native_import(self):
        tree = ast.parse((HERE/"occluder_join_probe.py").read_bytes())
        main = next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name == "main")
        imports = [n.lineno for n in ast.walk(main) if isinstance(n,ast.Import) and any(a.name == "bpy" for a in n.names)]
        budget = [n.lineno for n in ast.walk(main) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id == "validate_budget"]
        execution = [n.lineno for n in ast.walk(main) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id == "ExecutionInputs"]
        self.assertLess(budget[0],imports[0]); self.assertLess(budget[0],execution[0])


if __name__ == "__main__": unittest.main(verbosity=2)
