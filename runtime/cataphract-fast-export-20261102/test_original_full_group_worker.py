"""Actual worker AST seams; native Scene/render/Job boundaries are not executed."""
import ast
import copy
import hashlib
from pathlib import Path
import sys
from types import SimpleNamespace as NS
import unittest

HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if(p/'.git').exists())
sys.path.insert(0,str(ROOT/'runtime/cataphract-fast-export-20261102'))
from execution_inputs import git_blob
BASELINE=git_blob(ROOT,'058b22c8e55dcf2c0c516ab8a29f942f5ff307eb',
    'runtime/cataphract-fast-export-20261102/actor_same_film_probe.py')
assert hashlib.sha256(BASELINE).hexdigest()=='b3739788e021967bb0794baa73b114f8509c89f388c5640bbb292f39ac397e28'
FULL30_PROFILE=git_blob(ROOT,'5dd0686199646580e4f1d7f73f124844d9f4fc7a',
    'runtime/cataphract-fast-export-20261102/actor_same_film_probe.py')
assert hashlib.sha256(FULL30_PROFILE).hexdigest()=='fdde202c074b9efba5bef848944f479b49b4c7c34fcbc8aff56769fc07697250'
ENTRY='shield_20__face_5'

def tree(raw=None):return ast.parse(raw if raw is not None else(HERE/'actor_same_film_probe.py').read_bytes())
def named(t,name):return next(n for n in t.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))and n.name==name)
def need(ok,message):
    if not ok:raise RuntimeError(message)
def constants(t):
    scope={}
    body=[n for n in t.body if isinstance(n,ast.Assign)and any(isinstance(v,ast.Name)and v.id in
        ('JOB','ENTRY','QUALIFICATION_SCOPE','SAME_FILM_SCOPE','OUTPUT_BUDGET')for target in n.targets for v in ast.walk(target))]
    exec(compile(ast.Module(body,type_ignores=[]),'actual fixed constants','exec'),scope)
    return scope
def fixture():
    keys=tuple('case'+str(i)for i in range(74));keys=keys[:65]+('shield_20',)+keys[66:]
    entries=tuple(k+'__face_5'for k in keys[44:])
    cap=NS(max_contexts=30,full_source=True,phase=0,render_keys=keys,tile_mats={},tile_geometry={},stats=lambda:{})
    plan=NS(width=1536,height=326,placements=tuple((e,4+i,4)for i,e in enumerate(entries)))
    return cap,plan,{e:(10,20,85,155)for e in entries},{e:100*i for i,e in enumerate(entries)}

