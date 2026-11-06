"""Replay integration AST; renderer, capture construction and native jobs are fake."""
import ast
import copy
import hashlib
from pathlib import Path
import sys
from types import SimpleNamespace as NS
import unittest

HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'.git').exists())
sys.path.insert(0,str(ROOT/'runtime/cataphract-fast-export-20261102'))
from execution_inputs import git_blob
BASELINE=git_blob(ROOT,'a325c790fae80fa66e372e50464fdbcf5ce97118',
                  'runtime/cataphract-fast-export-20261102/actor_same_film_probe.py')
assert hashlib.sha256(BASELINE).hexdigest()=='90503266fd0c6cb3d94cb9832e80f846bd204071ccb3679da7417e419c9529d1'
PROFILE=git_blob(ROOT,'058b22c8e55dcf2c0c516ab8a29f942f5ff307eb',
                'runtime/cataphract-fast-export-20261102/actor_same_film_probe.py')
assert hashlib.sha256(PROFILE).hexdigest()=='b3739788e021967bb0794baa73b114f8509c89f388c5640bbb292f39ac397e28'


def tree():return ast.parse(PROFILE)
def named(module,name):return next(n for n in module.body if isinstance(n,ast.FunctionDef)and n.name==name)


class Tests(unittest.TestCase):
    def test_only_runfilm_and_explicit_executed_helper_pin_change(self):
        old,new=ast.parse(BASELINE),tree()
        names=lambda t:[ast.dump(n,include_attributes=False)for n in t.body
            if not isinstance(n,ast.FunctionDef)or n.name not in('main','run_film')]
        self.assertEqual(names(old),names(new))
        main=copy.deepcopy(named(new,'main'));removed=0
        for node in ast.walk(main):
            if isinstance(node,ast.Tuple):
                before=len(node.elts);node.elts=[x for x in node.elts if not isinstance(x,ast.Constant)or x.value!='original_group_layout.py']
                removed+=before-len(node.elts)
        self.assertEqual(removed,1);self.assertEqual(ast.dump(main,include_attributes=False),ast.dump(named(old,'main'),include_attributes=False))

    def test_actual_replay_statements_run_before_stage_and_bind_returned_plan_boxes(self):
        fn=named(tree(),'run_film');body=next(n for n in fn.body if isinstance(n,ast.Try)).body
        replay=body[0];self.assertIsInstance(replay,ast.Assign)
        stage=next(i for i,n in enumerate(body)if isinstance(n,ast.Expr)and isinstance(n.value,ast.Call)
                   and isinstance(n.value.func,ast.Attribute)and n.value.func.attr=='_stage_pool')
        self.assertGreater(stage,0)
        plan,boxes=object(),object();offsets={'shield_20__face_5':2100};record={'historical_xy_independently_recorded':False}
        plan=NS(width=1536,height=320,placements=(('shield_20__face_5',1000,170),))
        events=[]
        class Replay:
            def __init__(self,cap):events.append('pure-layout')
            def replay(self):return plan,boxes,offsets,record
        def need(value,message):
            if not value:raise RuntimeError(message)
        scope=dict(OriginalGroupLayout=Replay,cap=object(),diagnostic_offsets=offsets,need=need,
            report=dict(offset_diagnostic={},film_topology={}),index=20,plans=[None]*75)
        exec(compile(ast.Module(body[:stage],type_ignores=[]),'actual before-stage replay','exec'),scope)
        self.assertEqual(events,['pure-layout']);self.assertIs(scope['plan'],plan);self.assertIs(scope['boxes'],boxes)
        self.assertIs(scope['report']['original_layout_replay'],record)
        self.assertFalse(scope['report']['offset_diagnostic']['current_xy_and_film_unchanged'])
        self.assertFalse(scope['report']['offset_diagnostic']['original_raster_reproduced'])
        self.assertEqual(scope['report']['film_topology']['placements'],[['shield_20__face_5',1000,170]])
        call=next(n for n in ast.walk(fn)if isinstance(n,ast.Call)and isinstance(n.func,ast.Attribute)and n.func.attr=='_render_arm')
        captured=[];scope.update(cap=NS(_render_arm=lambda *a,**k:captured.append((a,k))),group=['shield_20__face_5'],control=object())
        eval(compile(ast.Expression(call),'actual same arm forwarding','eval'),scope)
        args,kwargs=captured[0];self.assertIs(args[0],plan);self.assertIs(args[1],boxes)
        self.assertIs(kwargs['diagnostic_offsets'],offsets);self.assertEqual(kwargs['diagnostic_clip_end'],3400)

    def test_replay_budget_failure_cannot_reach_native_stage(self):
        fn=named(tree(),'run_film');body=next(n for n in fn.body if isinstance(n,ast.Try)).body
        class Replay:
            def __init__(self,cap):pass
            def replay(self):raise RuntimeError('bounded replay refusal')
        events=[];scope=dict(OriginalGroupLayout=Replay,cap=NS(_stage_pool=lambda *a:events.append('stage')))
        with self.assertRaisesRegex(RuntimeError,'bounded replay refusal'):
            exec(compile(ast.Module([body[0]],type_ignores=[]),'actual first replay call','exec'),scope)
        self.assertEqual(events,[])


if __name__=='__main__':unittest.main()
