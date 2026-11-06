"""Fixed worker AST/pure compatibility; all native/import/packing boundaries fake."""
import ast
import copy
import hashlib
import importlib.util
from pathlib import Path
import sys
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'.git').exists())
sys.path.insert(0,str(ROOT/'runtime/cataphract-fast-export-20261102'))
from execution_inputs import git_blob
BASELINE_REF='6abce3288fbec8f7ffde09a497168f642e3180e7'
BASELINE_RAW=git_blob(ROOT,BASELINE_REF,'runtime/cataphract-fast-export-20261102/actor_same_film_probe.py')
BASELINE_SHA='34e954c67e9371c1015f91cc68d210dfdcbb699a77c9c0078fdbe43174e69763'
assert hashlib.sha256(BASELINE_RAW).hexdigest()==BASELINE_SHA
PROFILE_RAW=git_blob(ROOT,'a325c790fae80fa66e372e50464fdbcf5ce97118',
                     'runtime/cataphract-fast-export-20261102/actor_same_film_probe.py')
PROFILE_SHA='90503266fd0c6cb3d94cb9832e80f846bd204071ccb3679da7417e419c9529d1'
assert hashlib.sha256(PROFILE_RAW).hexdigest()==PROFILE_SHA
ENTRIES=('shield_19_black__face_5','shield_19_yellow__face_5','shield_20__face_5',
         'shield_20_black__face_5','shield_20_yellow__face_5','shield_21__face_5',
         'shield_21_black__face_5','shield_21_yellow__face_5')


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    if path.name=='actor_same_film_probe.py':exec(compile(PROFILE_RAW,str(path),'exec'),module.__dict__)
    else:spec.loader.exec_module(module)
    return module


def function(path):
    raw=BASELINE_RAW if path.name=='BASELINE_FAMILY_34e954c6.py' else PROFILE_RAW
    return next(n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef)and n.name=='run_film')


def prefix(path,scope):
    node=copy.deepcopy(function(path));body=[]
    for n in node.body:
        if isinstance(n,ast.Assign)and any(isinstance(x,ast.Name)and x.id=='control'for x in n.targets):break
        if not isinstance(n,(ast.Import,ast.ImportFrom)):body.append(n)
    node.body=body
    exec(compile(ast.Module([node],type_ignores=[]),str(path),'exec'),scope)
    return scope['run_film']


