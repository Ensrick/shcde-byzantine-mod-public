"""Production control-flow/float transport tests; no native RenderEngine emulation claim."""
import builtins
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("callback_fixture_subject",HERE/"cycles_callback_probe.py")
subject=importlib.util.module_from_spec(spec);spec.loader.exec_module(subject)


def fields(state="A"):
    result={n:np.zeros((32,32,4 if n=="Combined" else 1),np.float32) for n in subject.PASSES}
    result["Combined"][6:26,6:26]=[.6,.1,.05,1] if state=="A" else [.05,.2,.6,1]
    result[subject.PASSES[1]][6:26,6:26]=3 if state=="A" else 4
    result[subject.PASSES[2]][6:26,6:26]=.25
    result[subject.PASSES[3]][6:26,6:26]=1
    return result


def native_result(buffers):
    calls=[]
    class Rect:
        def __init__(self,key):self.key=key
        def foreach_get(self,out):
            calls.append((self.key,out.dtype,out.ndim,len(out)))
            np.copyto(out,buffers[self.key].ravel())
    passes={key:NS(channels=value.shape[2],rect=Rect(key)) for key,value in buffers.items()}
    return NS(resolution_x=32,resolution_y=32,layers=[NS(passes=passes)]),calls


def callback_fixture():
    owner=object.__new__(subject.Fixture);owner.np=np;owner.scene=NS(as_pointer=lambda:71)
    owner.single_index=0;owner.arrays={};owner.state="A";owner.trace=[]
    owner.result=dict(stage="initial",errors=[],cleanup_errors=[],candidate=[],references=dict(delegating_all_passes=[]),
        callback_entries={},delegates=dict(create_updates=0,resets_inside_callback=0,renders=0,frame_finishes=0,frees=0))
    owner.at=lambda stage:(owner.result.update(stage=stage),owner.trace.append(stage))
    owner.apply=lambda state:(setattr(owner,"state",state),owner.trace.append("apply."+state))
    def archive(label,values):owner.arrays[label]={k:v.copy() for k,v in values.items()};return {}
    owner.archive=archive
    def render(engine,dg):owner.trace.append("render."+owner.state);engine.current=native_result(fields(owner.state))[0]
    def finish(engine):owner.trace.append("finish");engine.finished=True
    def free(engine):owner.trace.append("free");del engine.session
    official=NS(bl_idname="CYCLES",render=render,render_frame_finish=finish,update=lambda engine,data,dg:setattr(engine,"session",123))
    for name in ("bl_use_eevee_viewport","bl_use_preview","bl_use_exclude_layers","bl_use_spherical_stereo","bl_use_custom_freestyle","bl_use_alembic_procedural"):
        setattr(official,name,False)
    owner.cycles=NS(engine=NS(reset=lambda engine,data,dg:owner.trace.append("reset"),free=free),CyclesRender=official)
    class EngineBase:
        def __init__(self,*args,**kwargs):pass
        @classmethod
        def bl_rna_get_subclass_py(cls,identifier,default=None):return registry.get(identifier,default)
    registry={"CYCLES":official};owner.registry=registry
    owner.bpy=NS(data=object(),types=NS(RenderEngine=EngineBase),utils=NS(register_class=lambda cls:registry.update({cls.bl_idname:cls})))
    owner.classes=[]
    dg=NS(mode="RENDER",scene=owner.scene,update=lambda:owner.trace.append("dg.update"))
    engine=NS(session=123,get_result=lambda:engine.current)
    return owner,engine,dg