class Tests(unittest.TestCase):
    def test_unrelated_engine_guard_and_cleanup_methods_unchanged(self):
        # Historical full30 profile inverse; later wait behavior has its own exact gate.
        old,new=tree(BASELINE),tree(FULL30_PROFILE);allowed={'run_film','authorize','save','witness_comparison','main','SameFilm'}
        def clean(t):
            rows=[]
            for n in t.body:
                if isinstance(n,(ast.FunctionDef,ast.ClassDef))and n.name in allowed:continue
                if isinstance(n,ast.Assign)and any(isinstance(v,ast.Name)and v.id in('JOB','QUALIFICATION_SCOPE','SAME_FILM_SCOPE')
                    for target in n.targets for v in ast.walk(target)):continue
                rows.append(ast.dump(n,include_attributes=False))
            return rows
        self.assertEqual(clean(old),clean(new))
        cls_old,cls_new=named(old,'SameFilm'),named(new,'SameFilm')
        for method in cls_old.body:
            if isinstance(method,ast.FunctionDef)and method.name not in('__init__','observe'):
                other=next(n for n in cls_new.body if isinstance(n,ast.FunctionDef)and n.name==method.name)
                self.assertEqual(ast.dump(method,include_attributes=False),ast.dump(other,include_attributes=False),method.name)
        main=copy.deepcopy(named(new,'main'));changed=0
        for n in ast.walk(main):
            if isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id=='create_capture':
                kw=next(k for k in n.keywords if k.arg=='max_contexts');self.assertEqual(kw.value.value,30)
                kw.value=ast.Constant(8);changed+=1
        self.assertEqual(changed,1)
        self.assertEqual(ast.dump(main,include_attributes=False),ast.dump(named(old,'main'),include_attributes=False))
        c=constants(new);self.assertEqual((c['JOB'],c['RESIDENT'],c['SECONDS']),(6*2**30,4*2**30,300.))
        self.assertEqual(c['OUTPUT_BUDGET'],96*2**20);self.assertEqual(c['LOG_BUDGET'],8*2**20)

    def test_actual_pre_stage_layout_and_default_dense_render_call(self):
        fn=named(tree(),'run_film');body=next(n for n in fn.body if isinstance(n,ast.Try)).body
        stage=next(i for i,n in enumerate(body)if isinstance(n,ast.Expr)and isinstance(n.value,ast.Call)
            and isinstance(n.value.func,ast.Attribute)and n.value.func.attr=='_stage_pool')
        cap,plan,boxes,offsets=fixture();record={'full_group_participation':True};events=[]
        class Replay:
            def __init__(self,c):self.cap=c
            def replay(self,*,full_group):events.append(full_group);return plan,boxes,offsets,record
        scope=constants(tree());scope.update(OriginalGroupLayout=Replay,cap=cap,report={},need=need)
        exec(compile(ast.Module(body[:stage],type_ignores=[]),'actual pre-stage control','exec'),scope)
        self.assertEqual(events,[True]);self.assertIs(scope['plan'],plan);self.assertIs(scope['boxes'],boxes)
        self.assertEqual(scope['group'],list(offsets));self.assertEqual(scope['report']['qualification_scope']['contexts'],30)
        call=next(n for n in ast.walk(fn)if isinstance(n,ast.Call)and isinstance(n.func,ast.Attribute)and n.func.attr=='_render_arm')
        captured=[];cap._render_arm=lambda *a,**kw:captured.append((a,kw));scope['control']=object()
        eval(compile(ast.Expression(call),'actual default dense arm','eval'),scope)
        args,kw=captured[0];self.assertIs(args[0],plan);self.assertIs(args[1],boxes)
        self.assertEqual(args[3],{e:i for i,e in enumerate(offsets)});self.assertEqual(set(kw),{'field_observer'})
        # Existing context_clip_end for <=32 is3400; no optional8-only diagnostic path is entered.
        view=ast.parse((ROOT/'runtime/cataphract-fast-export-20261102/view_batch.py').read_bytes())
        clip=named(view,'context_clip_end');s={'_integer':lambda v,label:v,'MAX_LINKED_CONTEXTS':63,'DEFAULT_CONTEXTS':32}
        import math
        s['math']=math;exec(compile(ast.Module([clip],type_ignores=[]),'existing clip','exec'),s)
        self.assertEqual(s['context_clip_end'](30,400.),3400.)

    def test_wrong_order_extent_and_replay_failure_refuse_before_stage(self):
        body=next(n for n in named(tree(),'run_film').body if isinstance(n,ast.Try)).body
        stage=next(i for i,n in enumerate(body)if isinstance(n,ast.Expr)and isinstance(n.value,ast.Call)
            and isinstance(n.value.func,ast.Attribute)and n.value.func.attr=='_stage_pool')
        for fault in('order','extent','offset','budget'):
            cap,plan,boxes,offsets=fixture();events=[]
            if fault=='order':plan.placements=tuple(reversed(plan.placements))
            if fault=='extent':plan.height=327
            if fault=='offset':offsets[ENTRY]=200
            class Replay:
                def __init__(self,c):pass
                def replay(self,*,full_group):
                    if fault=='budget':raise RuntimeError('96MiB refusal')
                    return plan,boxes,offsets,{}
            cap._stage_pool=lambda *a:events.append('stage');scope=constants(tree())
            scope.update(OriginalGroupLayout=Replay,cap=cap,report={},need=need)
            with self.subTest(fault=fault),self.assertRaises(RuntimeError):
                exec(compile(ast.Module(body[:stage+1],type_ignores=[]),'actual before stage','exec'),scope)
            self.assertEqual(events,[])

    def test_old_eight_constructor_refuses_thirty_new_exact_thirty_only(self):
        cap,plan,boxes,_=fixture()
        def make(t,c=cap,p=plan):
            scope=dict(Path=Path,need=need,ENTRY=ENTRY,OUTPUT_BUDGET=96*2**20)
            exec(compile(ast.Module([named(t,'SameFilm')],type_ignores=[]),'actual SameFilm class','exec'),scope)
            return scope['SameFilm'](c,object(),HERE,p,boxes,**{k:None for k in('witness','stock','manager','guard','check','encode','quantize')})
        with self.assertRaisesRegex(RuntimeError,'bounded target film'):make(tree(BASELINE))
        self.assertTrue(make(tree()).full_group)
        for fault in('count','phase','contexts','width'):
            c,p,b,_=fixture()
            if fault=='count':p.placements=p.placements[:-1]
            if fault=='phase':c.phase=False
            if fault=='contexts':c.max_contexts=32
            if fault=='width':p.width=1535
            with self.subTest(fault=fault),self.assertRaises(RuntimeError):make(tree(),c,p)
        old_cap=NS();small=NS(width=16,height=16,placements=((ENTRY,4,4),))
        self.assertFalse(make(tree(),old_cap,small).full_group)

    def test_actual_scope_guards_reject_bool_and_unapproved_group(self):
        fn=named(tree(),'authorize');start=next(i for i,n in enumerate(fn.body)if isinstance(n,ast.Assign)
            and any(isinstance(t,ast.Name)and t.id=='scope'for t in n.targets))
        body=fn.body[start:start+4];c=constants(tree())
        for fault in(None,'contexts_bool','phase_bool','width','labels','missing'):
            hold={'qualificationScope':copy.deepcopy(c['QUALIFICATION_SCOPE']),'sameFilmScope':copy.deepcopy(c['SAME_FILM_SCOPE'])}
            if fault=='contexts_bool':hold['qualificationScope']['contexts']=True
            if fault=='phase_bool':hold['sameFilmScope']['phase']=False
            if fault=='width':hold['qualificationScope']['width']=1024
            if fault=='labels':hold['sameFilmScope']['labels']=['A','B','A']
            if fault=='missing':del hold['sameFilmScope']
            scope=dict(c,hold=hold,need=need)
            if fault is None:exec(compile(ast.Module(body,type_ignores=[]),'actual scope guards','exec'),scope)
            else:
                with self.subTest(fault=fault),self.assertRaises(RuntimeError):
                    exec(compile(ast.Module(body,type_ignores=[]),'actual scope guards','exec'),scope)

if __name__=='__main__':unittest.main()
