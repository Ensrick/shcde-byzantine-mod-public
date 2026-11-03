"""Source-contract/reference-cleanup controls; no actor/native timing evidence."""
import ast
import copy
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np

import actor_warm_probe as worker


class ID:
    def __init__(self,pointer,**fields):self.pointer=pointer;self.__dict__.update(fields)
    def as_pointer(self):return self.pointer


class History:
    """Controlled numeric-diagnostic boundary; native reader tested separately."""
    def __init__(self,*args):self.captures=[]
    def capture(self,label,*args):self.captures.append(label);return dict(label=label)
    def compare(self,left,right):return dict(left=left,right=right)
    def receipt(self):return dict(captures=list(self.captures))


class Tests(unittest.TestCase):
    def test_exact_local_fields_keep_unused_matrix_cache_separate(self):
        key=(("a",(1,)),)
        left={key:dict(fields=dict(vertices="same",normals="same",uv=["same"],materials="same"),unused_prototype_matrix="old")}
        right=copy.deepcopy(left);right[key]["unused_prototype_matrix"]="other"
        proof=worker.compare_local(left,right)
        self.assertEqual(proof["unused_matrix_digest_differences"],1)
        right[key]["fields"]["normals"]="changed"
        with self.assertRaisesRegex(RuntimeError,"local fields differ"):worker.compare_local(left,right)
        with self.assertRaisesRegex(RuntimeError,"coverage differs"):worker.compare_local(left,{})

    def test_actual_signature_is_keyed_by_complete_logical_assignments(self):
        record=NS(logical_assignments=(("b",(2,)),("a",(1,))),prototype=object())
        result=worker.local_signatures({"unstable_name":record},{},lambda *args,**kwargs:dict(matrix="unused",normals="exact"))
        self.assertIn((("a",(1,)),("b",(2,))),result)
        with self.assertRaisesRegex(RuntimeError,"Duplicate descriptor"):
            worker.local_signatures({"first":record,"second":record},{},lambda *args,**kwargs:dict(matrix="unused"))

    def test_source_receipt_observes_local_fields_channels_slots_points_and_snapshot_frame(self):
        material=ID(1);obj=ID(2,data=ID(3),rotation_mode="XYZ",location=(0,0,0),
            material_slots=[NS(link="DATA",material=material)])
        cap=NS(clones={"a":obj},points={"a":np.zeros((1,3))},matrices={"a":np.eye(4)})
        signature=lambda actual:dict(matrix="unused cache",vertices="same",normals="same")
        first=worker.source_receipt(cap,signature,("rotation_mode","location"),np)
        obj.location=(1,0,0)
        self.assertNotEqual(first,worker.source_receipt(cap,signature,("rotation_mode","location"),np))
        obj.location=(0,0,0);cap.points["a"][0,0]=1
        self.assertNotEqual(first,worker.source_receipt(cap,signature,("rotation_mode","location"),np))

    def test_reference_cleanup_always_attempts_and_keeps_primary_first(self):
        calls=[];primary=RuntimeError("comparison failed");secondary=OSError("cleanup failed")
        def success():calls.append("close");return dict(complete=True,remaining_owned_ids=0)
        with self.assertRaises(RuntimeError) as caught:worker.close_reference(NS(close=success),primary)
        self.assertIs(caught.exception,primary);self.assertEqual(calls,["close"])
        def failure():raise secondary
        with self.assertRaises(BaseExceptionGroup) as grouped:worker.close_reference(NS(close=failure),primary)
        self.assertEqual(grouped.exception.exceptions,(primary,secondary))
        with self.assertRaisesRegex(RuntimeError,"cleanup incomplete"):
            worker.close_reference(NS(close=lambda:dict(complete=False,remaining_owned_ids=1)))
        with self.assertRaises(BaseExceptionGroup) as incomplete:
            worker.close_reference(NS(close=lambda:dict(complete=False,remaining_owned_ids=1)),primary)
        self.assertIs(incomplete.exception.exceptions[0],primary)
        self.assertIn("cleanup incomplete",str(incomplete.exception.exceptions[1]))

    def test_native_bootstrap_stays_shared_and_gate_precedes_imports(self):
        tree=ast.parse(Path(worker.__file__).read_text())
        self.assertFalse(any(isinstance(n,ast.Import) and any(a.name in ("bpy","numpy","persistent_join") for a in n.names)
            for n in tree.body))
        main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="main")
        calls=[n for n in ast.walk(main) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=="run"]
        self.assertEqual(len(calls),1)
        self.assertIn("experiment_factory",{kw.arg for kw in calls[0].keywords})
        argv=["probe","--","--full-inventory","--allocator-cache","pressure-released"]
        with patch.object(sys,"argv",argv),self.assertRaisesRegex(RuntimeError,"allocator-cache off"):
            worker.main()

    def test_three_actual_source_transitions_use_fresh_references_and_one_final_guard(self):
        import occluder_join
        import joined_render_catalog
        phase=[None];closed=[]
        prototype=ID(10,data=ID(11))
        record=NS(prototype=prototype,facing_anchor="a",logical_assignments=(("a",(1,)),("b",(1,))))
        arena=NS(records={"joined":record},builder=NS(semantic={}),timings=[],refreshes=0,bytes=1234)
        def snapshot(frame):
            if phase[0] is not None:arena.refreshes+=1
            phase[0]=frame;arena.timings.append(dict(phase=frame,mode="cold-native-join" if len(arena.timings)==0 else "warm-native-mesh-refresh",seconds=.001))
        cap=NS(full_source=True,sources={str(i):None for i in range(170)},cases={str(i):None for i in range(78)},
            render_keys=tuple(str(i) for i in range(74)),render_catalog=NS(arena=arena),snapshot=snapshot,
            clones={name:NS(matrix_world=np.eye(4)) for name in ("a","b")},matrices={name:np.eye(4) for name in ("a","b")})
        guarded=[]
        cap.verify=lambda:guarded.append("once") or dict(original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged=True)
        class Reference:
            def __init__(self,*args,**kwargs):self.render_descriptors={"other_name":record};self.semantic={}
            def build(self):return dict(complete=True,native_geometry_verified=True,render_calls=0,geometry_before={"meshes":80},geometry_after={"meshes":58})
            def close(self):closed.append(phase[0]);return dict(complete=True,remaining_owned_ids=0)
        signature=lambda *args,**kwargs:dict(matrix="unused",vertices=str(phase[0]),normals=str(phase[0]))
        with tempfile.TemporaryDirectory() as directory,patch.dict(sys.modules,{"bpy":object(),"hybrid_batch":NS(TRANSFORMS=()),
                "actor_field_diagnostics":NS(ActorFieldHistory=History)}), \
                patch.object(worker,"material_state",return_value=dict(materials=[])), \
                patch.object(occluder_join,"OccluderJoin",Reference),patch.object(occluder_join,"signature",signature), \
                patch.object(joined_render_catalog,"capture_layout",return_value="same"), \
                patch.object(worker,"source_receipt",return_value="same"):
            result=worker.WarmExperiment(cap,directory,cap.render_keys,list(range(128)),np,None,None,
                lambda *args,**kwargs:None,mode="pbr2x").run()
        self.assertTrue(result["complete"],result)
        self.assertEqual(closed,[96,97,96]);self.assertEqual(guarded,["once"])
        self.assertEqual(result["warm_refreshes"],2)
        self.assertFalse(result["native_pixels_verified"])
        # The shared bootstrap reports total raster views after cleanup.
        self.assertEqual(sum(len(row["packets"]) for row in result["passes"]),0)
        self.assertEqual(result["source_material_borrowing"]["changed"],0)
        self.assertEqual(len(result["incident_field_history"]["captures"]),6)
        # A returned96 mismatch remains a failure, but the fresh third native
        # reference and its cleanup run before the original error is rethrown.
        arena.timings.clear();arena.refreshes=0;phase[0]=None;closed.clear();guarded.clear()
        changed=lambda *args,**kwargs:dict(matrix="unused",uv="later" if len(arena.timings)==3 else "first")
        with tempfile.TemporaryDirectory() as directory,patch.dict(sys.modules,{"bpy":object(),"hybrid_batch":NS(TRANSFORMS=()),
                "actor_field_diagnostics":NS(ActorFieldHistory=History)}), \
                patch.object(worker,"material_state",return_value=dict(materials=[])), \
                patch.object(occluder_join,"OccluderJoin",Reference),patch.object(occluder_join,"signature",changed), \
                patch.object(joined_render_catalog,"capture_layout",return_value="same"), \
                patch.object(worker,"source_receipt",return_value="same"):
            result=worker.WarmExperiment(cap,directory,cap.render_keys,list(range(128)),np,None,None,
                lambda *args,**kwargs:None,mode="pbr2x").run()
        self.assertFalse(result["complete"])
        self.assertIn("local fields differ",result["errors"][0])
        self.assertEqual(closed,[96,97,96]);self.assertEqual(guarded,["once"])
        self.assertTrue(result["poses"][2]["comparison"]["all_local_topology_position_corner_normal_UV_attribute_material_fields_exact"])
        self.assertIn("recovered96_error",result["poses"][2])
        self.assertEqual(len(result["incident_field_history"]["captures"]),6)
        for boundary in ("cleanup","source"):
            arena.timings.clear();arena.refreshes=0;phase[0]=None;closed.clear();guarded.clear()
            source_calls=[]
            def close():
                closed.append(phase[0])
                if boundary=="cleanup" and len(arena.timings)==3:raise RuntimeError("controlled reference cleanup failure")
                return dict(complete=True,remaining_owned_ids=0)
            def source(*args):
                source_calls.append("read")
                return "changed" if boundary=="source" and len(source_calls)==6 else "same"
            with self.subTest(boundary=boundary),tempfile.TemporaryDirectory() as directory, \
                    patch.dict(sys.modules,{"bpy":object(),"hybrid_batch":NS(TRANSFORMS=()),
                        "actor_field_diagnostics":NS(ActorFieldHistory=History)}), \
                    patch.object(worker,"material_state",return_value=dict(materials=[])), \
                    patch.object(occluder_join,"OccluderJoin",Reference),patch.object(Reference,"close",side_effect=close), \
                    patch.object(occluder_join,"signature",changed), \
                    patch.object(joined_render_catalog,"capture_layout",return_value="same"), \
                    patch.object(worker,"source_receipt",side_effect=source):
                result=worker.WarmExperiment(cap,directory,cap.render_keys,list(range(128)),np,None,None,
                    lambda *args,**kwargs:None,mode="pbr2x").run()
            self.assertFalse(result["complete"])
            self.assertIn("ExceptionGroup",result["errors"][0])
            self.assertEqual(closed,[96,97,96]);self.assertEqual(guarded,["once"])
            secondary="controlled reference cleanup failure" if boundary=="cleanup" else "Fresh reference changed"
            self.assertLess(result["errors"][0].index("local fields differ"),result["errors"][0].index(secondary))
        # A failed early snapshot still requires the original source bookend.
        def failed_snapshot(frame):raise RuntimeError("snapshot failed")
        cap.snapshot=failed_snapshot;guarded.clear()
        with tempfile.TemporaryDirectory() as directory,patch.dict(sys.modules,{"bpy":object(),"hybrid_batch":NS(TRANSFORMS=()),
                "actor_field_diagnostics":NS(ActorFieldHistory=History)}), \
                patch.object(worker,"material_state",return_value=dict(materials=[])):
            result=worker.WarmExperiment(cap,directory,cap.render_keys,list(range(128)),np,None,None,
                lambda *args,**kwargs:None,mode="pbr2x").run()
        self.assertFalse(result["complete"]);self.assertEqual(guarded,["once"])
        self.assertIn("snapshot failed",result["errors"][0])


if __name__=="__main__":unittest.main()
