"""Finite engine control-flow/field controls only; no Blender or GPU launch."""
import ast
import importlib.util
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("finite_eevee_candidate",HERE/"eevee_batch_probe.py")
probe=importlib.util.module_from_spec(spec); spec.loader.exec_module(probe)
engine_spec=importlib.util.spec_from_file_location("finite_eevee_engine",HERE/"eevee_probe.py")
engine=importlib.util.module_from_spec(engine_spec); engine_spec.loader.exec_module(engine)


def scene():
    prop=NS(type="INT",is_readonly=False,hard_min=1,hard_max=4096)
    return NS(render=NS(engine="CYCLES"),cycles=NS(samples=64,use_denoising=False,use_adaptive_sampling=False),
        eevee=NS(taa_render_samples=17,use_raytracing=False,use_fast_gi=False,
                 bl_rna=NS(properties={"taa_render_samples":prop})))


class Adapter:
    def __init__(self):
        self.scene=scene(); self.calls=[]; self.closed=0; self.finished=0
        self.prepared=0; self.whole_calls=0; self.renderer_attempts=[]
        self.fail_render=None; self.fail_close=False; self.fail_verify=False; self.change_signature=False
    def update_passes(self): pass
    def render(self,*,first):
        self.calls.append((self.scene.render.engine,first,self.scene.eevee.taa_render_samples))
        self.renderer_attempts.append(self.scene.render.engine)
        if len(self.calls)==self.fail_render: raise RuntimeError("primary native field error")
        return {"four":len(self.calls)},dict(render_seconds=.1,read_and_crop_seconds=.02,entries=4)
    def signature(self): return "changed" if self.change_signature and len(self.calls)>1 else "fixed"
    def archive(self,label,records): return dict(label=label,arrays=4)
    def compare(self,records,reference): return dict(exact=records==reference,quality_equivalence_verified=False)
    def finish_packed(self): self.finished+=1
    def prepare_without_render(self): self.prepared+=1
    def whole_controls(self,configure):
        self.whole_calls+=1
        configure(self.scene,"BLENDER_EEVEE_NEXT")
        return [dict(engine="CYCLES"),dict(engine="BLENDER_EEVEE_NEXT")]
    def close(self):
        self.closed+=1
        if self.fail_close: raise RuntimeError("cleanup evidence error")
    def verify(self):
        if self.fail_verify: raise RuntimeError("source guard error")
        return dict(original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged=True)


