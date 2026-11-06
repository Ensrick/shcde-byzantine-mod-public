"""Exact planner/default compatibility; original native point IO stays fake."""
import hashlib
import importlib.util
from pathlib import Path
import sys
from types import MethodType, ModuleType, SimpleNamespace as NS
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if(p/'.git').exists())
FAST=ROOT/'runtime/cataphract-fast-export-20261102';sys.path.insert(0,str(FAST))
import numpy as np
from test_hybrid_batch import pool,view
from render_catalog import SourceRenderCatalog
from execution_inputs import git_blob

BASELINE=git_blob(ROOT,'058b22c8e55dcf2c0c516ab8a29f942f5ff307eb',
                  'runtime/cataphract-fast-export-20261102/original_group_layout.py')
assert hashlib.sha256(BASELINE).hexdigest()=='7340b83851da103358da5eac801ca374c88782db3e8cd7a1f756b69094c5f19b'
old=ModuleType('frozen_original_group_layout')
spec=importlib.util.spec_from_file_location('full_original_group_layout',HERE/'original_group_layout.py')
subject=importlib.util.module_from_spec(spec)
with patch.dict(sys.modules,{'view_batch':view}):
    exec(compile(BASELINE,'frozen7340_original_group_layout','exec'),old.__dict__)
    spec.loader.exec_module(subject)


def fixture(contexts=8):
    keys=pool.inventory_cases();points={};cases={}
    for i,key in enumerate(keys):
        name='source_'+key;rx=20+i%4;ry=25+i%5
        points[name]=np.array([[-rx,-ry,0.],[rx,-ry,0.],[rx,ry,0.],[-rx,ry,0.]],np.float64)
        cases[key]=dict(objects={name},groups={name:'primary'},role='primary')
    cap=NS(phase=0,full_source=True,max_contexts=contexts,max_pixels=1024**2,tile_width=1024,
        render_keys=keys,entry_views={key+'__face_'+str(face):(key,face)for key in keys for face in range(8)},
        base_cases=cases,cases=cases,points=points,cam=NS(W=768,H=768,to_px=lambda p:p[:,:2]+384.))
    cap.render_catalog=SourceRenderCatalog(cap);cap._boxes=MethodType(pool._Pool._boxes,cap)
    cap._stage_pool=lambda *a:(_ for _ in()).throw(AssertionError('Native staging forbidden in planner'))
    return cap


