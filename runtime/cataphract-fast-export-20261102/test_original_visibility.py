"""Actual pool methods with fake RNA/render boundaries; no native resources."""
from contextlib import contextmanager
from datetime import datetime,timezone
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'.git').exists())
FAST=ROOT/'runtime/cataphract-fast-export-20261102'
sys.path.insert(0,str(FAST))
from original_facing_group import OriginalFacingGroupPlanner
from pressure_gate import PressureGate,PressureGateError,CooperativeMemoryYield


def fixture_module(source):
    original=importlib.util.spec_from_file_location
    def redirect(name,path,*args,**kwargs):
        if name=='bounded_pool_under_test':path=source
        return original(name,path,*args,**kwargs)
    spec=original('visibility_fake_rna_'+source.parent.name,FAST/'test_hybrid_batch.py')
    module=importlib.util.module_from_spec(spec)
    with patch.object(importlib.util,'spec_from_file_location',redirect):spec.loader.exec_module(module)
    module.pool.HERE=FAST
    module.pool.FROZEN=ROOT/'art/cataphract/production/full_variants_20261028'
    return module


class Visibility(unittest.TestCase):
    def setUp(self):self.fixture=fixture_module(HERE/'hybrid_batch.py')

    def capture(self,original=True):
        f=self.fixture
        if original:
            cap=f.capture(full_inventory=True,prepared={'refs':{'x':1},'donors':{'x':1}},
                max_contexts=30,max_pixels=2**21,plan_policy=OriginalFacingGroupPlanner)
        else:cap=f.capture(selected=['horse_Bay'],max_contexts=2)
        cap.snapshot(0)
        cap.s.cycles=NS(device='GPU',samples=64,use_denoising=False,use_adaptive_sampling=False)
        cap.cam.right,cap.cam.up,cap.cam.d=np.eye(3)
        cap.out=NS(file_slots=[NS(path='')]);cap.fields=NS(file_slots=[NS(path='')for _ in range(3)],mute=False)
        cap.s.as_pointer=lambda:101;cap.s.view_layers=[NS(as_pointer=lambda:102,update=lambda:None)]
        cap._boxes=lambda entries:{entry:(10,10,6,6)for entry in entries}
        cap._field_layout=lambda saved=None:('original',)if saved is None else saved
        context=NS(scene=NS(as_pointer=lambda:201),view_layer=NS(as_pointer=lambda:202))
        @contextmanager
        def override(**values):
            before=context.scene,context.view_layer
            context.scene,context.view_layer=values['scene'],values['view_layer']
            try:yield
            finally:context.scene,context.view_layer=before
        context.temp_override=override
        runtime=NS(context=context)
        self.runtime_patch=patch.object(f.pool,'bpy',NS(data=f.fake_bpy.data,context=context))
        self.runtime_patch.start();self.addCleanup(self.runtime_patch.stop)
        cap.s.render.engine='OWNED_DIRECT'
        self.jobs=[]
        def render(arm,extent):
            self.jobs.append(extent);width,height=extent
            rgba=np.zeros((height,width,4),np.float32)
            for entry,px,py in cap._test_plan.placements:rgba[py+1:py+5,px+1:px+5]=[.2,.3,.4,1.]
            weight=rgba[:,:,3].copy()
            return NS(rgba=rgba,aid=weight*5,weight=weight,team=weight*.4),{}
        cap.render_backend=NS(engine_id='OWNED_DIRECT',validate=lambda arm:None,render=render)
        return cap

    def render(self,cap,entries):
        boxes=cap._boxes(entries)
        plan=self.fixture.view.plan_batches(boxes,width=64 if cap.plan_policy is None else 1536,
            max_pixels=cap.max_pixels,max_entries=30)[0]
        cap._test_plan=plan
        return cap._render_arm(plan,boxes,'pbr2x',{entry:i for i,entry in enumerate(entries)})

    @contextmanager
    def writes(self,cap):
        f=self.fixture;events=[];old=f.Object.__setattr__
        def write(ob,name,value):
            if name=='hide_render' and any(ob is item for slot in cap._slots for item in (*slot['objects'],*slot['lights'])):
                events.append((ob.as_pointer(),getattr(ob,name,None),value))
                if getattr(ob,'fail_hide',False)and value is True:raise RuntimeError('controlled hide setter failure')
            old(ob,name,value)
        with patch.object(f.Object,'__setattr__',write):yield events

    def test_repeat_active_geometry_set_has_zero_avoidable_hide_writes(self):
        cap=self.capture();entry=next(iter(cap.entry_views))
        cap._stage_pool([entry]);self.render(cap,[entry])
        with self.writes(cap)as events:
            cap._stage_pool([entry]);self.render(cap,[entry])
        self.assertEqual(events,[])
        self.assertTrue(all(not ob.hide_render for ob in (*cap._slots[0]['objects'],*cap._slots[0]['lights'])))

    def test_default_mode_keeps_old_hide_then_reveal_path(self):
        cap=self.capture(False);entry=next(iter(cap.entry_views))
        cap._stage_pool([entry]);self.render(cap,[entry])
        target=cap._slots[0]['objects'][0]
        with self.writes(cap)as events:
            cap._stage_pool([entry]);self.render(cap,[entry])
        self.assertEqual([row[2]for row in events if row[0]==target.as_pointer()],[True,False])

    def test_unused_slot_and_ordinal_hidden_role_and_changed_key_still_update(self):
        cap=self.capture();entries=list(cap.entry_views);cap._stage_pool(entries[:2]);self.render(cap,entries[:2])
        cap._stage_pool([entries[0]]);self.render(cap,[entries[0]])
        self.assertTrue(all(ob.hide_render for ob in (*cap._slots[1]['objects'],*cap._slots[1]['lights'])))
        # A pooled ordinal absent from the exact current tiles map cannot leak.
        extra=cap._own('objects',self.fixture.Object(cap._slots[0]['objects'][0].data))
        cap._slots[0]['objects'].append(extra);extra.hide_render=False
        cap._set_pool_visibility({ob.as_pointer()for ob in cap.tiles[0].values()},{0})
        self.assertTrue(extra.hide_render)
        case=cap.base_cases[cap.entry_views[entries[0]][0]];case['groups']['body']='not-primary'
        cap._stage_pool([entries[0]]);self.render(cap,[entries[0]])
        self.assertFalse(cap.tiles[0]['body'].visible_camera)
        target=cap.tiles[0]['body'];before=target.data
        cap.tile_material=lambda entry,material:(self.fixture.Material(99),None)
        with self.writes(cap)as events:cap._stage_pool([entries[0]])
        self.assertTrue(any(row[0]==target.as_pointer()and row[2]is True for row in events))
        self.assertIsNot(target.data,before)

    def pressure(self,root):
        run=root/'run';run.mkdir();token=run/'START.json'
        token.write_text(json.dumps(dict(schema='cat-fast-pilot-start/1',pid=os.getpid(),supervisorPid=os.getppid(),
            issuedUtc=datetime.now(timezone.utc).isoformat(),adaptiveMemory=dict(schema='cat-adaptive-start/1',session='1'*32))))
        return PressureGate.from_start(token,allowed_root=root),run

    def stream_backend(self,cap):
        def render(arm,extent):
            # The actual stream supplies its exact plan; only native fields are fake.
            width,height=extent;rgba=np.zeros((height,width,4),np.float32)
            for entry,px,py in cap._test_plan.placements:rgba[py+1:py+5,px+1:px+5]=[.2,.3,.4,1.]
            weight=rgba[:,:,3].copy();self.jobs.append(extent)
            return NS(rgba=rgba,aid=weight*5,weight=weight,team=weight*.4),{}
        cap.render_backend.render=render
        original=cap._render_arm
        def arm(plan,*args,**kwargs):cap._test_plan=plan;return original(plan,*args,**kwargs)
        cap._render_arm=arm

    def test_real_quiesce_after_release_unwinds_all_hidden_before_cleanup_ack(self):
        with tempfile.TemporaryDirectory(dir=HERE)as d:
            cap=self.capture();self.stream_backend(cap);gate,run=self.pressure(Path(d));released=[]
            def stage(name,**kwargs):
                if name=='after_pool_release':
                    released.append(any(not ob.hide_render for slot in cap._slots for ob in slot['objects']))
                    (run/'MEMORY_PRESSURE.json').write_text(json.dumps(dict(schema='cat-memory-pressure-request/1',
                        session='1'*32,sequence=1,reason='controlled safe-boundary request')))
                    gate.poll(name)
            cap.stage=stage
            with self.assertRaises(CooperativeMemoryYield):cap.stream_fields(lambda *args:None)
            self.assertEqual(released,[True])
            self.assertTrue(all(ob.hide_render for slot in cap._slots for ob in (*slot['objects'],*slot['lights'])))
            self.assertFalse((run/'MEMORY_QUIESCED.json').exists())
            # The native owner boundary is explicit: this fake backend owns no native IDs.
            cap.render_backend=None;closed=cap.close();cap._release_snapshots()
            self.assertTrue(closed['complete']);self.assertFalse(cap.clones)
            self.assertTrue(all(not values for values in cap._owned.values()))
            ack=gate.acknowledge_cleanup(dict(complete=True,remaining_owned_resources=0,errors=[]))
            self.assertIsNone(ack['checkpoint'])

    def test_partial_stage_rebuild_failure_hides_owners_outside_tiles_map(self):
        cap=self.capture();self.stream_backend(cap);old=cap._stage_pool;calls=[0]
        def stage(entries):
            calls[0]+=1
            if calls[0]!=2:return old(entries)
            mesh=cap._mesh;copies=[0]
            def fail(*args):
                copies[0]+=1
                if copies[0]==2:raise RuntimeError('controlled partial rebuild')
                return mesh(*args)
            with patch.object(cap,'_mesh',fail):return old(entries)
        cap._stage_pool=stage
        with self.assertRaisesRegex(RuntimeError,'controlled partial rebuild'):cap.stream_fields(lambda *args:None)
        self.assertEqual(calls[0],2)
        self.assertTrue(all(ob.hide_render for slot in cap._slots for ob in (*slot['objects'],*slot['lights'])))

    def test_material_restore_failure_occurs_after_all_owned_visibility_is_hidden(self):
        cap=self.capture();self.stream_backend(cap)
        class RefuseRestore(list):
            def __setitem__(self,index,value):raise RuntimeError('controlled final material restore')
        def stage(name,**kwargs):
            if name=='after_pool_release':
                for mesh,_,_ in cap.tile_geometry.values():
                    if not isinstance(mesh.materials,RefuseRestore):mesh.materials=RefuseRestore(mesh.materials)
        cap.stage=stage
        with self.assertRaisesRegex(RuntimeError,'controlled final material restore'):cap.stream_fields(lambda *args:None)
        self.assertTrue(all(ob.hide_render for slot in cap._slots for ob in (*slot['objects'],*slot['lights'])))

    def test_hide_setter_failure_is_fatal_but_other_owners_still_hidden_no_ack(self):
        with tempfile.TemporaryDirectory(dir=HERE)as d:
            cap=self.capture();self.stream_backend(cap);gate,run=self.pressure(Path(d));bad=[]
            def stage(name,**kwargs):
                if name=='after_pool_release':
                    bad.append(cap._slots[0]['objects'][0]);bad[0].fail_hide=True
                    (run/'MEMORY_PRESSURE.json').write_text(json.dumps(dict(schema='cat-memory-pressure-request/1',
                        session='1'*32,sequence=1,reason='controlled safe-boundary request')))
                    gate.poll(name)
            cap.stage=stage
            with self.writes(cap),self.assertRaises(BaseException)as caught:cap.stream_fields(lambda *args:None)
            self.assertNotIsInstance(caught.exception,CooperativeMemoryYield)
            self.assertTrue(bad);self.assertFalse(bad[0].hide_render)
            self.assertTrue(all(ob.hide_render for slot in cap._slots for ob in (*slot['objects'],*slot['lights'])if ob is not bad[0]))
            with self.assertRaises(PressureGateError):gate.acknowledge_cleanup(dict(complete=False,remaining_owned_resources=1,errors=['failed hide']))
            self.assertFalse((run/'MEMORY_QUIESCED.json').exists())


if __name__=='__main__':unittest.main()