class SequenceTests(unittest.TestCase):
    def run_experiment(self,adapter,out):
        return probe.EeveeBatchExperiment(adapter,engine.configure_engine,out,lambda *a,**k:None).run()

    def test_real_control_loop_orders_two_cycles_cold_three_hot_and_bookend(self):
        adapter=Adapter()
        with tempfile.TemporaryDirectory() as folder:
            result=self.run_experiment(adapter,folder)
            self.assertTrue(result["complete"])
            self.assertFalse(result["quality_equivalence_verified"])
            self.assertFalse(result["promoted"])
            expected=[("cycles_first","CYCLES"),("cycles_repeat","CYCLES"),
                ("eevee_cold","BLENDER_EEVEE_NEXT"),("eevee_hot1","BLENDER_EEVEE_NEXT"),
                ("eevee_hot2","BLENDER_EEVEE_NEXT"),("eevee_hot3","BLENDER_EEVEE_NEXT"),
                ("cycles_bookend","CYCLES")]
            self.assertEqual([(r["label"],r["engine"]) for r in result["passes"]],expected)
            self.assertEqual([r[0] for r in adapter.calls],[row[1] for row in probe.SEQUENCE])
            self.assertEqual([r[1] for r in adapter.calls],[True]+[False]*6)
            self.assertTrue(all(samples==64 for e,_,samples in adapter.calls if e=="BLENDER_EEVEE_NEXT"))
            self.assertEqual(adapter.scene.render.engine,"CYCLES")
            self.assertEqual(adapter.scene.eevee.taa_render_samples,17)
            self.assertEqual(adapter.closed,1)
            self.assertEqual(adapter.finished,1)
            saved=json.loads((Path(folder)/"COMPARISON.json").read_text())
            self.assertEqual(len(saved["passes"]),7)
            self.assertIn("whole_actor_controls",saved)
            self.assertEqual(adapter.prepared,0)
            self.assertEqual(adapter.whole_calls,1)
            self.assertEqual(result["renderer_order"],[row[1] for row in probe.SEQUENCE])
            self.assertTrue(result["cycles_reference_available"])

    def test_explicit_eevee_only_never_renders_cycles_or_whole_actor(self):
        adapter=Adapter()
        with tempfile.TemporaryDirectory() as folder:
            result=probe.EeveeBatchExperiment(adapter,engine.configure_engine,folder,
                lambda *a,**k:None,sequence="eevee-only").run()
            self.assertTrue(result["complete"])
            self.assertEqual(adapter.prepared,1)
            self.assertEqual(adapter.whole_calls,0)
            self.assertEqual([c[0] for c in adapter.calls],["BLENDER_EEVEE_NEXT"]*4)
            self.assertEqual([c[1] for c in adapter.calls],[False]*4)
            self.assertEqual([r["label"] for r in result["passes"]],
                ["eevee_cold","eevee_hot1","eevee_hot2","eevee_hot3"])
            self.assertEqual(result["reference_label"],"eevee_cold")
            self.assertFalse(result["cycles_reference_available"])
            self.assertFalse(result["quality_equivalence_verified"])
            self.assertEqual(result["completed_context_renders"],16)
            self.assertEqual(result["renderer_attempt_order"],["BLENDER_EEVEE_NEXT"]*4)
            self.assertEqual(result["whole_actor_controls"],[])
            self.assertEqual(adapter.scene.render.engine,"CYCLES")
            self.assertEqual(adapter.scene.eevee.taa_render_samples,17)

    def test_eevee_only_render_failure_restores_without_a_cycles_call(self):
        adapter=Adapter(); adapter.fail_render=2
        with tempfile.TemporaryDirectory() as folder:
            result=probe.EeveeBatchExperiment(adapter,engine.configure_engine,folder,
                lambda *a,**k:None,sequence="eevee-only").run()
            self.assertFalse(result["complete"])
            self.assertEqual(result["renderer_attempt_order"],["BLENDER_EEVEE_NEXT"]*2)
            self.assertEqual(result["renderer_order"],["BLENDER_EEVEE_NEXT"])
            self.assertIn("primary native field error",result["errors"][0])
            self.assertEqual(adapter.scene.render.engine,"CYCLES")
            self.assertEqual(adapter.scene.eevee.taa_render_samples,17)
            self.assertEqual(adapter.whole_calls,0)

    def test_unknown_sequence_refuses_before_any_preparation_or_render(self):
        adapter=Adapter()
        with self.assertRaises(ValueError):
            probe.EeveeBatchExperiment(adapter,engine.configure_engine,"unused",
                lambda *a,**k:None,sequence="fast")
        self.assertEqual(adapter.calls,[])
        self.assertEqual(adapter.prepared,0)

    def test_render_failure_keeps_completed_passes_primary_error_and_restores(self):
        adapter=Adapter(); adapter.fail_render=4
        with tempfile.TemporaryDirectory() as folder:
            result=self.run_experiment(adapter,folder)
            self.assertFalse(result["complete"])
            self.assertEqual(len(result["passes"]),3)
            self.assertIn("primary native field error",result["errors"][0])
            self.assertEqual(adapter.scene.render.engine,"CYCLES")
            self.assertEqual(adapter.scene.eevee.taa_render_samples,17)
            self.assertEqual(adapter.closed,1)
            self.assertTrue((Path(folder)/"FAILED.log").is_file())

    def test_cleanup_and_guard_failures_do_not_clobber_primary_render_error(self):
        adapter=Adapter(); adapter.fail_render=3; adapter.fail_close=True; adapter.fail_verify=True
        with tempfile.TemporaryDirectory() as folder:
            result=self.run_experiment(adapter,folder)
            self.assertIn("primary native field error",result["errors"][0])
            self.assertIn("cleanup evidence error",result["restoration_errors"][0])
            self.assertIn("source guard error",result["source_guard_error"])
            self.assertFalse(result["complete"])
            self.assertEqual(adapter.scene.render.engine,"CYCLES")
            self.assertEqual(adapter.scene.eevee.taa_render_samples,17)

    def test_engine_config_refusal_still_restores_and_publishes(self):
        adapter=Adapter(); adapter.scene.eevee.bl_rna.properties.clear()
        with tempfile.TemporaryDirectory() as folder:
            result=self.run_experiment(adapter,folder)
            self.assertEqual(len(result["passes"]),2)
            self.assertFalse(result["complete"])
            self.assertEqual(adapter.scene.render.engine,"CYCLES")
            self.assertEqual(adapter.scene.eevee.taa_render_samples,17)

    def test_scene_drift_is_failure_and_not_quality_acceptance(self):
        adapter=Adapter(); adapter.change_signature=True
        with tempfile.TemporaryDirectory() as folder:
            result=self.run_experiment(adapter,folder)
            self.assertFalse(result["complete"])
            self.assertIn("Fixed scene changed",result["errors"][0])

    def test_actual_pre_render_observer_rejects_drift_before_renderer(self):
        adapter=probe.NativeBatchAdapter.__new__(probe.NativeBatchAdapter)
        events=[]; adapter.original_stage=lambda *a,**k:events.append(a[0])
        adapter.fixed="initial"; adapter.signature=lambda:"changed"
        with self.assertRaisesRegex(RuntimeError,"before native render"):
            adapter._observe("pre_render")
        self.assertEqual(events,["pre_render"])

    def test_actual_adapter_attempts_every_cleanup_when_aux_or_layout_fails(self):
        for failing in ("aux","layout"):
            with self.subTest(failing=failing):
                calls=[]
                def action(name):
                    def run(*args):
                        calls.append(name)
                        if name==failing: raise RuntimeError(name+" removal failed")
                    return run
                adapter=probe.NativeBatchAdapter.__new__(probe.NativeBatchAdapter)
                adapter.original_reader,adapter.original_stage=object(),object()
                adapter.cap=NS(reader=None,stage=None,s=NS(node_tree=NS(nodes=NS(remove=action("aux")))),
                    _field_layout=action("layout"),restore_single=action("single"))
                adapter.camera=NS(restore=action("camera")); adapter.aux=object(); adapter.layout=[]
                adapter.captured=object()
                with self.assertRaises(ExceptionGroup) as caught: adapter.finish_packed()
                self.assertEqual(calls,["aux","layout","single","camera"])
                self.assertIs(adapter.cap.reader,adapter.original_reader)
                self.assertIs(adapter.cap.stage,adapter.original_stage)
                self.assertIsNone(adapter.captured)
                self.assertIn(failing+" removal failed",str(caught.exception.exceptions[0]))


