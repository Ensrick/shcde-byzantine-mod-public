"""Synthetic control-flow tests; native rendering/persistence stays unqualified."""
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
sys.path.insert(0,str(HERE))
spec=importlib.util.spec_from_file_location("readback_probe_subject",HERE/"cycles_readback_probe.py")
subject=importlib.util.module_from_spec(spec);spec.loader.exec_module(subject)
from buffers import NativeFields


def native_fields(extent=(32,24),state="A"):
    w,h=extent;rgba=np.zeros((h,w,4),np.float32)
    rgba[2:h-5,3:w-4]=[.6,.1,.05,1] if state=="A" else [.05,.2,.6,1]
    alpha=rgba[:,:,3]
    return NativeFields(rgba,alpha*(3 if state=="A" else 4),alpha.copy(),alpha*.25)


def records():
    return [dict(extent=film,engine_pointer=41,constructor_generation=1,outer_session_handle=77) for film in subject.FILMS]


def stats():
    return dict(constructors=1,created_outer_sessions=1,freed_outer_sessions=0,
        native_renders=3,official_finishes=3,official_updates=3,live_outer_session_handles=[77],cleanup_errors=[])


class ProbeTests(unittest.TestCase):
    def test_cold_runpy_bootstrap_from_repository_needs_no_native_or_numpy_import(self):
        script="import runpy,sys;runpy.run_path(sys.argv[1],run_name='cold_probe');assert 'bpy' not in sys.modules and 'numpy' not in sys.modules"
        p=subprocess.run([sys.executable,"-I","-c",script,str(HERE/"cycles_readback_probe.py")],
            cwd=subject.ROOT,capture_output=True,text=True,timeout=15)
        self.assertEqual(p.returncode,0,p.stderr)

    def test_fields_mapping_retains_all_scalar_values_without_normalizing(self):
        f=native_fields();f.aid[3,4]=123.25
        actual=subject.fields_dict(f)
        self.assertEqual(set(actual),set(subject.PASSES));self.assertEqual(actual["CAT_API_Z"].shape,(24,32,1))
        self.assertEqual(actual["CAT_API_Z"][3,4,0],123.25)
        self.assertIs(actual["Combined"],f.rgba)

    def test_three_real_films_combined_and_scalar_checks_are_separately_labeled(self):
        for extent,state in zip(subject.FILMS,subject.STATES):
            f=native_fields(extent,state);value=subject.compare_state(subject.fields_dict(f),f.rgba.copy(),state,np)
            self.assertEqual(value["actual_stock_combined"]["Combined"]["max_abs"],0)
            self.assertFalse(value["scalar_stock_reference_read"])
            self.assertGreater(value["vertical_flip_alpha_difference"],.1)

    def test_wrong_orientation_stock_and_stale_B_cannot_qualify(self):
        f=native_fields();values=subject.fields_dict(f)
        with self.assertRaisesRegex(RuntimeError,"stock"):subject.compare_state(values,f.rgba[::-1].copy(),"A",np)
        with self.assertRaisesRegex(RuntimeError,"camera Z"):subject.compare_state(values,f.rgba.copy(),"B",np)
        changed=f.rgba.copy();changed[5,7,0]+=.001
        with self.assertRaisesRegex(RuntimeError,"stock"):subject.compare_state(values,changed,"A",np)

    def test_symmetric_fixture_is_rejected_even_when_stock_matches(self):
        f=native_fields((32,24));f.rgba[:]=0;f.rgba[4:20,3:29]=[.6,.1,.05,1]
        alpha=f.rgba[:,:,3];f=NativeFields(f.rgba,alpha*3,alpha.copy(),alpha*.25)
        with self.assertRaisesRegex(RuntimeError,"orientation"):subject.compare_state(subject.fields_dict(f),f.rgba.copy(),"A",np)

    def test_reuse_requires_generation_handle_all_jobs_and_no_premature_free(self):
        proof=subject.qualify_reuse(stats(),records())
        self.assertTrue(proof["one_rendered_engine_instance_observed"]);self.assertFalse(proof["hardware_blas_reuse_proven"])
        for fault in ("ctor","free","updates","live","errors","generation","pointer","session","film","missing"):
            s,r=stats(),records()
            if fault=="ctor":s["constructors"]=0
            elif fault=="free":s["freed_outer_sessions"]=1
            elif fault=="updates":s["official_updates"]=2
            elif fault=="live":s["live_outer_session_handles"]=[78]
            elif fault=="errors":s["cleanup_errors"]=["free failed"]
            elif fault in ("generation","pointer","session"):
                r[1][{"generation":"constructor_generation","pointer":"engine_pointer","session":"outer_session_handle"}[fault]]+=1
            elif fault=="film":r[1]["extent"]=(32,24)
            else:r.pop()
            with self.subTest(fault=fault),self.assertRaises(RuntimeError):subject.qualify_reuse(s,r)

    def test_actual_676_two_initializer_calls_one_rendered_generation_is_qualified_and_reported(self):
        # Measured676 readback_api_20261103T130330Z: no render receipt for init1,
        # all3 renders used generation2, one native create, zero pre-close frees.
        s,r=stats(),records();s["constructors"]=2
        for row in r:row.update(constructor_generation=2,constructors=2,
            engine_pointer=2696129262600,outer_session_handle=2696128008384)
        s["live_outer_session_handles"]=[2696128008384]
        proof=subject.qualify_reuse(s,r)
        self.assertEqual(proof["total_initializer_calls"],2)
        self.assertEqual(proof["rendered_initializer_generations"],[2])
        self.assertEqual(proof["initializer_generations_without_render_receipts"],1)
        self.assertFalse(proof["initializer_call_cause_observed"])
        self.assertFalse(proof["inner_session_reuse_directly_observed"])

    def test_two_actual_rendered_generations_refuse_even_if_pointer_was_recycled(self):
        s,r=stats(),records();s["constructors"]=2
        r[1]["constructor_generation"]=2
        with self.assertRaisesRegex(RuntimeError,"constructor_generation"):subject.qualify_reuse(s,r)

    def test_session_recreate_or_intermediate_free_refuses_with_extra_unrendered_init(self):
        for fault in ("recreate","free","invalid_generation"):
            s,r=stats(),records();s["constructors"]=2
            for row in r:row["constructor_generation"]=2
            if fault=="recreate":s["created_outer_sessions"]=2
            elif fault=="free":s["freed_outer_sessions"]=1
            else:
                for row in r:row["constructor_generation"]=3
            with self.subTest(fault=fault),self.assertRaises(RuntimeError):subject.qualify_reuse(s,r)

    def test_flow_collects_stock_first_then_three_separate_jobs_in_one_manager(self):
        owner=object.__new__(subject.ReadbackFixture);owner.np=np;owner.manager=None;owner.arrays={}
        owner.result=dict(references=dict(stock_combined=[]),candidate=[])
        owner.scene=NS(render=NS(resolution_x=32,resolution_y=32),view_layers=[object()])
        owner.bpy=owner.cycles=None;owner.events=[];owner.state=None
        owner.build=lambda:owner.events.append("build")
        owner.apply=lambda state:(setattr(owner,"state",state),owner.events.append("apply."+state))
        owner.at=lambda stage:None;owner.input_state=lambda state:{"state":state}
        def archive(label,values):owner.arrays[label]={k:v.copy() for k,v in values.items()};return {}
        owner.archive=archive
        def stock(index):owner.events.append("stock."+str(index));return native_fields(subject.FILMS[index],owner.state).rgba,{}
        owner.stock_combined_variable=stock
        class Manager:
            def __init__(self,*args,**kwargs):self.closed=False;self.count=0;owner.events.append("manager.init")
            def __enter__(self):owner.events.append("manager.enter");return self
            def __exit__(self,*args):self.close()
            def render(self):
                owner.events.append("direct."+str(self.count));i=self.count;self.count+=1
                return native_fields((owner.scene.render.resolution_x,owner.scene.render.resolution_y),owner.state),records()[i]
            def stats(self):
                value=stats()
                if self.closed:value.update(freed_outer_sessions=1,live_outer_session_handles=[])
                return value
            def close(self):self.closed=True;return dict(complete=True)
        with patch.object(subject,"CyclesReadback",Manager):owner.run()
        self.assertLess(owner.events.index("stock.2"),owner.events.index("manager.enter"))
        self.assertEqual([e for e in owner.events if e.startswith("direct.")],["direct.0","direct.1","direct.2"])
        self.assertEqual(owner.events.count("manager.init"),1);self.assertTrue(owner.result["api_supported"])
        self.assertEqual(len(owner.result["candidate"]),3);self.assertEqual(len(owner.result["comparisons"]),3)

    def test_native_budget_is_checked_before_bpy_import(self):
        argv=["probe","--","--out","unused","--start-token","unused","--source-ref","a"*40]
        with patch.object(subject,"pin_sources",return_value={}),patch.object(sys,"argv",argv),\
             patch.dict(sys.modules,{"assembly_probe":NS(await_budget=lambda path:2*2**30+1)}):
            with self.assertRaisesRegex(RuntimeError,"<=2GiB"):subject.main()

    def test_pre_close_source_main_and_context_guard_precedes_engine_cleanup(self):
        owner=object.__new__(subject.ReadbackFixture)
        owner.before={k:{} for k in subject.KINDS};owner.owned={k:[] for k in subject.KINDS}
        owner.protected={};owner.context={};owner.result=dict(factory_render_result_before=[])
        owner.scene=None;owner.at=lambda stage:None;owner.bpy=NS(data=NS(user_map=lambda **kwargs:{}))
        for fault in ("none","Main","source","context","unknown_result"):
            now={k:{} for k in subject.KINDS}
            if fault=="Main":now["objects"][91]=object()
            if fault=="unknown_result":now["images"][92]=NS(type="IMAGE")
            with patch.object(subject,"main_ids",return_value=now),\
                 patch.object(subject,"source_state",return_value={"changed":True} if fault=="source" else {}),\
                 patch.object(subject,"context_state",return_value={"changed":True} if fault=="context" else {}),\
                 patch.object(subject,"factory_render_results",return_value=[]):
                if fault=="none":
                    owner.pre_close_guard()
                    self.assertTrue(owner.result["pre_close_guard"]["before_global_engine_release"])
                else:
                    with self.subTest(fault=fault),self.assertRaises(RuntimeError):owner.pre_close_guard()

    def test_pre_close_incoming_foreign_owner_and_unexplained_users_refuse(self):
        class ID:
            users=0;use_fake_user=False
            def __init__(self,p):self.p=p
            def as_pointer(self):return self.p
        owned,foreign=ID(31),ID(32)
        for fault in ("owner","count"):
            owner=object.__new__(subject.ReadbackFixture)
            owner.before={k:{} for k in subject.KINDS};owner.owned={k:[] for k in subject.KINDS}
            owner.owned["materials"]=[owned];now={k:{} for k in subject.KINDS};now["materials"][31]=owned
            owner.protected={};owner.context={};owner.scene=None;owner.result={}
            owned.users=1 if fault=="count" else 0
            users={owned:{foreign}} if fault=="owner" else {}
            owner.bpy=NS(data=NS(user_map=lambda **kwargs:users))
            with patch.object(subject,"main_ids",return_value=now),patch.object(subject,"source_state",return_value={}),\
                 patch.object(subject,"context_state",return_value={}):
                with self.subTest(fault=fault),self.assertRaises(RuntimeError):owner.pre_close_guard()

    def test_primary_and_cleanup_failure_receipts_cannot_publish_completion(self):
        class Failing:
            def __init__(self,*args):self.result=dict(stage="native.pass_read",errors=[],cleanup_errors=[],api_supported=False)
            def run(self):raise RuntimeError("native pass unavailable")
            def close(self):raise RuntimeError("native lifecycle refused")
        with tempfile.TemporaryDirectory(dir=subject.ROOT/"_work/cataphract-fast-export-20261102") as directory:
            out=Path(directory)/"numeric"
            argv=["probe","--","--out",str(out),"--start-token","unused","--source-ref","a"*40]
            with patch.object(subject,"pin_sources",return_value={}),patch.object(subject,"official_signature",return_value={}),\
                 patch.object(subject,"ReadbackFixture",Failing),patch.object(sys,"argv",argv),\
                 patch.dict(sys.modules,{"assembly_probe":NS(await_budget=lambda path:2*2**30),"bpy":NS(),"cycles":NS()}):
                with self.assertRaisesRegex(RuntimeError,"fixture failed"):subject.main()
            value=json.loads((out/"API_PROBE.json").read_text())
            self.assertIn("pass unavailable",value["errors"][0]["error"])
            self.assertIn("lifecycle refused",value["cleanup_errors"][0])
            self.assertFalse(value["complete"]);self.assertFalse((out/"NATIVE_COMPLETE.json").exists())


if __name__=="__main__":unittest.main()
