"""Exact film permutation and real spool/frozen-writer controls; no rendering."""
import ast
import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile
from types import ModuleType
import unittest

import numpy as np
import test_original_facing_group as fixtures

HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'.git').exists())
FAST=ROOT/'runtime/cataphract-fast-export-20261102'
sys.path.insert(0,str(FAST))
from execution_inputs import git_blob
from native_packet import encode
from phase_spool import PhaseSpool

BASE_REF='c48d5bfb9bd798c1de399234cdd68d1b83a09394'
BASE_SHA='488017174af9a127561aed25fef03c6e988c819559112305244c6f9ec859d5c7'


class Schedule(unittest.TestCase):
    planner=fixtures.Planner.planner

    @classmethod
    def setUpClass(cls):
        raw=git_blob(ROOT,BASE_REF,'runtime/cataphract-fast-export-20261102/original_facing_group.py')
        if hashlib.sha256(raw).hexdigest()!=BASE_SHA:raise AssertionError('Immutable face-major planner bytes differ')
        cls.baseline=ModuleType('immutable_face_major_planner');sys.modules[cls.baseline.__name__]=cls.baseline
        exec(compile(raw,'immutable:'+BASE_REF, 'exec'),cls.baseline.__dict__)
        path=ROOT/'art/cataphract/production/full_variants_20261028/export_action.py'
        tree=ast.parse(path.read_bytes())
        body=[n for n in tree.body if isinstance(n,(ast.ClassDef,ast.FunctionDef))and n.name in ('Writer','sha')]
        if len(body)!=2:raise AssertionError('Actual frozen Writer and sha required')
        scope=dict(Path=Path,struct=struct,hashlib=hashlib)
        exec(compile(ast.Module(body=body,type_ignores=[]),str(path),'exec'),scope)
        cls.Writer=scope['Writer']

    def setUp(self):fixtures.Planner.setUp(self)

    def old(self):
        return self.baseline.OriginalFacingGroupPlanner(self.keys,self.views,self.boxes,self.pack,
            full_source=True,mode='pbr2x',max_contexts=30,max_pixels=2**21)

    @staticmethod
    def changes(films):return sum(a.group!=b.group for a,b in zip(films,films[1:]))

    def test_group_major_reduces_actual_recipe_group_switches_23_to_2(self):
        old,new=self.old(),self.planner()
        self.assertEqual(self.changes(old.films),23)
        self.assertEqual(self.changes(new.films),2)
        self.assertEqual([(f.group,f.facing)for f in new.films],
                         [(group,face)for group in range(3)for face in range(8)])

    def test_every_original_film_descriptor_and_box_stays_exact(self):
        old,new=self.old(),self.planner()
        def films(planner):
            return {(f.facing,f.group):(f.cases,f.plan.width,f.plan.height,f.plan.placements,f.offsets)
                    for f in planner.films}
        self.assertEqual(films(old),films(new))
        self.assertEqual(dict(old.boxes),dict(new.boxes))
        self.assertEqual(len(films(new)),24)
        self.assertEqual(len({p[0]for f in new.films for p in f.plan.placements}),592)
        self.assertEqual(sorted(old.record()['film_pixels']),sorted(new.record()['film_pixels']))
        self.assertEqual([f.plan for f in new.films],list(new.plans))

    def test_real_spool_and_frozen_writers_produce_identical_canonical_bank_bytes(self):
        old,new=self.old(),self.planner()
        packets={}
        for case_index,key in enumerate(self.keys):
            for face in range(8):
                rgba=np.ones((8,8,4),np.float32)
                rgba[:,:,:3]=np.float32((case_index+face+1)/100)
                depth=np.full((8,8),8.5+face,np.float32);team=np.zeros((8,8),np.float32)
                packets[key,face]=encode(rgba,depth,team,(100,200),compression_level=1)[0]
        shadows=tuple('shadow_fixture_'+str(i)for i in range(6))
        all_keys=(*self.keys,*shadows);magic={k:b'CLY1'for k in self.keys}|{k:b'CSH1'for k in shadows}
        for i,key in enumerate(shadows):
            for face in range(8):packets[key,face]=struct.pack('<4s2H2B',b'CSH1',8,8,i,face)
        with tempfile.TemporaryDirectory(dir=ROOT/'_work')as d:
            directory=Path(d);outputs=[]
            for label,planner in (('old',old),('new',new)):
                bank=directory/label;bank.mkdir();writers={k:self.Writer(bank,k,0)for k in all_keys}
                try:
                    with PhaseSpool(writers,0,directory/(label+'.spool'),magic)as spool:
                        for film in planner.films:
                            for case in film.cases:spool.accept((case,0,film.facing),packets[case,film.facing])
                        for face in range(8):
                            for key in shadows:spool.accept((key,0,face),packets[key,face])
                        receipt=spool.finish()
                    self.assertEqual((receipt['packets'],receipt['streams'],receipt['slot_stop']),(640,80,8))
                    self.assertTrue(receipt['writers_flushed'])
                    self.assertTrue(all(w.count==8 for w in writers.values()))
                finally:
                    for writer in writers.values():writer.close()
                outputs.append({p.name:p.read_bytes()for p in bank.iterdir()})
            self.assertEqual(outputs[0],outputs[1])
            self.assertEqual(len(outputs[0]),160)


if __name__=='__main__':unittest.main()
