"""Pure source-point boxes and frozen shelf AST; native boundaries are fakes."""
import ast
import copy
import importlib.util
import math
from pathlib import Path
import sys
from types import MethodType,SimpleNamespace as NS
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'.git').exists())
FAST=ROOT/'runtime/cataphract-fast-export-20261102';sys.path.insert(0,str(FAST))
import numpy as np
from test_hybrid_batch import pool,view,FakeMatrix
from render_catalog import SourceRenderCatalog
spec=importlib.util.spec_from_file_location('original_layout_subject',HERE/'original_group_layout.py')
subject=importlib.util.module_from_spec(spec)
with patch.dict(sys.modules,{'view_batch':view}):spec.loader.exec_module(subject)


def fixture():
    keys=pool.inventory_cases();points={};cases={}
    for i,key in enumerate(keys):
        name='source_'+key;rx=20+i%4;ry=25+i%5
        points[name]=np.array([[-rx,-ry,0.],[rx,-ry,0.],[rx,ry,0.],[-rx,ry,0.]],np.float64)
        cases[key]=dict(objects={name},groups={name:'primary'},role='primary')
    cap=NS(phase=0,full_source=True,max_contexts=8,max_pixels=1024**2,tile_width=1024,
        render_keys=keys,entry_views={key+'__face_'+str(face):(key,face)for key in keys for face in range(8)},
        base_cases=cases,cases=cases,points=points,cam=NS(W=768,H=768,to_px=lambda p:p[:,:2]+384.))
    cap.render_catalog=SourceRenderCatalog(cap);cap._boxes=MethodType(pool._Pool._boxes,cap)
    cap._stage_pool=lambda *a:(_ for _ in()).throw(AssertionError('Native staging forbidden in planner'))
    return cap


def frozen_prefix():
    path=ROOT/'art/cataphract/production/full_variants_20261028/tiled_capture.py'
    cls=next(n for n in ast.parse(path.read_bytes()).body if isinstance(n,ast.ClassDef)and n.name=='TiledCapture')
    fn=next(n for n in cls.body if isinstance(n,ast.FunctionDef)and n.name=='batch')
    start=next(i for i,n in enumerate(fn.body)if isinstance(n,ast.Assign)
        and any(isinstance(t,ast.Name)and t.id=='rot'for t in n.targets))
    stop=next(i for i,n in enumerate(fn.body[start:],start)if isinstance(n,ast.Assert)
        and any(isinstance(t,ast.Name)and t.id=='height'for t in ast.walk(n)))
    body=copy.deepcopy(fn.body[start:stop+1])
    body.append(ast.Return(ast.Tuple([ast.Name(n,ast.Load())for n in('boxes','packing','width','height')],ast.Load())))
    node=ast.FunctionDef(name='frozen_layout',args=copy.deepcopy(fn.args),body=body,decorator_list=[],returns=None)
    scope=dict(np=np,math=math,Matrix=FakeMatrix)
    exec(compile(ast.fix_missing_locations(ast.Module([node],type_ignores=[])),str(path),'exec'),scope)
    return scope['frozen_layout']


class Tests(unittest.TestCase):
    def test_exact_frozen_box_and_shelf_algorithm_on_same_current_source_points(self):
        cap=fixture();before={k:v.tobytes()for k,v in cap.points.items()};keys=list(cap.render_keys[44:])
        old_boxes,packing,width,height=frozen_prefix()(cap,keys,5)
        plan,boxes,offsets,record=subject.OriginalGroupLayout(cap).replay()
        self.assertEqual(record['full_group_boxes'],{k:list(v)for k,v in old_boxes.items()})
        self.assertEqual((plan.width,plan.height),(width,height));self.assertEqual(width,1536)
        self.assertEqual({k:(x,y)for k,x,y in record['full_group_placements']},packing)
        self.assertEqual(tuple(e for e,_,_ in plan.placements),subject.ENTRIES)
        for entry,x,y in plan.placements:
            case=entry.split('__face_')[0];self.assertEqual((x,y),packing[case]);self.assertEqual(tuple(boxes[entry]),tuple(old_boxes[case]))
        self.assertEqual(tuple(offsets.values()),tuple(range(1900,2700,100)))
        self.assertEqual(record['staged_contexts'],8);self.assertEqual(record['full_group_cases'],30)
        self.assertFalse(record['historical_xy_independently_recorded']);self.assertFalse(record['quality_equivalence_verified'])
        self.assertEqual(before,{k:v.tobytes()for k,v in cap.points.items()})

    def test_full_original_extent_is_not_recomputed_or_repacked_from_eight_subset(self):
        cap=fixture();plan,boxes,_,record=subject.OriginalGroupLayout(cap).replay()
        repacked=view.plan_batches(boxes,width=1536,max_pixels=1024**2,max_entries=8)[0]
        self.assertNotEqual((plan.height,plan.placements),(repacked.height,repacked.placements))
        self.assertEqual(record['worst_case_output_bytes'],84*plan.width*plan.height+32*1024**2)

    def test_native_pixel_and_output_guards_precede_any_staging(self):
        for height in(521,683):
            cap=fixture();bad=view.BatchPlan(1536,height,tuple((k,4,4)for k in cap.render_keys[44:]))
            with self.subTest(height=height),patch.object(subject,'plan_batches',return_value=(bad,)),self.assertRaisesRegex(RuntimeError,'one-megapixel/96MiB'):
                subject.OriginalGroupLayout(cap).replay()
        cap=fixture()
        with patch.object(subject,'plan_batches',return_value=(object(),object())),self.assertRaisesRegex(RuntimeError,'one original shelf'):
            subject.OriginalGroupLayout(cap).replay()

    def test_wrong_scope_and_original_offset_order_refuse(self):
        for fault in('phase','boolphase','contexts','pixels','catalog','face','order'):
            cap=fixture()
            if fault=='phase':cap.phase=1
            if fault=='boolphase':cap.phase=False
            if fault=='contexts':cap.max_contexts=32
            if fault=='pixels':cap.max_pixels=2*1024**2
            if fault=='catalog':cap.render_catalog=NS()
            if fault=='face':cap.entry_views[subject.ENTRIES[0]]=('shield_19_black',4)
            if fault=='order':
                keys=list(cap.render_keys);keys[63],keys[64]=keys[64],keys[63];cap.render_keys=tuple(keys)
            with self.subTest(fault=fault),self.assertRaises(RuntimeError):subject.OriginalGroupLayout(cap).replay()


if __name__=='__main__':unittest.main()
