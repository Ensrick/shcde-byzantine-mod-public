"""Real GPU predicate and bounded worker loop; GPU/process/time edges are fakes."""
import ast
from contextlib import contextmanager
from copy import deepcopy
import ctypes
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if(p/'runtime/cataphract-fast-export-20261102/catalogue_slice_probe.py').is_file())
FAST=ROOT/'runtime/cataphract-fast-export-20261102';sys.path.insert(0,str(FAST))
from execution_inputs import git_blob
BASELINE='--baseline'in sys.argv
if BASELINE:sys.argv.remove('--baseline')
def load(name):
    path=(FAST if BASELINE else HERE)/(name+'.py')
    spec=importlib.util.spec_from_file_location('gpuwait_'+name,path)
    value=importlib.util.module_from_spec(spec);sys.modules[spec.name]=value;spec.loader.exec_module(value);return value
gpu=load('catalogue_slice_probe');worker=load('actor_same_film_probe')
OLD_WORKER=git_blob(ROOT,'5dd0686199646580e4f1d7f73f124844d9f4fc7a','runtime/cataphract-fast-export-20261102/actor_same_film_probe.py')
assert hashlib.sha256(OLD_WORKER).hexdigest()=='fdde202c074b9efba5bef848944f479b49b4c7c34fcbc8aff56769fc07697250'

class Clock:
    def __init__(self):self.now=100.;self.checks=[];self.sleeps=[];self.calls=[];self.cancel=None
    def clock(self):return self.now
    def sleep(self,seconds):self.sleeps.append(seconds);self.now+=seconds
    def check(self,where):
        self.checks.append((self.now,where))
        if self.cancel is not None:self.cancel(self,where)