class Tests(unittest.TestCase):
    def test_default_eight_replay_exactly_matches_frozen_7340_helper(self):
        cap=fixture();before={k:v.tobytes()for k,v in cap.points.items()}
        expected=old.OriginalGroupLayout(cap).replay()
        self.assertEqual(subject.OriginalGroupLayout(cap).replay(),expected)
        self.assertEqual(subject.OriginalGroupLayout(cap).replay(full_group=False),expected)
        self.assertEqual(before,{k:v.tobytes()for k,v in cap.points.items()})

    def test_full30_preserves_full_old_raster_xy_original_order_and_dense_offsets(self):
        cap=fixture(30);old_cap=fixture()
        _,_,_,baseline=old.OriginalGroupLayout(old_cap).replay()
        before={k:v.tobytes()for k,v in cap.points.items()}
        plan,boxes,offsets,record=subject.OriginalGroupLayout(cap).replay(full_group=True)
        keys=tuple(cap.render_keys[44:]);entries=tuple(key+'__face_5'for key in keys)
        self.assertEqual(tuple(e for e,_,_ in plan.placements),entries)
        self.assertEqual(len(plan.placements),30)
        self.assertEqual((plan.width,plan.height),(baseline['width'],baseline['height']))
        packing={key:(x,y)for key,x,y in baseline['full_group_placements']}
        self.assertEqual(plan.placements,tuple((entry,*packing[key])for key,entry in zip(keys,entries)))
        self.assertEqual(boxes,{entry:tuple(baseline['full_group_boxes'][key])for key,entry in zip(keys,entries)})
        self.assertEqual(offsets,{entry:100*i for i,entry in enumerate(entries)})
        self.assertEqual(offsets['shield_20__face_5'],2100)
        self.assertEqual((record['full_group_cases'],record['staged_contexts']),(30,30))
        self.assertTrue(record['full_group_native'])
        self.assertTrue(record['full_group_participation'])
        self.assertFalse(record['omitted_contexts_can_change_secondary_rays'])
        self.assertFalse(record['historical_xy_independently_recorded'])
        self.assertFalse(record['quality_equivalence_verified'])
        self.assertEqual(record['clip_end'],3400)
        pixels=plan.width*plan.height;raw=56*pixels
        _,_,target_w,target_h=boxes['shield_20__face_5']
        components=dict(archive_bytes=raw+(raw//16384+1)*5+65536,
            stock_fields_bytes=28*pixels+4*1024**2,witness_files_bytes=6*4*1024**2,
            report_bytes=2*1024**2,log_bytes=8*1024**2,other_owned_text_bytes=2*1024**2,
            target_packets_bytes=3*(12*target_w*target_h+65536+16))
        self.assertEqual(record['output_forecast_components'],components)
        self.assertEqual(record['archive_raw_bytes'],raw)
        self.assertEqual(record['worst_case_output_bytes'],sum(components.values()))
        self.assertLessEqual(record['worst_case_output_bytes'],96*1024**2)
        self.assertFalse(record['native_memory_fit_established'])
        self.assertEqual(before,{k:v.tobytes()for k,v in cap.points.items()})

    def test_existing_default_render_arm_dense_enumeration_needs_no_diagnostic_map(self):
        plan,_,offsets,_=subject.OriginalGroupLayout(fixture(30)).replay(full_group=True)
        # These are the exact inherited dense enumeration values. This control
        # neither emulates rendering nor relaxes the separate eight-map guard.
        self.assertEqual(offsets,{entry:100.*i for i,(entry,_,_)in enumerate(plan.placements)})
        self.assertEqual(max(offsets.values()),2900)
        self.assertEqual(view.context_clip_end(30,20.),3400.)

    def test_explicit_bool_and_matching_constructor_capacity_are_required(self):
        for value in(None,0,1,30,'true',[],{}):
            with self.subTest(value=value),self.assertRaisesRegex(RuntimeError,'exact bool'):
                subject.OriginalGroupLayout(object()).replay(full_group=value)
        for contexts,full in((8,True),(30,False),(32,True)):
            with self.subTest(contexts=contexts,full=full),self.assertRaisesRegex(RuntimeError,'selected-context'):
                subject.OriginalGroupLayout(fixture(contexts)).replay(full_group=full)

    def test_full30_keeps_native_pixel_output_and_single_film_bounds_before_staging(self):
        for height in(521,683):
            cap=fixture(30);bad=view.BatchPlan(1536,height,tuple((key,4,4)for key in cap.render_keys[44:]))
            with self.subTest(height=height),patch.object(subject,'plan_batches',return_value=(bad,)):
                with self.assertRaisesRegex(RuntimeError,'one-megapixel/96MiB'):
                    subject.OriginalGroupLayout(cap).replay(full_group=True)
        with patch.object(subject,'plan_batches',return_value=(object(),object())):
            with self.assertRaisesRegex(RuntimeError,'one original shelf'):
                subject.OriginalGroupLayout(fixture(30)).replay(full_group=True)

    def test_full_group_rejects_wrong_pose_or_face_without_a_render_or_stage(self):
        for fault in('phase','boolphase','face','source','catalog'):
            cap=fixture(30)
            if fault=='phase':cap.phase=1
            if fault=='boolphase':cap.phase=False
            if fault=='face':cap.entry_views[subject.ENTRIES[0]]=('shield_19_black',4)
            if fault=='source':cap.full_source=False
            if fault=='catalog':cap.render_catalog=NS()
            with self.subTest(fault=fault),self.assertRaises(RuntimeError):
                subject.OriginalGroupLayout(cap).replay(full_group=True)

    def test_frozen_helper_has_no_full_group_keyword_route(self):
        with self.assertRaisesRegex(TypeError,'full_group'):
            old.OriginalGroupLayout(fixture(30)).replay(full_group=True)


if __name__=='__main__':unittest.main()
