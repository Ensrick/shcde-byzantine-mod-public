"""Real render-arm AST, original fake context/backend; no native execution."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'.git').exists())
FAST=ROOT/'runtime/cataphract-fast-export-20261102'
sys.path.insert(0,str(FAST))
import numpy as np
from test_render_arm_context import fixture as context_fixture
from test_hybrid_batch import pool,view,Object
from execution_inputs import git_blob

BASELINE_REF='6abce3288fbec8f7ffde09a497168f642e3180e7'
BASELINE_RAW=git_blob(ROOT,BASELINE_REF,'runtime/cataphract-fast-export-20261102/hybrid_batch.py')
BASELINE_SHA='8f499596c75a44de11634d2323bae1a5ae2cc91b96b9235384137b8f6f0da4c8'
assert hashlib.sha256(BASELINE_RAW).hexdigest()==BASELINE_SHA

ENTRIES=('shield_19_black__face_5','shield_19_yellow__face_5','shield_20__face_5',
         'shield_20_black__face_5','shield_20_yellow__face_5','shield_21__face_5',
         'shield_21_black__face_5','shield_21_yellow__face_5')
OFFSETS={entry:1900+100*i for i,entry in enumerate(ENTRIES)}


def method(path,runtime):
    raw=BASELINE_RAW if path.name=='BASELINE_hybrid_batch.py' else path.read_bytes()
    tree=ast.parse(raw);cls=next(v for v in tree.body if isinstance(v,ast.ClassDef)and v.name=='_Pool')
    node=next(v for v in cls.body if isinstance(v,ast.FunctionDef)and v.name=='_render_arm')
    scope=dict(vars(pool),bpy=runtime)
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),'exec'),scope)
    return scope['_render_arm']


def fixture(directory):
    value=context_fixture(directory);cap=value.cap
    cap.max_contexts=8;cap.max_pixels=1024**2
    cap.entry_views={entry:('horse_Bay',5)for entry in ENTRIES}
    slots=[];tiles={}
    for i,entry in enumerate(ENTRIES):
        obj=Object(cap.clones['body'].data.copy());obj.material_slots[0].link='DATA'
        slots.append(dict(objects=[obj],lights=[NS(hide_render=True,matrix_world=np.eye(4))],
            pieces={p.key:p for p in cap.render_catalog.pieces('horse_Bay',entry)}))
        tiles[i]={'body':obj}
    cap._slots=slots;cap.tiles=tiles;cap.tile_lights={i:s['lights']for i,s in enumerate(slots)}
    value.plan=NS(width=1024,height=163,pixels=1024*163,placements=tuple((e,4+93*i,4)for i,e in enumerate(ENTRIES)))
    value.boxes={e:(297,307,85,155)for e in ENTRIES};value.active={e:i for i,e in enumerate(ENTRIES)}
    rgba=np.zeros((163,1024,4),np.float32)
    for _,x,y in value.plan.placements:rgba[y+1:y+5,x+1:x+5]=[.2,.3,.4,1.]
    weight=rgba[:,:,3].copy();fields=NS(rgba=rgba,aid=weight*5,weight=weight,team=weight*.4)
    def render(arm,extent):
        if value.events!=['owned_update']:raise AssertionError('Owned layer before backend required')
        if(value.runtime.context.scene,value.runtime.context.view_layer)!=value.original:raise AssertionError('Context restoration required')
        value.events.append('backend');return fields,{}
    cap.render_backend.render=render
    return value


def state(value):
    cap=value.cap
    return dict(render=vars(cap.s.render).copy(),camera=vars(cap.cam.cam.data).copy(),
        clones=[o.hide_render for o in cap.clones.values()],source_lights=[o.hide_render for o in cap.source_lights],
        objects=[(o.hide_render,o.matrix_world.tobytes(),getattr(o,'pass_index',None))for s in cap._slots for o in s['objects']],
        lights=[(o.hide_render,o.matrix_world.tobytes())for s in cap._slots for o in s['lights']],
        field_mute=cap.fields.mute,paths=[s.path for s in cap.fields.file_slots])


class Tests(unittest.TestCase):
    def invoke(self,value,path='hybrid_batch.py',**kwargs):
        return method(HERE/path,value.runtime)(value.cap,value.plan,value.boxes,'pbr2x',value.active,**kwargs)

    def test_preserved_baseline_cannot_accept_explicit_old_offsets(self):
        self.assertEqual(hashlib.sha256(BASELINE_RAW).hexdigest(),BASELINE_SHA)
        with tempfile.TemporaryDirectory(dir=HERE)as directory:
            value=fixture(directory);before=state(value)
            with self.assertRaisesRegex(TypeError,'diagnostic_offsets'):
                self.invoke(value,'BASELINE_hybrid_batch.py',diagnostic_offsets=OFFSETS,diagnostic_clip_end=3400.)
            self.assertEqual(state(value),before);self.assertEqual(value.events,[])

    def test_default_fields_transforms_clip_pass_indices_and_context_match_baseline(self):
        results=[]
        for path in('BASELINE_hybrid_batch.py','hybrid_batch.py'):
            with tempfile.TemporaryDirectory(dir=HERE)as directory:
                value=fixture(directory);records,report=self.invoke(value,path)
                results.append((records,[o.matrix_world.copy()for s in value.cap._slots for o in s['objects']],
                    [o.pass_index for s in value.cap._slots for o in s['objects']],
                    value.cap.cam.cam.data.clip_end,value.events,report['transport']))
        a,b=results
        for key in a[0]:
            for field in('rgba','depth','team'):self.assertEqual(a[0][key][field].tobytes(),b[0][key][field].tobytes())
            self.assertEqual(a[0][key]['origin'],b[0][key]['origin'])
        for x,y in zip(a[1],b[1]):np.testing.assert_array_equal(x,y)
        self.assertEqual(a[2:],b[2:]);self.assertEqual(b[2],[i*100 for i in range(8)])

    def test_original_offsets_change_only_world_axis_translation_and_pass_index(self):
        results=[]
        for kwargs in({},dict(diagnostic_offsets=OFFSETS,diagnostic_clip_end=3400)):
            with tempfile.TemporaryDirectory(dir=HERE)as directory:
                value=fixture(directory);before=copy.deepcopy(OFFSETS);records,_=self.invoke(value,**kwargs)
                self.assertEqual(OFFSETS,before)
                results.append((value,[o.matrix_world.copy()for s in value.cap._slots for o in s['objects']],
                    [s['lights'][0].matrix_world.copy()for s in value.cap._slots],records))
        old,new=results
        for i,entry in enumerate(ENTRIES):
            expected=old[1][i].copy();expected[2,3]+=OFFSETS[entry]-100*i
            np.testing.assert_array_equal(new[1][i],expected)
            expected=old[2][i].copy();expected[2,3]+=OFFSETS[entry]-100*i
            np.testing.assert_array_equal(new[2][i],expected)
            self.assertEqual(new[0].cap._slots[i]['objects'][0].pass_index,OFFSETS[entry])
            self.assertEqual(old[3][entry]['rgba'].tobytes(),new[3][entry]['rgba'].tobytes()) # Backend fields explicit fake.
        self.assertEqual(new[0].cap._slots[2]['objects'][0].pass_index,2100)
        self.assertEqual(new[0].cap.cam.cam.data.clip_end,3400)
        self.assertEqual(new[0].events,['owned_update','backend'])
        self.assertEqual((new[0].runtime.context.scene,new[0].runtime.context.view_layer),new[0].original)

    def test_invalid_diagnostic_map_or_clip_refuses_before_any_mutation_or_backend(self):
        faults=('missing','extra','bool','nan','infinite','fraction','negative','over','huge','clip_missing',
                'offset_missing','clip_bool','clip_nan','clip_over','clip_short','seven','duplicate','contexts')
        for fault in faults:
            with self.subTest(fault=fault),tempfile.TemporaryDirectory(dir=HERE)as directory:
                value=fixture(directory);offsets=dict(OFFSETS);clip=3400
                if fault=='missing':offsets.pop(ENTRIES[0])
                if fault=='extra':offsets['foreign']=100
                if fault in('bool','nan','infinite','fraction','negative','over','huge'):
                    offsets[ENTRIES[0]]={'bool':True,'nan':float('nan'),'infinite':float('inf'),'fraction':100.5,'negative':-100,'over':3200,'huge':10**1000}[fault]
                if fault=='clip_missing':clip=None
                if fault=='offset_missing':offsets=None
                if fault=='clip_bool':clip=True
                if fault=='clip_nan':clip=float('nan')
                if fault=='clip_over':clip=3401
                if fault=='clip_short':clip=2600
                if fault=='seven':value.plan.placements=value.plan.placements[:-1]
                if fault=='duplicate':value.plan.placements=value.plan.placements[:-1]+(value.plan.placements[0],)
                if fault=='contexts':value.cap.max_contexts=32
                before=state(value)
                value.cap.render_backend.validate=lambda arm:(_ for _ in()).throw(AssertionError('Validation reached after bad map'))
                with self.assertRaises(ValueError):self.invoke(value,diagnostic_offsets=offsets,diagnostic_clip_end=clip)
                self.assertEqual(state(value),before);self.assertEqual(value.events,[]);self.assertEqual(value.stages,[])

    def test_fixed_map_is_exact_unsorted_original_group_index_not_packing_index(self):
        inputs=json.loads((ROOT/'art/cataphract/production/full_variants_20261028/inputs.json').read_bytes())
        receipt=json.loads((ROOT/'art/cataphract/review/variant_fit_finish_r114/shield_exception_receipt_C.json').read_bytes())
        yellow={row['key']for row in receipt['rows']if row['color']=='Yellow'}
        keys=['core_'+s+'_'+f+b for s in('lamellar','scale')for f in('steel','fire_gilded')for b in('','_black')]
        keys+=['horse_'+c['key']for c in inputs['coats']]
        for row in inputs['shields']:
            keys+=['shield_'+str(row['index']).zfill(2)+suffix for suffix in('','_black','_yellow')if suffix!='_yellow'or row['key']in yellow]
        self.assertEqual(len(keys),74);group=keys[44:]
        self.assertEqual(OFFSETS,{e:100*group.index(e.split('__face_')[0])for e in ENTRIES})


if __name__=='__main__':unittest.main()