class FieldsTests(unittest.TestCase):
    def adapter(self,missing=False):
        adapter=probe.NativeBatchAdapter.__new__(probe.NativeBatchAdapter); adapter.np=np
        placements=[("e"+str(i),i*4,0) for i in range(4)]
        adapter.plan=NS(width=16,height=4,placements=placements)
        adapter.boxes={key:(10,20,4,4) for key,_,_ in placements}
        adapter.cap=NS(_owned_field=lambda name:"owned_raw_depth.exr")
        adapter.original_reader=NS(read_scalar=lambda *args:np.full((4,16),300,np.float32))
        rgba=np.zeros((4,16,4),np.float32); aid=np.zeros((4,16),np.float32)
        weight=np.zeros_like(aid); team=np.zeros_like(aid)
        for _,x,_ in placements:
            rgba[1:3,x+1:x+3]=(.2,.1,.05,.5)
            aid[1:3,x+1:x+3]=15; weight[1:3,x+1:x+3]=.5; team[1:3,x+1:x+3]=.25
        if missing: weight[1,1]=0; aid[1,1]=0
        return adapter,(rgba,aid,weight,team)

    def test_actual_crop_division_preserves_raw_aovs_and_independent_depth(self):
        adapter,fields=self.adapter(); before=[a.copy() for a in fields]
        result=adapter._records(fields)
        self.assertEqual(len(result),4)
        for r in result.values():
            np.testing.assert_array_equal(r["depth"][1:3,1:3],30)
            np.testing.assert_array_equal(r["team"][1:3,1:3],.25)
            np.testing.assert_array_equal(r["raw_depth"],300)
            np.testing.assert_array_equal(r["invalid_native_coverage"],[0,0])
        for a,b in zip(fields,before): np.testing.assert_array_equal(a,b)
        metrics=probe.compare_fields(result["e0"],result["e0"],np)
        self.assertEqual(metrics["depth"]["corrected_mm_changes"],0)
        self.assertEqual(metrics["rgb"]["float32_bit_changes"],0)

    def test_missing_coverage_retained_as_failure_data_not_valid_native_depth(self):
        adapter,fields=self.adapter(missing=True); bad=adapter._records(fields)["e0"]
        clean_adapter,clean_fields=self.adapter(); reference=clean_adapter._records(clean_fields)["e0"]
        self.assertTrue(np.isinf(bad["depth"][1,1]))
        np.testing.assert_array_equal(bad["invalid_native_coverage"],[1,0])
        metrics=probe.compare_fields(bad,reference,np)
        self.assertEqual(metrics["depth"]["invalid_covered"],1)
        self.assertFalse(metrics["quality_equivalence_verified"])
        json.dumps(metrics,allow_nan=False)

    def test_semantics_distinct_raw_depth_never_substitutes_native_depth(self):
        adapter,fields=self.adapter(); records=adapter._records(fields)
        r=records["e0"]; self.assertEqual(float(r["depth"][1,1]),30)
        self.assertEqual(float(r["raw_depth"][1,1]),300)

    def test_half_precision_control_exr32_cannot_restore_original_camera_z(self):
        source=np.float32(29.6825008392334)
        half_then_float=np.float32(np.float16(source))
        self.assertEqual(float(half_then_float),29.6875)
        self.assertEqual(int(np.rint(float(source)*1000)),29683)
        self.assertEqual(int(np.rint(float(half_then_float)*1000)),29688)