class Tests(unittest.TestCase):
    def setUp(self):
        parent=ROOT/'_work/cataphract-fast-export-20261102/gpu_entry_wait_tests';parent.mkdir(parents=True,exist_ok=True)
        temporary=TemporaryDirectory(dir=parent);self.addCleanup(temporary.cleanup)
        self.exe=Path(temporary.name)/'never_executed.exe';self.exe.write_bytes(b'explicit fake System32 executable')
    @contextmanager
    def replies(self,values):
        replies=iter(values)
        def run(*args,**kwargs):
            value=next(replies)
            if isinstance(value,BaseException):raise value
            return NS(returncode=value.get('code',0),stdout=value.get('stdout',gpu.GPU_NAME+', 12288, '+str(value.get('free',10069))+', '+str(value.get('util',0))+'\n'),stderr=value.get('stderr',''))
        with patch.object(gpu,'SMI_PATH',self.exe),patch.object(gpu.subprocess,'run',side_effect=run)as query:yield query
    def waited(self,values,clock=None):
        clock=Clock()if clock is None else clock;report={}
        with self.replies(values),patch.dict(sys.modules,{'catalogue_slice_probe':gpu}):
            def query(**kwargs):clock.calls.append((clock.now,kwargs));return gpu.gpu_entry_check(**kwargs)
            result=worker.wait_gpu_entry(clock.check,query,report,clock=clock.clock,sleep=clock.sleep)
        return result,report,clock

    def test_legacy_zero_pass_keeps_thresholds_one_query_and_three_second_default(self):
        with self.replies([dict(util=0)])as run:result=gpu.gpu_entry_check()
        self.assertEqual((result['queries'],result['freeMiB'],result['utilizationPercent']),(1,10069,0))
        self.assertEqual(run.call_args.kwargs['timeout'],3)
        with self.replies([dict(util=15,free=8192)]):gpu.gpu_entry_check()

    def test_actual_predicate_sixteen_failure_preserves_raw_sample_and_specific_reason(self):
        with self.replies([dict(util=16)]),self.assertRaises(RuntimeError)as failure:gpu.gpu_entry_check()
        error=failure.exception
        self.assertIsNotNone(getattr(error,'sample',None),'Baseline discarded rejected GPU sample')
        self.assertEqual((error.sample['utilizationPercent'],error.sample['freeMiB']),(16,10069))
        self.assertTrue(error.recoverable);self.assertEqual(error.reason,'GPU-busy')
        self.assertIn('16',error.sample['query']['stdout']);self.assertLess(len(json.dumps(error.diagnostic)),16384)

    def test_initial_pass_is_fast_and_sixteen_six_six_requires_two_fresh_passes(self):
        result,report,clock=self.waited([dict(util=0)])
        self.assertEqual((len(clock.calls),clock.now,len(clock.sleeps)),(1,100.,0))
        result,report,clock=self.waited([dict(util=16),dict(util=6),dict(util=6)])
        self.assertEqual([sample['sample']['utilizationPercent']for sample in report['samples']],[16,6,6])
        self.assertEqual([now for now,kwargs in clock.calls],[100.,101.,102.])
        self.assertTrue(all(0<kwargs['timeout']<=1 for now,kwargs in clock.calls))
        self.assertEqual((report['state'],report['consecutive_passes']),("admitted",2))
        self.assertTrue(all(seconds<=.25 for seconds in clock.sleeps))

    def test_persistent_busy_exhausts_twenty_seconds_and_classifies_only_zero_job_clean_defer(self):
        clock=Clock();report={}
        with self.replies([dict(util=16)]*20),patch.dict(sys.modules,{'catalogue_slice_probe':gpu}):
            def query(**kwargs):clock.calls.append((clock.now,kwargs));return gpu.gpu_entry_check(**kwargs)
            with self.assertRaises(gpu.GpuEntryDeferred)as caught:
                worker.wait_gpu_entry(clock.check,query,report,clock=clock.clock,sleep=clock.sleep)
            error=caught.exception;self.assertTrue(error.wait_exhausted)
            self.assertEqual((clock.now,len(clock.calls),report['state']),(120.,20,'deferred'))
            result=dict(control=dict(actual_bpy_jobs=0))
            self.assertTrue(worker.record_gpu_entry_deferral(error,result))
            self.assertEqual((result['actual_bpy_jobs'],result['actual_render_calls']),(0,0))
            self.assertFalse(worker.record_gpu_entry_deferral(error,dict(control=dict(actual_bpy_jobs=1))))
            self.assertFalse(worker.record_gpu_entry_deferral(error,{}))
        self.assertTrue(all(seconds<=.25 for seconds in clock.sleeps))
        self.assertLess(len(json.dumps(report)),65536)

    def test_pass_streak_resets_and_low_headroom_recovers_under_same_predicate(self):
        result,report,clock=self.waited([dict(util=16),dict(util=6),dict(util=16),dict(util=6),dict(util=6)])
        self.assertEqual((len(clock.calls),clock.now,report['consecutive_passes']),(5,104.,2))
        result,report,clock=self.waited([dict(free=8191),dict(free=8192),dict(free=8192)])
        self.assertEqual(report['samples'][0]['reason'],'insufficient-VRAM-headroom')

    def test_wrong_name_malformed_failed_timeout_and_executable_change_are_fatal_without_retry(self):
        cases=[dict(stdout='Other GPU, 12288, 10000, 0\n'),dict(stdout='malformed'),dict(stdout=gpu.GPU_NAME+',bad,10000,0'),
            dict(util=101),dict(free=13000),dict(code=1),dict(stdout='x'*4097),subprocess.TimeoutExpired('fake',1)]
        for value in cases:
            clock=Clock();report={}
            with self.subTest(value=value),self.replies([value])as queries,patch.dict(sys.modules,{'catalogue_slice_probe':gpu}):
                with self.assertRaises(gpu.GpuEntryDeferred)as caught:
                    worker.wait_gpu_entry(clock.check,gpu.gpu_entry_check,report,clock=clock.clock,sleep=clock.sleep)
                self.assertFalse(caught.exception.recoverable);self.assertEqual(queries.call_count,1);self.assertEqual(clock.sleeps,[])
        def changed(*args,**kwargs):
            self.exe.write_bytes(b'changed executable')
            return NS(returncode=0,stdout=gpu.GPU_NAME+',12288,10000,16',stderr='')
        with patch.object(gpu,'SMI_PATH',self.exe),patch.object(gpu.subprocess,'run',side_effect=changed),self.assertRaises(gpu.GpuEntryDeferred)as caught:gpu.gpu_entry_check()
        self.assertEqual(caught.exception.reason,'GPU-query-executable-changed');self.assertFalse(caught.exception.recoverable)

    def test_stop_ram_gate_and_permit_cancellation_propagate_before_another_query(self):
        for reason in('STOP','RAM pause','permit changed','overall deadline'):
            clock=Clock();report={}
            def cancel(owner,where):
                if owner.now>100.:raise RuntimeError(reason)
            clock.cancel=cancel
            with self.subTest(reason=reason),self.replies([dict(util=16)])as query,patch.dict(sys.modules,{'catalogue_slice_probe':gpu}),self.assertRaisesRegex(RuntimeError,reason):
                worker.wait_gpu_entry(clock.check,gpu.gpu_entry_check,report,clock=clock.clock,sleep=clock.sleep)
            self.assertEqual(query.call_count,1);self.assertLessEqual(clock.now,100.25)

    def test_late_valid_query_cannot_admit_and_timeout_is_clipped_to_remaining(self):
        clock=Clock();report={};calls=[]
        with self.replies([dict(util=0)]),patch.dict(sys.modules,{'catalogue_slice_probe':gpu}):
            def late(**kwargs):calls.append(kwargs);value=gpu.gpu_entry_check(**kwargs);clock.now+=21;return value
            with self.assertRaises(gpu.GpuEntryDeferred)as caught:worker.wait_gpu_entry(clock.check,late,report,clock=clock.clock,sleep=clock.sleep)
            self.assertTrue(caught.exception.wait_exhausted);self.assertEqual(report['state'],'deferred')
            self.assertEqual(calls[0]['timeout'],1.)

    def test_exact_typed_policy_and_non_gpu_errors_do_not_import_new_helpers(self):
        worker.validate_gpu_entry_wait_policy(dict(gpuEntryWait=deepcopy(worker.GPU_ENTRY_WAIT_POLICY)))
        for value in(None,{},dict(worker.GPU_ENTRY_WAIT_POLICY,maximumWaitSeconds=20.),dict(worker.GPU_ENTRY_WAIT_POLICY,maximumUtilizationPercent=16)):
            with self.subTest(value=value),self.assertRaises(RuntimeError):worker.validate_gpu_entry_wait_policy(dict(gpuEntryWait=value))
        before=dict(sys.modules);self.assertFalse(worker.record_gpu_entry_deferral(RuntimeError('STOP'),{}))
        self.assertEqual(set(sys.modules),set(before))

    def test_current_worker_unrelated_art_render_and_cleanup_ast_matches_pinned_fdde_main_inverse(self):
        old,new=ast.parse(OLD_WORKER),ast.parse((HERE/'actor_same_film_probe.py').read_bytes())
        def named(tree,name):return next(n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))and n.name==name)
        changed={'authorize','run_film','main'};added={'validate_gpu_entry_wait_policy','wait_gpu_entry','record_gpu_entry_deferral'}
        for node in old.body:
            if isinstance(node,(ast.FunctionDef,ast.ClassDef))and node.name not in changed:
                self.assertEqual(ast.dump(node,include_attributes=False),ast.dump(named(new,node.name),include_attributes=False),node.name)
        self.assertEqual({n.name for n in new.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}-
                         {n.name for n in old.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))},added)
        expected=deepcopy(named(old,'main'))
        # Exact six intentional main edits; every other original statement is compared.
        position=next(i for i,n in enumerate(expected.body)if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='yielded'for t in n.targets))
        expected.body.insert(position+1,ast.parse('gpu_deferred=False').body[0])
        outer=next(n for n in expected.body if isinstance(n,ast.Try)and any(isinstance(v,ast.ExceptHandler)and v.name=='error'for v in n.handlers))
        handler=next(h for h in outer.handlers if h.name=='error')
        original_tail=handler.body[2:]
        handler.body=handler.body[:2]+ast.parse('gpu_deferred=record_gpu_entry_deferral(error,result)').body+[
            ast.If(test=ast.UnaryOp(op=ast.Not(),operand=ast.Name(id='gpu_deferred',ctx=ast.Load())),body=original_tail,orelse=[])]
        update=next(n for n in ast.walk(expected)if isinstance(n,ast.Call)and isinstance(n.func,ast.Attribute)and n.func.attr=='update'
                    and any(k.arg=='yielded_for_memory'for k in n.keywords))
        index=next(i for i,k in enumerate(update.keywords)if k.arg=='phase_credit')
        update.keywords.insert(index,ast.keyword(arg='gpu_deferred',value=ast.Name(id='gpu_deferred',ctx=ast.Load())))
        tail=expected.body[-1];self.assertIsInstance(tail,ast.Expr)
        tail.value.args[0]=ast.parse("result['complete']or yielded and not result['cleanup_errors']or gpu_deferred and not result['errors']and not result['cleanup_errors']",mode='eval').body
        self.assertEqual(ast.dump(expected,include_attributes=False),ast.dump(named(new,'main'),include_attributes=False))