class Tests(unittest.TestCase):
    def fixture(self):
        report={};plan=NS(width=1024,height=163,placements=tuple((e,4+93*i,4)for i,e in enumerate(ENTRIES)))
        dummy=[NS(placements=((f'other_{i}',4,4),))for i in range(74)];plans=dummy[:20]+[plan]+dummy[20:]
        cap=NS(phase=0,max_contexts=8,tile_width=1024,max_pixels=1024**2,entry_views=dict.fromkeys(ENTRIES),
               restore_single=lambda:None,_boxes=lambda entries:{e:(297,307,85,155)for e in ENTRIES},
               stats=lambda:{'unchanged':True},tile_mats={},tile_geometry={})
        def need(value,message):
            if not value:raise RuntimeError(message)
        scope=dict(ENTRY='shield_20__face_5',need=need,PixelScale=lambda cap:NS(set=lambda scale:None),
                   plan_batches=lambda *a,**kw:plans)
        return cap,plan,plans,report,scope

    def invoke_prefix(self,path,cap,report,scope):
        return prefix(path,scope)(cap,None,None,None,HERE,check=None,guard=None,stage=None,gpu_check=None,report=report)

    def test_immutable_family_base_and_all_non_runfilm_nodes_unchanged(self):
        old=HERE/'BASELINE_FAMILY_34e954c6.py';current=HERE/'actor_same_film_probe.py'
        self.assertEqual(hashlib.sha256(BASELINE_RAW).hexdigest(),BASELINE_SHA)
        clean=lambda path:[ast.dump(n,include_attributes=False)for n in ast.parse(BASELINE_RAW if path==old else PROFILE_RAW).body
            if not isinstance(n,ast.FunctionDef)or n.name!='run_film']
        self.assertEqual(clean(old),clean(current)) # main/ACK/family getters/cleanup/source guards/CLI exact.

    def test_actual_prefix_seals_plan_and_reports_only_offsets_current_xy(self):
        cap,plan,plans,report,scope=self.fixture();self.invoke_prefix(HERE/'actor_same_film_probe.py',cap,report,scope)
        row=report['offset_diagnostic']
        self.assertEqual(row['offsets'],{e:1900+100*i for i,e in enumerate(ENTRIES)})
        self.assertEqual(row['clip_end'],3400);self.assertTrue(row['current_xy_and_film_unchanged'])
        self.assertFalse(row['original_raster_reproduced']);self.assertEqual((row['baseline_target_offset'],row['diagnostic_target_offset']),(200,2100))
        self.assertEqual(report['film_topology']['placements'],[list(r)for r in plan.placements])
        for fault in('phase','width','height','position','keys','index'):
            cap,plan,plans,report,scope=self.fixture()
            if fault=='phase':cap.phase=1
            if fault=='width':plan.width=1536
            if fault=='height':plan.height=164
            if fault=='position':plan.placements=plan.placements[:-1]+((ENTRIES[-1],654,4),)
            if fault=='keys':plan.placements=plan.placements[:-1]+(('foreign',655,4),)
            if fault=='index':plans[19],plans[20]=plans[20],plans[19]
            with self.subTest(fault=fault):
                # Preserved actual family prefix lacked this diagnostic-specific restriction.
                self.invoke_prefix(HERE/'BASELINE_FAMILY_34e954c6.py',cap,{},dict(scope))
                with self.assertRaisesRegex(RuntimeError,'Offset-only control'):
                    self.invoke_prefix(HERE/'actor_same_film_probe.py',cap,report,scope)

    def test_actual_renderarm_call_forwards_exact_map_clip_and_same_original_arguments(self):
        cap,plan,plans,report,scope=self.fixture();self.invoke_prefix(HERE/'actor_same_film_probe.py',cap,report,scope)
        calls=[];cap._render_arm=lambda *a,**k:calls.append((a,k));observer=object();boxes={};group=list(ENTRIES)
        node=next(n for n in ast.walk(function(HERE/'actor_same_film_probe.py'))if isinstance(n,ast.Call)
                  and isinstance(n.func,ast.Attribute)and n.func.attr=='_render_arm')
        eval(compile(ast.Expression(node),'actual worker forwarding','eval'),dict(cap=cap,plan=plan,boxes=boxes,
            group=group,control=observer,diagnostic_offsets=report['offset_diagnostic']['offsets']))
        args,kwargs=calls[0];self.assertIs(args[0],plan);self.assertIs(args[1],boxes)
        self.assertEqual(args[2:3],('pbr2x',));self.assertEqual(args[3],{e:i for i,e in enumerate(ENTRIES)})
        self.assertIs(kwargs['field_observer'],observer);self.assertEqual(kwargs['diagnostic_clip_end'],3400)
        self.assertEqual(kwargs['diagnostic_offsets'],report['offset_diagnostic']['offsets'])

    def test_existing_three_job_observer_compatibility_runs_actual_candidate(self):
        candidate=load(HERE/'actor_same_film_probe.py','offset_worker_compatibility')
        legacy=load(ROOT/'runtime/cataphract-fast-export-20261102/test_actor_same_film_probe.py','existing_three_job_control')
        with patch.object(legacy,'probe',candidate),patch.object(legacy,'HERE',HERE):
            result=unittest.TestResult();unittest.TestSuite([legacy.Control('test_three_jobs_one_stage_raw_pass_and_encoded_comparisons')]).run(result)
        self.assertEqual(result.errors,[]);self.assertEqual(result.failures,[]);self.assertEqual(result.testsRun,1)


if __name__=='__main__':unittest.main()