class GateTests(unittest.TestCase):
    def test_stage_boundary_restores_reader_callback_and_propagates_real_errors(self):
        original_reader=object(); events=[]; original_stage=lambda name,**kw:events.append((name,kw))
        cap=NS(reader=original_reader,stage=original_stage)
        def bad():
            cap.reader=object()
            raise RuntimeError("real staging failure")
        with self.assertRaisesRegex(RuntimeError,"real staging failure"):
            probe.stage_without_render(cap,bad,lambda:None)
        self.assertIs(cap.reader,original_reader)
        self.assertIs(cap.stage,original_stage)
        with self.assertRaisesRegex(RuntimeError,"did not stop"):
            probe.stage_without_render(cap,lambda:None,lambda:None)
        with self.assertRaises(probe._StagedWithoutRender):
            probe.stage_without_render(cap,lambda:(_ for _ in ()).throw(probe._StagedWithoutRender()),lambda:None)

    def test_actual_pool_staging_stops_before_render_read_and_encode(self):
        # Import the existing actual _Pool class with its documented fake bpy
        # boundary; no renderer is imported or launched by that fixture.
        fixture_spec=importlib.util.spec_from_file_location("eevee_actual_pool_boundary",HERE/"test_hybrid_batch.py")
        fixture=importlib.util.module_from_spec(fixture_spec); fixture_spec.loader.exec_module(fixture)
        with tempfile.TemporaryDirectory() as folder:
            cap=fixture.capture(folder,selected=["horse_Bay"],max_contexts=1,tile_width=64)
            cap.snapshot(96)
            obj=fixture.Object(cap.clones["body"].data.copy()); obj.material_slots[0].link="DATA"
            light=NS(hide_render=True,matrix_world=np.eye(4))
            cap._slots=[dict(objects=[obj],lights=[light])]
            cap.tiles,cap.tile_lights={0:{"body":obj}},{0:[light]}
            cap.s.cycles=NS(device="GPU",samples=64,use_denoising=False,use_adaptive_sampling=False)
            cap.cam.right,cap.cam.up,cap.cam.d=np.eye(3)
            cap.out=NS(file_slots=[NS(path="")])
            cap.fields=NS(file_slots=[NS(path="") for _ in range(3)],mute=True)
            entry=next(iter(cap.entry_views)); boxes={entry:(10,12,6,6)}
            cap._slots[0]["pieces"]={piece.key:piece for piece in cap.render_catalog.pieces("horse_Bay",entry)}
            plan=fixture.view.plan_batches(boxes,width=64,max_pixels=1024)[0]
            attempts={"render":0,"read":0,"encode":0}
            def forbidden(name):
                def fail(*a,**k):
                    attempts[name]+=1
                    raise AssertionError("Unexpected "+name)
                return fail
            reader=NS(read_native=forbidden("read")); cap.reader=reader
            cap.encode=forbidden("encode"); stages=[]
            old_stage=lambda name,**metadata:stages.append((name,metadata)); cap.stage=old_stage
            runtime=NS(context=NS(view_layer=NS(update=lambda:None)),ops=NS(render=NS(render=forbidden("render"))))
            observed=[]
            with patch.object(fixture.pool,"bpy",runtime):
                probe.stage_without_render(cap,lambda:cap._render_arm(plan,boxes,"pbr2x",{entry:0}),
                    lambda:observed.append((obj.hide_render,light.hide_render)))
            self.assertEqual(attempts,{"render":0,"read":0,"encode":0})
            self.assertEqual(cap._render_calls,0)
            self.assertEqual(observed,[(False,False)])
            self.assertIs(cap.reader,reader); self.assertIs(cap.stage,old_stage)
            self.assertEqual(stages[0][0],"pre_render")
            self.assertTrue(stages[0][1]["render_suppressed"])

    def test_budget_refuses_bool_zero_negative_and_more_than_five_quarter_gib(self):
        self.assertEqual(probe.validate_budget(21*2**28),21*2**28)
        for value in (True,0,-1,5.25,21*2**28+1):
            with self.subTest(value=value),self.assertRaises(RuntimeError):probe.validate_budget(value)

    def test_actual_main_orders_committed_inputs_and_hard_start_before_assets(self):
        tree=ast.parse((HERE/"eevee_batch_probe.py").read_text())
        main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="main")
        calls=[n for n in ast.walk(main) if isinstance(n,ast.Call)]
        call_line=lambda name:min(n.lineno for n in calls if isinstance(n.func,ast.Name) and n.func.id==name)
        native=min(n.lineno for n in ast.walk(main) if isinstance(n,ast.Import) and any(a.name=="bpy" for a in n.names))
        self.assertLess(call_line("pin_sources"),native)
        self.assertLess(call_line("ExecutionInputs"),native)
        self.assertLess(call_line("await_start"),native)
        self.assertLess(call_line("validate_budget"),native)
        for node in tree.body:
            if isinstance(node,ast.Import):
                self.assertFalse({a.name for a in node.names}&{"bpy","numpy","hybrid_batch"})

    def test_public_factory_hooks_refuse_relaxed_budgets_before_native_imports(self):
        for kwargs in (dict(maximum_job_bytes=True),dict(maximum_job_bytes=0),
                       dict(maximum_job_bytes=probe.MAX_JOB_BYTES+1),dict(experiment_factory=17),
                       dict(adapter_factory="unqualified")):
            with self.subTest(kwargs=kwargs),self.assertRaises(ValueError):probe.main(**kwargs)


if __name__=="__main__":unittest.main()