if __name__=='__main__':
    k=ctypes.WinDLL('kernel32');k.GetCurrentProcess.restype=ctypes.c_void_p;k.SetProcessAffinityMask.argtypes=[ctypes.c_void_p,ctypes.c_size_t];k.SetPriorityClass.argtypes=[ctypes.c_void_p,ctypes.c_uint]
    h=k.GetCurrentProcess();assert k.SetProcessAffinityMask(h,1);assert k.SetPriorityClass(h,0x4000)
    paths=[HERE/n for n in('catalogue_slice_probe.py','actor_same_film_probe.py','test_gpu_entry_wait.py','test_actor_same_film_probe.py','test_original_full_group_worker.py')]
    paths += [FAST/n for n in('catalogue_slice_probe.py','actor_same_film_probe.py')]
    def pins():return {str(p):hashlib.sha256(p.read_bytes()).hexdigest()for p in paths}
    before=pins();began=time.perf_counter();label='BASELINE_RED'if BASELINE else'FOCUSED_GREEN'
    suite=unittest.TestSuite(Tests(n)for n in('test_legacy_zero_pass_keeps_thresholds_one_query_and_three_second_default','test_actual_predicate_sixteen_failure_preserves_raw_sample_and_specific_reason'))if BASELINE else unittest.defaultTestLoader.loadTestsFromTestCase(Tests)
    with(HERE/(label+'.log')).open('w',encoding='utf8')as log:r=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
    after=pins();body=dict(successful=r.wasSuccessful()and before==after,tests=r.testsRun,failures=len(r.failures),errors=len(r.errors),seconds=time.perf_counter()-began,source_before=before,source_after=after,cpu=1,priority='BelowNormal',actual_GPU_queries=0,native_job_or_worker_launches=0,scope='Actual GPU entry predicate/wait/classification/AST; nvidia-smi reply and clock/sleep/cooperative control edges are explicit fakes')
    (HERE/(label+'.json')).write_text(json.dumps(body,indent=2)+'\n');print(json.dumps({k:v for k,v in body.items()if k not in('source_before','source_after')}));sys.exit(not body['successful'])
