"""Pure exact frozen-packer AST controls; no Blender import, arrays or staging."""
import ast
from dataclasses import dataclass
import importlib.util
import json
from operator import index
from pathlib import Path
import sys
from types import ModuleType
import unittest

import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'.git').exists())
spec=importlib.util.spec_from_file_location('original_facing_policy',HERE/'original_facing_group.py')
subject=importlib.util.module_from_spec(spec);sys.modules[spec.name]=subject;spec.loader.exec_module(subject)


def frozen_packer():
    source=ROOT/'runtime/cataphract-fast-export-20261102/view_batch.py'
    tree=ast.parse(source.read_bytes())
    body=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))and n.name in('_integer','BatchPlan','plan_batches')]
    module=ModuleType('exact_original_packer');sys.modules[module.__name__]=module
    module.__dict__.update(dataclass=dataclass,index=index,np=np,MAX_PIXELS=8*2**20,MAX_LINKED_CONTEXTS=63,DEFAULT_CONTEXTS=32)
    exec(compile(ast.Module(body,type_ignores=[]),str(source),'exec'),module.__dict__)
    return module.plan_batches


class Planner(unittest.TestCase):
    def setUp(self):
        self.keys=tuple('case_'+str(i).zfill(2)for i in range(74))
        self.views={key+'__face_'+str(face):(key,face)for key in self.keys for face in range(8)}
        self.boxes={entry:(100,200,48+16*(self.keys.index(key)%3),40+8*(self.keys.index(key)%4))for entry,(key,face)in self.views.items()}
        self.pack=frozen_packer()

    def planner(self,**kw):
        args=dict(full_source=True,mode='pbr2x',max_contexts=30,max_pixels=2**21);args.update(kw)
        return subject.OriginalFacingGroupPlanner(self.keys,self.views,self.boxes,self.pack,**args)

    def test_all24_exact_original_xy_case_order_and_dense_offsets(self):
        result=self.planner();self.assertEqual(len(result.plans),24)
        observed=[]
        for film in result.films:
            begin,end=subject.GROUPS[film.group];cases=self.keys[begin:end]
            bare={key:self.boxes[key+'__face_'+str(film.facing)]for key in cases}
            expected=self.pack(bare,width=1536,max_pixels=8*2**20,max_entries=32)[0]
            xy={key:(x,y)for key,x,y in expected.placements}
            self.assertEqual(film.plan.placements,tuple((key+'__face_'+str(film.facing),*xy[key])for key in cases))
            self.assertEqual(film.offsets,tuple((row[0],100.*i)for i,row in enumerate(film.plan.placements)))
            self.assertEqual(film.plan.height,expected.height);observed.extend(row[0]for row in film.plan.placements)
        self.assertEqual(set(observed),set(self.views));self.assertEqual(len(observed),592)
        self.assertEqual(result.record()['group_sizes'],[14,30,30]);self.assertFalse(result.record()['staging_performed'])

    def test_height_sort_decides_xy_but_never_reorders_original_depth_planes(self):
        for entry,box in tuple(self.boxes.items()):self.boxes[entry]=(box[0],box[1],box[2],40)
        self.keys=tuple(reversed(self.keys))
        first=self.planner().films[0]
        self.assertEqual([self.views[row[0]][0]for row in first.plan.placements],list(self.keys[:14]))
        # Frozen tie sorting remains lexical bare-case order, not caller order.
        xy={self.views[key][0]:x for key,x,y in first.plan.placements}
        self.assertLess(xy[min(self.keys[:14])],xy[max(self.keys[:14])])

    def test_complete_group_overcap_refuses_instead_of_repacking(self):
        self.boxes={key:(100,200,500,500)for key in self.views}
        old=self.pack;calls=[]
        def pack(*args,**kw):calls.append(kw);return old(*args,**kw)
        self.pack=pack
        with self.assertRaisesRegex(ValueError,'exceeds2Mi')as error:self.planner()
        self.assertEqual(len(calls),24)
        self.assertTrue(all(row['max_pixels']==8*2**20 for row in calls))
        raw=str(error.exception).split('; ',1)[1];detail=json.loads(raw)
        self.assertLessEqual(len(raw.encode()),16384)
        self.assertEqual(len(detail['films']),24)
        self.assertEqual(detail['over_limit'],detail['films'])
        self.assertFalse(detail['staging_performed'])
        self.assertEqual((detail['film_limit_pixels'],detail['frozen_packing_limit_pixels']),(2**21,8*2**20))

    def test_real_frozen_films_above1Mi_through2Mi_accept_without_repacking(self):
        self.boxes={key:(100,200,140,350)for key in self.views}
        old=self.pack;calls=[]
        def pack(*args,**kw):calls.append((dict(args[0]),dict(kw)));return old(*args,**kw)
        self.pack=pack;result=self.planner()
        self.assertEqual(len(calls),24)
        self.assertTrue(all(kwargs==dict(width=1536,max_pixels=8*2**20,max_entries=30)
                            for bare,kwargs in calls))
        for film in result.films:
            bare={case:self.boxes[case+'__face_'+str(film.facing)]for case in film.cases}
            original=old(bare,width=1536,max_pixels=8*2**20,max_entries=30)[0]
            self.assertGreater(film.plan.pixels,2**20)
            self.assertLessEqual(film.plan.pixels,2**21)
            self.assertEqual((film.plan.width,film.plan.height),(original.width,original.height))
            expected={key:(x,y)for key,x,y in original.placements}
            self.assertEqual(film.plan.placements,tuple((case+'__face_'+str(film.facing),*expected[case])for case in film.cases))
        self.assertEqual(result.record()['maximum_film_pixels'],2**21)

    def test_split_original_group_is_never_accepted(self):
        old=self.pack
        self.pack=lambda *a,**kw:old(*a,**kw)*2
        with self.assertRaisesRegex(ValueError,'group split'):self.planner()

    def test_roles_are_exact_before_any_planning(self):
        self.pack=lambda *a,**kw:self.fail('Planner called for refused role')
        for kw in (dict(full_source=False),dict(full_source=1),dict(mode='hybrid1x'),dict(max_contexts=32),
                   dict(max_contexts=True),dict(max_pixels=2**20)):
            with self.subTest(kw=kw),self.assertRaisesRegex(ValueError,'role required'):self.planner(**kw)

    def test_missing_duplicate_or_noninteger_view_metadata_refuses(self):
        bad=dict(self.views);bad.pop(next(iter(bad)))
        with self.assertRaisesRegex(ValueError,'592 matching'):subject.OriginalFacingGroupPlanner(self.keys,bad,self.boxes,self.pack,
            full_source=True,mode='pbr2x',max_contexts=30,max_pixels=2**21)
        first=next(iter(self.views));self.views[first]=(self.views[first][0],True)
        with self.assertRaisesRegex(ValueError,'case/facing'):self.planner()


if __name__=='__main__':unittest.main()