def scene_cleanup_fixture(*,counted_extra=True):
    """Model only the pinned public EXTRA setter and zero-user false removal."""
    events=[]
    class Scene:
        name="owned scene";users=1;use_fake_user=False;library=None;is_embedded_data=False
        bl_rna=NS(identifier="Scene");camera=world=None
        def __init__(self,p):self.p=p;self._extra=True;self.collection=NS(as_pointer=lambda:23,objects=[])
        def as_pointer(self):return self.p
        @property
        def use_extra_user(self):return self._extra
        @use_extra_user.setter
        def use_extra_user(self,value):
            events.append(("extra",value))
            if self._extra and not value and counted_extra:self.users-=1
            self._extra=value
    class Stock:bl_idname="CYCLES"
    class Owned:bl_idname="OWNED"
    scene,factory=Scene(22),Scene(99)
    owner=object.__new__(subject.Fixture);owner.scene=scene;owner.at=lambda stage:None;owner.classes=[Owned]
    owner.context={"scene":99};owner.protected={};owner.result={};owner.stock_class=Stock;owner.cycles=NS(CyclesRender=Stock)
    owner.before={k:{} for k in subject.KINDS};owner.before["scenes"][99]=factory
    owner.owned={k:[] for k in subject.KINDS};owner.owned["scenes"]=[scene]
    now={k:{} for k in subject.KINDS};now["scenes"]={22:scene,99:factory}
    data=NS(**{k:NS(remove=lambda *a,**kw:events.append("unexpected deletion")) for k in subject.KINDS})
    def remove_scene(item,*,do_unlink):
        assert not do_unlink and item.users==0 and not item.use_extra_user
        events.append(("remove_scene",do_unlink));del now["scenes"][item.p]
    data.scenes.remove=remove_scene;data.user_map=lambda **kw:{}
    registry={"CYCLES":Stock,"OWNED":Owned}
    def unregister(cls):events.append(("unregister",cls.bl_idname));del registry[cls.bl_idname]
    owner.bpy=NS(data=data,types=NS(RenderEngine=NS(bl_rna_get_subclass_py=lambda n,d:registry.get(n,d))),utils=NS(unregister_class=unregister))
    return owner,now,scene,factory,events


def rendered_fixture(*,separate):
    owner,_,_=callback_fixture();owner.separate_jobs_only=separate
    owner.result.update(api_supported=False,callback_entries=dict(single=3) if separate else dict(single=3,candidate=1))
    owner.result["references"]["delegating_all_passes"]=[dict(state=s) for s in subject.STATES]
    owner.result["candidate"]=[] if separate else [dict(state=s) for s in subject.STATES]
    for i,state in enumerate(subject.STATES):
        owner.arrays["single_"+str(i)]=fields(state)
        owner.arrays["stock_"+str(i)]={"Combined":fields(state)["Combined"]}
        if not separate:owner.arrays["candidate_"+str(i)]=fields(state)
    return owner


class CallbackTests(unittest.TestCase):
    def test_factory_native_result_reaches_scene_build_without_altering_its_id(self):
        image=NS(type="RENDER_RESULT",name="Render Result",source="VIEWER",users=1,use_fake_user=False,library=None,
            has_data=False,as_pointer=lambda:41)
        class ReachedSceneBuild(Exception):pass
        owner=object.__new__(subject.Fixture);owner.result={};owner.at=lambda stage:None
        calls=[]
        def new_scene(name):calls.append(name);raise ReachedSceneBuild("after slot qualification")
        owner.bpy=NS(data=NS(filepath="",images=[image],scenes=NS(new=new_scene)))
        before=image.__dict__.copy()
        with self.assertRaisesRegex(ReachedSceneBuild,"after slot qualification"):owner.build()
        self.assertEqual(calls,["CAT_Callback_API"])
        self.assertEqual(image.__dict__,before)
        self.assertEqual(owner.result["factory_render_result_before"][0]["pointer"],41)
        self.assertEqual(owner.result["factory_render_result_before"][0]["users"],1)

    def test_factory_result_validation_rejects_unknown_slot_or_saved_scene(self):
        def image():return NS(type="RENDER_RESULT",name="Render Result",source="VIEWER",users=1,
            use_fake_user=False,library=None,has_data=False,as_pointer=lambda:41)
        for field,value in (("name","Other"),("source","FILE"),("users",2),("use_fake_user",True),("library",object())):
            item=image();setattr(item,field,value)
            with self.assertRaisesRegex(RuntimeError,"Unrecognized factory"):subject.factory_render_results(NS(filepath="",images=[item]))
        with self.assertRaisesRegex(RuntimeError,"Unrecognized factory"):
            subject.factory_render_results(NS(filepath="",images=[image(),image()]))
        with self.assertRaisesRegex(RuntimeError,"Unsaved factory"):
            subject.factory_render_results(NS(filepath="source.blend",images=[image()]))

    def test_factory_result_payload_advisory_can_change_without_identity_mutation(self):
        item=NS(type="RENDER_RESULT",name="Render Result",source="VIEWER",users=1,use_fake_user=False,
            library=None,has_data=False,as_pointer=lambda:41);data=NS(filepath="",images=[item])
        before=subject.factory_render_results(data);item.has_data=True;after=subject.factory_render_results(data)
        self.assertFalse(before[0].pop("has_data_advisory"));self.assertTrue(after[0].pop("has_data_advisory"))
        self.assertEqual(before,after)
        self.assertEqual(subject.factory_render_results(NS(filepath="",images=[])),[])

    def test_cold_runpy_import_from_repository_cwd_is_stdlib_only(self):
        code="import runpy,sys; runpy.run_path(sys.argv[1],run_name='cold_fixture'); assert 'bpy' not in sys.modules and 'numpy' not in sys.modules"
        p=subprocess.run([sys.executable,"-B","-c",code,str(HERE/"cycles_callback_probe.py")],cwd=subject.ROOT,capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stderr)

    def test_passes_use_exact_flat_float32_bulk_transport(self):
        before=fields();result,calls=native_result(before)
        actual=subject.fields_from_result(result,np)
        self.assertEqual(len(calls),4)
        self.assertTrue(all(dtype==np.float32 and ndim==1 for _,dtype,ndim,_ in calls))
        self.assertEqual([n for _,_,_,n in calls],[4096,1024,1024,1024])
        for key in before:np.testing.assert_array_equal(actual[key],before[key])
        self.assertEqual(subject.check_fields(actual,"A",np)["interior_pixels"],400)

    def test_missing_or_wrong_channel_pass_fails_before_readiness(self):
        for change in ("missing","channels","film"):
            result,calls=native_result(fields())
            if change=="missing":del result.layers[0].passes[subject.PASSES[2]]
            elif change=="channels":result.layers[0].passes[subject.PASSES[1]].channels=4
            else:result.resolution_x=31
            with self.assertRaises(RuntimeError):subject.fields_from_result(result,np)

    def test_empty_native_buffers_and_wrong_analytic_scalars_refuse(self):
        for change in ("empty","team","weight","z"):
            a=fields()
            if change=="empty":a={k:np.zeros_like(v) for k,v in a.items()}
            else:a[subject.PASSES[{"z":1,"team":2,"weight":3}[change]]].fill(0)
            with self.assertRaises(RuntimeError):subject.check_fields(a,"A",np)

    def test_loop_calls_real_controller_three_times_inside_one_callback(self):
        owner,engine,dg=callback_fixture();owner.callback(engine,dg,True)
        self.assertEqual(owner.result["callback_entries"],{"candidate":1})
        self.assertEqual([r["state"] for r in owner.result["candidate"]],["A","B","A"])
        self.assertEqual(owner.result["delegates"],dict(create_updates=0,resets_inside_callback=3,renders=3,frame_finishes=3,frees=1))
        expected=[]
        for i,state in enumerate(subject.STATES):expected += ["candidate.before_update."+str(i),"apply."+state,"dg.update","reset",
            "candidate.before_render."+str(i),"render."+state,"finish","candidate.after_read."+str(i)]
        self.assertEqual(owner.trace,expected+["free"])
        self.assertIsNone(engine.session)
        self.assertTrue(all(v["bit_changes"]==0 for v in subject.differences(owner.arrays["candidate_0"],owner.arrays["candidate_2"],np).values()))
        self.assertGreater(subject.differences(owner.arrays["candidate_0"],owner.arrays["candidate_1"],np)[subject.PASSES[1]]["max_abs"],.5)

    def test_delegating_reference_is_one_render_per_callback(self):
        owner,engine,dg=callback_fixture();owner.single_index=1;owner.callback(engine,dg,False)
        self.assertEqual(owner.result["callback_entries"],{"single":1})
        self.assertEqual([r["state"] for r in owner.result["references"]["delegating_all_passes"]],["B"])
        self.assertEqual(owner.result["candidate"],[])

    def test_update_failure_keeps_primary_error_and_frees_once(self):
        owner,engine,dg=callback_fixture()
        dg.update=lambda:(_ for _ in ()).throw(RuntimeError("native DG update refused"))
        with self.assertRaisesRegex(RuntimeError,"native DG update refused"):owner.callback(engine,dg,True)
        self.assertIn("native DG update refused",owner.result["errors"][0]["error"])
        self.assertEqual((owner.result["delegates"]["renders"],owner.result["delegates"]["frees"]),(0,1))

    def test_outer_frame_finish_after_inner_free_is_guarded(self):
        owner,engine,dg=callback_fixture();cls=owner.engine_class(True);actual=cls();actual.session=123
        actual.get_result=lambda:actual.current
        actual.render(dg);actual.render_frame_finish();owner.free(actual)
        self.assertEqual(owner.result["delegates"]["frees"],1)
        self.assertEqual(owner.result["delegates"]["frame_finishes"],3)

    def test_registered_update_failure_records_primary_and_frees_created_session(self):
        owner,_,dg=callback_fixture();cls=owner.engine_class(True);actual=cls()
        def fail_update(engine,data,dg):engine.session=123;raise RuntimeError("official reset rejected")
        owner.cycles.CyclesRender.update=fail_update
        with self.assertRaisesRegex(RuntimeError,"official reset rejected"):actual.update(object(),dg)
        actual.render_frame_finish()
        self.assertIn("engine.update",owner.result["errors"][0]["error"])
        self.assertIn("official reset rejected",owner.result["errors"][0]["error"])
        self.assertEqual(owner.result["delegates"]["frees"],1)

    def test_owned_engine_identifier_collisions_refuse_before_registration(self):
        for fault in ("direct","indirect"):
            owner,_,_=callback_fixture();events=[]
            owner.bpy.utils.register_class=lambda cls:events.append(cls)
            class Existing(owner.bpy.types.RenderEngine):bl_idname="CAT_CYCLES_LOOP_API"
            class Indirect(Existing):pass
            owner.registry[Existing.bl_idname]=Existing if fault=="direct" else Indirect
            with self.assertRaisesRegex(RuntimeError,"already registered"):owner.engine_class(True)
            self.assertEqual(events,[]);self.assertEqual(owner.classes,[])

    def test_wrong_depsgraph_and_changed_outer_handle_refuse(self):
        for change in ("mode","scene","handle"):
            owner,engine,dg=callback_fixture()
            if change=="mode":dg.mode="VIEWPORT"
            elif change=="scene":dg.scene=NS(as_pointer=lambda:72)
            else:owner.cycles.engine.reset=lambda engine,data,dg:setattr(engine,"session",124)
            with self.assertRaises(RuntimeError):owner.callback(engine,dg,True)
            self.assertEqual(owner.result["delegates"]["renders"],0)
            self.assertEqual(owner.result["delegates"]["frees"],1)

    def test_budget_above_two_gib_blocks_before_bpy_import(self):
        real_import=builtins.__import__;seen=[]
        def guarded(name,*args,**kwargs):
            if name in ("bpy","cycles","numpy"):seen.append(name);raise AssertionError("Native before budget")
            return real_import(name,*args,**kwargs)
        argv=["probe","--","--out","unused","--start-token","unused","--source-ref","a"*40]
        with patch.object(subject,"pin_sources",return_value={}),patch.object(sys,"argv",argv),\
             patch.dict(sys.modules,{"assembly_probe":NS(await_budget=lambda path:2*2**30+1)}),patch.object(builtins,"__import__",guarded):
            with self.assertRaisesRegex(RuntimeError,"at most2GiB"):subject.main()
        self.assertEqual(seen,[])

    def test_all_cleanup_ownership_refusals_precede_every_id_delete(self):
        # Main snapshots and user_map are controlled boundaries. Actual close
        # preflights execute; Blender user counting/deletion is not emulated.
        class ID:
            def __init__(self,p,kind="MESH"):
                self.p,self.type,self.users,self.name=p,kind,0,"fixture";self.use_fake_user=False;self.data=None
            def as_pointer(self):return self.p
        class Owned:bl_idname="OWNED"
        class Stock:bl_idname="CYCLES"
        for fault in ("foreign_main","external_user","protected_source","unknown_image","unexplained_users"):
            owner=object.__new__(subject.Fixture);owner.at=lambda stage:None;owner.classes=[Owned];owner.result={}
            owner.before={k:{} for k in subject.KINDS};owner.owned={k:[] for k in subject.KINDS};owner.protected={}
            owner.context={};owner.stock_class=Stock;owner.cycles=NS(CyclesRender=Stock)
            now={k:{} for k in subject.KINDS};deletes=[]
            data=NS(**{k:NS(remove=lambda *a,**kw:deletes.append((a,kw))) for k in subject.KINDS})
            data.user_map=lambda **kw:{}
            if fault=="foreign_main":now["objects"][9]=ID(9)
            elif fault=="external_user":
                owned=ID(10);owner.owned["objects"].append(owned);now["objects"][10]=owned
                data.user_map=lambda **kw:{owned:{ID(99)}}
            elif fault=="protected_source":
                protected=ID(11);owner.before["objects"][11]=protected;now["objects"][11]=protected
            elif fault=="unknown_image":now["images"][12]=ID(12,"FILE")
            else:
                owned=ID(13);owned.users=1;owner.owned["objects"].append(owned);now["objects"][13]=owned
            registry={"OWNED":Owned,"CYCLES":Stock}
            owner.bpy=NS(data=data,types=NS(RenderEngine=NS(bl_rna_get_subclass_py=lambda name,default:registry.get(name,default))),
                utils=NS(unregister_class=lambda cls:deletes.append("UNREGISTER")))
            with patch.object(subject,"main_ids",return_value=now),patch.object(subject,"context_state",return_value={}),\
                 patch.object(subject,"source_state",return_value={"changed":True} if fault=="protected_source" else {}):
                with self.assertRaises(RuntimeError,msg=fault):owner.close()
            self.assertEqual(deletes,[],fault)

    def test_actual_count_refusal_retains_diagnostic_rows_before_any_cleanup_mutation(self):
        class Stock:bl_idname="CYCLES"
        class Scene:
            name="owned scene";users=1;use_fake_user=False;use_extra_user=True
            camera=world=None
            def as_pointer(self):return 22
        scene=Scene();scene.collection=NS(as_pointer=lambda:23,objects=[])
        owner=object.__new__(subject.Fixture);owner.at=lambda stage:None;owner.classes=[];owner.context={};owner.protected={};owner.result={}
        owner.stock_class=Stock;owner.cycles=NS(CyclesRender=Stock)
        owner.before={k:{} for k in subject.KINDS};owner.owned={k:[] for k in subject.KINDS};owner.owned["scenes"]=[scene]
        now={k:{} for k in subject.KINDS};now["scenes"][22]=scene;events=[]
        data=NS(**{k:NS(remove=lambda *a,**kw:events.append("delete")) for k in subject.KINDS});data.user_map=lambda **kw:{}
        owner.bpy=NS(data=data,types=NS(RenderEngine=NS(bl_rna_get_subclass_py=lambda name,default:Stock if name=="CYCLES" else default)),
            utils=NS(unregister_class=lambda cls:events.append("unregister")))
        with patch.object(subject,"main_ids",return_value=now),patch.object(subject,"source_state",return_value={}),\
             patch.object(subject,"context_state",return_value={}):
            with self.assertRaisesRegex(RuntimeError,"user counts"):owner.close()
        row=owner.result["cleanup_user_rows"][0]
        self.assertEqual((row["kind"],row["users"],row["extra"],row["owner_count"]),("scenes",1,True,0))
        self.assertEqual(owner.result["cleanup_structural_refs"]["scenes"][0]["master_collection"],23)
        self.assertEqual(events,[])

    def test_cleanup_inventory_does_not_equate_owner_set_size_to_counted_users(self):
        class ID:
            def __init__(self,p,users,fake=False):
                self.p,self.users,self.use_fake_user=p,users,fake;self.name=str(p);self.use_extra_user=True
                self.bl_rna=NS(identifier="Scene")
            def as_pointer(self):return self.p
        item=ID(1,3,True);owner=ID(2,1)
        row=subject.cleanup_user_rows({"scenes":[item]},{item:{owner}})[0]
        self.assertEqual((row["users"],row["owner_count"],row["users_minus_fake"]),(3,1,2))
        self.assertEqual(row["incoming_owners"][0]["rna_type"],"Scene")
        self.assertIn("not a counted-reference total",row["count_scope"])
        with self.assertRaisesRegex(RuntimeError,"Bounded cleanup"):
            subject.cleanup_user_rows({"scenes":[item]*65},{})

    def test_only_qualified_owned_scene_extra_is_released_then_removed_without_unlink(self):
        owner,now,scene,factory,events=scene_cleanup_fixture()
        with patch.object(subject,"main_ids",return_value=now),patch.object(subject,"source_state",return_value={}),\
             patch.object(subject,"context_state",return_value=owner.context):owner.close()
        self.assertEqual(events,[("extra",False),("unregister","OWNED"),("remove_scene",False)])
        self.assertEqual((factory.users,factory.use_extra_user),(1,True))
        self.assertEqual(owner.result["owned_scene_extra_release"]["after_users"],0)
        self.assertTrue(owner.result["cleanup"]["complete"])

    def test_scene_extra_allowance_refuses_every_other_identity_or_owner_case(self):
        for fault in ("foreign_owner","extra_false","fake","library","embedded","type","protected","wrong_scene","active","no_factory","users2"):
            owner,now,scene,_,events=scene_cleanup_fixture();user_map={}
            if fault=="foreign_owner":user_map[scene]={object()}
            elif fault=="extra_false":scene._extra=False
            elif fault=="fake":scene.use_fake_user=True
            elif fault=="library":scene.library=object()
            elif fault=="embedded":scene.is_embedded_data=True
            elif fault=="type":scene.bl_rna=NS(identifier="Material")
            elif fault=="protected":owner.before["scenes"][22]=scene
            elif fault=="wrong_scene":owner.scene=NS(as_pointer=lambda:123)
            elif fault=="active":owner.context["scene"]=22
            elif fault=="no_factory":owner.before["scenes"]={}
            else:scene.users=2
            self.assertIsNone(owner.qualified_scene_extra(now,user_map),fault)
            self.assertEqual(events,[],fault)

    def test_extra_setter_readback_nonzero_stops_before_registry_or_id_deletion(self):
        owner,now,_,_,events=scene_cleanup_fixture(counted_extra=False)
        with patch.object(subject,"main_ids",return_value=now),patch.object(subject,"source_state",return_value={}),\
             patch.object(subject,"context_state",return_value=owner.context):
            with self.assertRaisesRegex(RuntimeError,"did not reach zero"):owner.close()
        self.assertEqual(events,[("extra",False)])

    def test_separate_jobs_qualify_all_three_states_and_all_passes_without_loop_claim(self):
        owner=rendered_fixture(separate=True);owner.qualify_fields()
        self.assertTrue(owner.result["api_supported"])
        self.assertIn("loop untested",owner.result["support_scope"])
        self.assertEqual(len(owner.result["comparisons"]),3)
        self.assertTrue(all(not row["delegating_all_passes"] for row in owner.result["comparisons"]))
        self.assertTrue(all(r["max_abs"]==0 for r in owner.result["repeat"].values()))

    def test_default_stale_B_loop_remains_failed_with_original_tolerance(self):
        owner=rendered_fixture(separate=False)
        owner.arrays["candidate_1"]["Combined"]=fields("A")["Combined"]
        with self.assertRaisesRegex(RuntimeError,"beyond1e-5"):owner.qualify_fields()
        self.assertFalse(owner.result["api_supported"])
        self.assertGreater(owner.result["comparisons"][1]["delegating_all_passes"]["Combined"]["max_abs"],.01)

    def test_separate_jobs_refuse_stock_mismatch_and_stale_B(self):
        for fault in ("stock","stale_B"):
            owner=rendered_fixture(separate=True)
            if fault=="stock":owner.arrays["stock_1"]["Combined"]*=2
            else:
                owner.arrays["single_1"]["Combined"]=fields("A")["Combined"]
                owner.arrays["stock_1"]["Combined"]=fields("A")["Combined"]
            with self.assertRaises(RuntimeError):owner.qualify_fields()
            self.assertFalse(owner.result["api_supported"])

    def test_known_native_render_result_initial_user_is_retained_explicitly(self):
        class ID:
            def __init__(self,p,kind="MATERIAL",users=0):
                self.p,self.type,self.users,self.name=p,kind,users,"Render Result" if kind=="RENDER_RESULT" else "owned"
                self.use_fake_user=False;self.library=None
            def as_pointer(self):return self.p
        class Owned:bl_idname="OWNED"
        class Stock:bl_idname="CYCLES"
        owner=object.__new__(subject.Fixture);owner.at=lambda stage:None;owner.classes=[Owned];owner.context={};owner.protected={};owner.result={}
        owner.stock_class=Stock;owner.cycles=NS(CyclesRender=Stock)
        owner.before={k:{} for k in subject.KINDS};owner.owned={k:[] for k in subject.KINDS}
        now={k:{} for k in subject.KINDS};material=ID(20);image=ID(21,"RENDER_RESULT",1)
        owner.owned["materials"]=[material];now["materials"][20]=material;now["images"][21]=image;events=[]
        data=NS(**{k:NS(remove=lambda item,**kw:events.append(("delete",item.p))) for k in subject.KINDS})
        def remove_material(item,**kw):events.append(("delete",item.p));del now["materials"][item.p]
        data.materials.remove=remove_material;data.user_map=lambda **kw:{}
        registry={"OWNED":Owned,"CYCLES":Stock};types=NS(RenderEngine=NS(bl_rna_get_subclass_py=lambda name,default:registry.get(name,default)))
        def unregister(cls):events.append(("unregister",cls.__name__));del registry[cls.bl_idname]
        owner.bpy=NS(data=data,types=types,utils=NS(unregister_class=unregister))
        with patch.object(subject,"main_ids",return_value=now),patch.object(subject,"source_state",return_value={}),\
             patch.object(subject,"context_state",return_value={}):owner.close()
        self.assertEqual(events,[("unregister","Owned"),("delete",20)])
        self.assertTrue(owner.result["cleanup"]["complete"])
        self.assertFalse(owner.result["cleanup"]["all_main_ids_exact"])
        self.assertEqual(owner.result["cleanup"]["renderer_transients_retained"][0]["users"],1)
        self.assertIn(21,now["images"])

    def test_stock_reference_uses_owned_file_transport_not_render_result_image(self):
        owner=object.__new__(subject.Fixture);owner.np=np;owner.arrays={};owner.before={k:{} for k in subject.KINDS};owner.owned={k:[] for k in subject.KINDS}
        raw=fields()["Combined"].ravel();loaded=[];removed=[];jobs=[]
        class Pixels:
            def __len__(self):return len(raw)
            def foreach_get(self,out):np.copyto(out,raw)
        class FileImage:
            type="IMAGE";source="FILE";size=(32,32);users=0
            def __init__(self):self.pixels=Pixels()
            def as_pointer(self):return 123
        def load(path,check_existing):self=FileImage();loaded.append((path,check_existing));return self
        images=NS(load=load,remove=lambda image,**kw:removed.append((image,kw)))
        owner.bpy=NS(data=NS(images=images,user_map=lambda **kw:{}))
        owner.scene=NS(render=NS(image_settings=NS()))
        with tempfile.TemporaryDirectory() as directory:
            owner.out=Path(directory)
            def render_job(engine,**kwargs):
                jobs.append((engine,kwargs));Path(owner.scene.render.filepath).write_bytes(b"owned fake EXR transport")
            owner.render_job=render_job
            actual,proof=owner.stock_combined(0)
            np.testing.assert_array_equal(actual,fields()["Combined"])
            self.assertEqual(jobs,[("CYCLES",{"write_still":True})]);self.assertEqual(len(loaded),1)
            self.assertEqual(len(removed),1);self.assertEqual(owner.owned["images"],[])
            self.assertTrue(proof["temporary_exr_removed"] and proof["file_image_removed"])
            self.assertEqual(list(owner.out.iterdir()),[])

    def test_failure_receipt_keeps_primary_and_cleanup_errors_without_completion(self):
        class Failing:
            def __init__(self,*args,**kwargs):self.result=dict(stage="native.render",errors=[],cleanup_errors=[],api_supported=False)
            def run(self):raise RuntimeError("actual callback unsupported")
            def close(self):raise RuntimeError("cleanup refused")
        fake_bpy=NS(app=NS(background=True,version=(4,4,0),build_hash=b"05377985c527"))
        fake_cycles=NS(__file__=str(subject.ADDON/"__init__.py"),engine=NS(__file__=str(subject.ADDON/"engine.py")))
        with tempfile.TemporaryDirectory(dir=subject.ROOT/"_work/cataphract-fast-export-20261102") as directory:
            argv=["probe","--","--out",str(Path(directory)/"numeric"),"--start-token","unused","--source-ref","a"*40]
            with patch.object(subject,"Fixture",Failing),patch.object(subject,"pin_sources",return_value={}),patch.object(sys,"argv",argv),\
                 patch.dict(sys.modules,{"assembly_probe":NS(await_budget=lambda path:2*2**30),"bpy":fake_bpy,"cycles":fake_cycles}):
                with self.assertRaisesRegex(RuntimeError,"fixture failed"):subject.main()
            value=json.loads((Path(directory)/"numeric/API_PROBE.json").read_text())
            self.assertIn("actual callback unsupported",value["errors"][0]["error"])
            self.assertIn("cleanup refused",value["cleanup_errors"][0]);self.assertFalse(value["complete"])
            self.assertFalse((Path(directory)/"numeric/NATIVE_COMPLETE.json").exists())


if __name__=="__main__":unittest.main()
