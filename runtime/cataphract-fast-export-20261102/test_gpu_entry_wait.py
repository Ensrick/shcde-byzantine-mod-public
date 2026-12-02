"""Real GPU predicate and bounded worker loop; GPU/process/time edges are fakes."""
import ast
from contextlib import contextmanager
from copy import deepcopy
import ctypes
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=(Path(os.environ['CAT_GPU_WAIT_SOURCE_ROOT']) if 'CAT_GPU_WAIT_SOURCE_ROOT' in os.environ else
      next(p for p in HERE.parents if(p/'runtime/cataphract-fast-export-20261102/catalogue_slice_probe.py').is_file()))
FAST=ROOT/'runtime/cataphract-fast-export-20261102';sys.path.insert(0,str(FAST))
from execution_inputs import git_blob
IDLE_BASELINE='--idle-baseline'in sys.argv
if IDLE_BASELINE:sys.argv.remove('--idle-baseline')
BASELINE=IDLE_BASELINE or '--baseline'in sys.argv
if '--baseline'in sys.argv:sys.argv.remove('--baseline')

# Explicit private fixture dependency; do not rely on sys.path precedence after
# importing a worker, because its production startup prepends canonical FAST.
PROFILE_SOURCE_PIN=None
if 'ORDINARY_PROFILES_ROOT' in os.environ:
    _profile_path=(Path(os.environ['ORDINARY_PROFILES_ROOT'])/'ordinary_profiles.py').resolve()
    _profile_size=21316
    _profile_sha='73464b9217eb81f3c0c99798c24b886a1efa8933b6b25cb991186d89a626647c'
    with _profile_path.open('rb') as _stream:_profile_raw=_stream.read(_profile_size+1)
    if len(_profile_raw)!=_profile_size or hashlib.sha256(_profile_raw).hexdigest()!=_profile_sha:
        raise RuntimeError('Exact private ordinary profile fixture bytes required')
    _profile_spec=importlib.util.spec_from_file_location('ordinary_profiles',_profile_path)
    _profile_module=importlib.util.module_from_spec(_profile_spec)
    sys.modules['ordinary_profiles']=_profile_module
    exec(compile(_profile_raw,str(_profile_path),'exec'),_profile_module.__dict__)
    PROFILE_SOURCE_PIN=dict(path=str(_profile_path),bytes=_profile_size,sha256=_profile_sha)

WORKER_PATH=(FAST/'actor_same_film_probe.py' if BASELINE else
             Path(os.environ.get('CAT_GPU_WAIT_ACTOR_PATH',str(HERE/'actor_same_film_probe.py'))).resolve())

def load(name):
    local=HERE/(name+'.py')
    path=WORKER_PATH if name=='actor_same_film_probe' else (FAST if BASELINE or not local.is_file() else HERE)/(name+'.py')
    spec=importlib.util.spec_from_file_location('gpuwait_'+name,path)
    value=importlib.util.module_from_spec(spec);sys.modules[spec.name]=value;spec.loader.exec_module(value);return value
gpu=load('catalogue_slice_probe');worker=load('actor_same_film_probe')
if PROFILE_SOURCE_PIN is not None:
    assert sys.modules.get('ordinary_profiles') is _profile_module
    assert Path(_profile_module.__file__).resolve()==_profile_path
# Explicit private source fixture links; production resolves its own repository.
worker.ROOT,worker.FAST=ROOT,FAST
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
        parent=Path(os.environ.get('CAT_GPU_WAIT_TEMP_ROOT',str(ROOT/'_work/cataphract-fast-export-20261102/gpu_entry_wait_tests')));parent.mkdir(parents=True,exist_ok=True)
        temporary=TemporaryDirectory(dir=parent);self.addCleanup(temporary.cleanup)
        self.root=Path(temporary.name)
        self.exe=self.root/'never_executed.exe';self.exe.write_bytes(b'explicit fake System32 executable')
    @contextmanager
    def replies(self,values):
        replies=iter(values)
        def run(*args,**kwargs):
            value=next(replies)
            if isinstance(value,BaseException):raise value
            return NS(returncode=value.get('code',0),stdout=value.get('stdout',gpu.GPU_NAME+', 12288, '+str(value.get('free',10069))+', '+str(value.get('util',0))+'\n'),stderr=value.get('stderr',''))
        with patch.object(gpu,'SMI_PATH',self.exe),patch.object(gpu.subprocess,'run',side_effect=run)as query:yield query
    def waited(self,values,clock=None,*,idle_proof=None):
        clock=Clock()if clock is None else clock;report={}
        with self.replies(values),patch.dict(sys.modules,{'catalogue_slice_probe':gpu}):
            def query(**kwargs):clock.calls.append((clock.now,kwargs));return gpu.gpu_entry_check(**kwargs)
            result=worker.wait_gpu_entry(clock.check,query,report,clock=clock.clock,sleep=clock.sleep,**({} if idle_proof is None else dict(idle_proof=idle_proof)))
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

    def test_unrelated_art_control_and_cleanup_bodies_stay_unchanged(self):
        # This finite diagnostic must preserve the actual rendering and cleanup
        # controls. Main's authority wiring is tested behaviorally below rather
        # than freezing legitimate helper names or an entire historical AST.
        old,new=ast.parse(OLD_WORKER),ast.parse(WORKER_PATH.read_bytes())
        def named(tree,name):return next(n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))and n.name==name)
        for name in ('save','file_sha','acknowledge_result','SameFilm'):
            self.assertEqual(ast.dump(named(old,name),include_attributes=False),ast.dump(named(new,name),include_attributes=False),name)

    def idle_fixture(self,*,priority=0,measured=100.,creation=12345,token_change=None):
        from ordinary_profiles import ORIGINAL_DEPTH14,IDLE_GPU_ENTRY_WAIT_POLICY
        helper=FAST/'gpu_process_priority.py';raw=helper.read_bytes()
        selected=dict(schema='cat-owned-gpu-scheduling/1',priorityClass=0,helperSha256=hashlib.sha256(raw).hexdigest())
        owner=dict(schema=ORIGINAL_DEPTH14.owner_schema)
        hold=dict(gpuScheduling=selected,gpuEntryWait=deepcopy(IDLE_GPU_ENTRY_WAIT_POLICY),originalDepth14=True,
            ordinaryDiagnosticOwner=owner,qualificationScope=ORIGINAL_DEPTH14.qualification,
            sameFilmScope=ORIGINAL_DEPTH14.films,cyclesConcurrentStatesFactor='0.25',
            authoritySource='f'*40,runtimeSourceRef='f'*40,actorSourceRef='f'*40)
        scope=dict(schema=ORIGINAL_DEPTH14.scope_schema,selection=ORIGINAL_DEPTH14.selection,owner=owner,
            sourceRef='f'*40,gpuScheduling=selected,gpuEntryWait=deepcopy(IDLE_GPU_ENTRY_WAIT_POLICY),
            sourcePins=[dict(path=str(helper),bytes=len(raw),sha256=selected['helperSha256'])])
        body=json.dumps(scope,sort_keys=True).encode();scope_path=self.root/'SCOPE.json';scope_path.write_bytes(body)
        pin=dict(path=str(scope_path),bytes=len(body),sha256=hashlib.sha256(body).hexdigest())
        identity=dict(pid=os.getpid(),creation_filetime=creation,live=True)
        class Api:
            def __init__(self):self.k=NS(GetCurrentProcess=lambda:123);self.identity_value=dict(identity);self.priority=priority;self.reads=0;self.failure=None
            def identity(self,handle):return dict(self.identity_value)
            def query(self,handle):
                self.reads+=1
                if self.failure is not None:raise self.failure
                return self.priority
        api=Api()
        proof=dict(schema='cat-owned-process-gpu-priority/1',pid=os.getpid(),process_handle=987654321,
            job_handle=987654322,identity=identity,priority_class=0,
            native_api='D3DKMTSet/GetProcessSchedulingPriorityClass',scope=pin,measuredAt=measured)
        token=dict(pid=os.getpid(),supervisorPid=os.getppid(),gpuScheduling=deepcopy(selected),gpuSchedulingProof=proof)
        if token_change is not None:token_change(token)
        token_path=self.root/'START.json';token_path.write_text(json.dumps(token),encoding='utf-8')
        return NS(hold=hold,scope=scope,scope_path=scope_path,token=token,token_path=token_path,api=api,
            create=lambda:worker.OwnedIdleGpuProof(hold,token_path,depth_arm='original',api=api,clock=lambda:100.))

    def test_idle_real_busy_predicate_admits_only_with_own_fresh_zero_proof(self):
        fixture=self.idle_fixture();proof=fixture.create()
        result,report,clock=self.waited([dict(util=100,free=8192)],idle_proof=proof)
        self.assertEqual((result['utilizationPercent'],result['freeMiB']),(100,8192))
        self.assertEqual((report['state'],len(clock.calls),clock.sleeps),('admitted',1,[]))
        self.assertEqual(report['samples'][0]['reason'],'GPU-busy')
        self.assertEqual(result['ownedIdleGpu']['identity'],fixture.api.identity_value)
        self.assertEqual(result['ownedIdleGpu']['priority_class'],0)
        self.assertGreaterEqual(fixture.api.reads,3)
        # Serialized handles are intentionally foreign-looking and unused:
        # own-process pseudo-handle/creation identity is the actor's authority.
        proof.validate_first(result)
        changed=deepcopy(result);changed['ownedIdleGpu']['identity']['creation_filetime']+=1
        with self.assertRaises(RuntimeError):proof.validate_first(changed)
        changed=deepcopy(result);changed['ownedIdleGpu']['priority_class']=False
        with self.assertRaises(RuntimeError):proof.validate_first(changed)

    def test_idle_policy_requires_explicit_standard_depth_arm_and_exact_pair(self):
        fixture=self.idle_fixture()
        worker.validate_gpu_entry_wait_policy(fixture.hold,depth_arm='original')
        for kwargs in ({},{'keeper14':True,'depth_arm':'original'},{'depth_arm':None}):
            with self.subTest(kwargs=kwargs),self.assertRaises(RuntimeError):worker.validate_gpu_entry_wait_policy(fixture.hold,**kwargs)
        for key,value in (('requiredPriorityClass',False),('maximumWaitSeconds',20.),('minimumFreeMiB',8191)):
            changed=deepcopy(fixture.hold);changed['gpuEntryWait'][key]=value
            with self.subTest(key=key),self.assertRaises((ValueError,RuntimeError)):
                worker.validate_gpu_entry_wait_policy(changed,depth_arm='original')
        # Existing default and BelowNormal1 roles do not load a native API.
        self.assertIsNone(worker.idle_gpu_proof({},self.root/'absent',depth_arm=None))
        self.assertIsNone(worker.idle_gpu_proof(dict(gpuScheduling=dict(priorityClass=1)),self.root/'absent',depth_arm=None))

    def test_idle_low_vram_still_waits_for_two_fresh_observations(self):
        proof=self.idle_fixture().create();clock=Clock();proof.clock=clock.clock
        result,report,clock=self.waited([dict(util=100,free=8191),dict(util=100,free=8192),dict(util=100,free=8192)],clock=clock,idle_proof=proof)
        self.assertEqual((len(clock.calls),clock.now,report['consecutive_passes']),(3,102.,2))
        self.assertEqual(report['samples'][0]['reason'],'busy-and-low-headroom')
        self.assertEqual(result['freeMiB'],8192)

    def test_idle_fatal_sampler_and_changed_own_priority_propagate_without_admission(self):
        for value in (dict(stdout='Other GPU,12288,9000,99'),dict(stdout='malformed'),dict(util=101),subprocess.TimeoutExpired('fake',1)):
            proof=self.idle_fixture().create();clock=Clock();report={}
            with self.subTest(value=value),self.replies([value])as query,patch.dict(sys.modules,{'catalogue_slice_probe':gpu}),self.assertRaises(gpu.GpuEntryDeferred):
                worker.wait_gpu_entry(clock.check,gpu.gpu_entry_check,report,clock=clock.clock,sleep=clock.sleep,idle_proof=proof)
            self.assertEqual(query.call_count,1);self.assertNotEqual(report['state'],'admitted');self.assertIsNone(proof.admission)
        for changed in ('priority','identity','native-error','scope'):
            fixture=self.idle_fixture();proof=fixture.create()
            if changed=='priority':fixture.api.priority=1
            elif changed=='identity':fixture.api.identity_value['creation_filetime']+=1
            elif changed=='native-error':fixture.api.failure=OSError('explicit fake get NTSTATUS')
            else:fixture.scope_path.write_bytes(b'changed scoped bytes')
            with self.subTest(changed=changed),self.assertRaises((ValueError,RuntimeError,OSError)):
                self.waited([dict(util=99)],idle_proof=proof)
            self.assertIsNone(proof.admission)

    def test_idle_actual_actor_check_renews_proof_after_existing_guards_at_render_boundaries(self):
        fixture=self.idle_fixture();proof=fixture.create();events=[]
        source=ast.parse(WORKER_PATH.read_bytes())
        main=next(n for n in source.body if isinstance(n,ast.FunctionDef)and n.name=='main')
        callback=next(n for n in main.body if isinstance(n,ast.FunctionDef)and n.name=='check')
        authority=object()
        scope=dict(need=worker.need,time=NS(monotonic=lambda:100.),began=100.,SECONDS=300,
            args=NS(start_token=fixture.token_path,keeper14=False,depth_arm='original'),authority=authority,
            authorize=lambda **kw:(events.append('authority') or authority),
            role=NS(check_runtime=lambda:events.append('Job')),
            gate=NS(poll=lambda where:events.append(('pressure',where))),idle=proof)
        exec(compile(ast.fix_missing_locations(ast.Module(body=[callback],type_ignores=[])),str(WORKER_PATH),'exec'),scope)
        actual=proof.readback
        def observed(where):events.append(('priority',where));return actual(where)
        with patch.object(proof,'readback',side_effect=observed):
            for boundary in ('before_constructor','after_O','after_C'):
                events.clear();self.assertTrue(scope['check'](boundary))
                self.assertEqual(events,['authority','Job',('pressure',boundary),('priority',boundary)])
            fixture.api.priority=1;events.clear()
            with self.assertRaises(RuntimeError):
                scope['check']('after_O');events.append('next_render')
            self.assertNotIn('next_render',events)
        # STOP, authority and pressure failures still precede a priority query.
        before=fixture.api.reads
        (fixture.token_path.parent/'STOP').write_text('explicit fixture stop',encoding='utf-8')
        with self.assertRaisesRegex(RuntimeError,'STOP'):scope['check']('before_C')
        self.assertEqual(fixture.api.reads,before)

    def test_idle_delayed_proof_cannot_age_query_into_admission(self):
        clock=Clock();report={};fixture=self.idle_fixture();proof=fixture.create();proof.clock=clock.clock
        actual=proof.first_admission
        def delayed(sample):
            value=actual(sample);clock.now+=1.01;return value
        with self.replies([dict(util=99)]),patch.dict(sys.modules,{'catalogue_slice_probe':gpu}),patch.object(proof,'first_admission',side_effect=delayed):
            with self.assertRaisesRegex(RuntimeError,'aged during priority proof'):
                worker.wait_gpu_entry(clock.check,gpu.gpu_entry_check,report,clock=clock.clock,sleep=clock.sleep,idle_proof=proof)
        self.assertNotEqual(report['state'],'admitted')

    def test_idle_start_scope_identity_freshness_and_helper_mismatches_refuse(self):
        changes=(lambda t:t['gpuScheduling'].update(priorityClass=1),
            lambda t:t['gpuScheduling'].update(priorityClass=False),
            lambda t:t['gpuSchedulingProof']['identity'].update(live=1),
            lambda t:t['gpuSchedulingProof'].update(priority_class=False),
            lambda t:t['gpuSchedulingProof']['identity'].update(creation_filetime=12346),
            lambda t:t['gpuSchedulingProof'].update(measuredAt=98.99),
            lambda t:t['gpuSchedulingProof'].update(measuredAt=True),
            lambda t:t['gpuSchedulingProof'].update(measuredAt=100.01),
            lambda t:t['gpuSchedulingProof']['scope'].update(sha256='a'*64))
        for index,change in enumerate(changes):
            fixture=self.idle_fixture(token_change=change)
            with self.subTest(change=index),self.assertRaises((ValueError,RuntimeError,OSError)):fixture.create()
            self.assertEqual(fixture.api.reads,0)
        fixture=self.idle_fixture(priority=1)
        with self.assertRaises(RuntimeError):fixture.create()
        self.assertEqual(fixture.api.reads,1)


if __name__=='__main__':
    k=ctypes.WinDLL('kernel32');k.GetCurrentProcess.restype=ctypes.c_void_p;k.SetProcessAffinityMask.argtypes=[ctypes.c_void_p,ctypes.c_size_t];k.SetPriorityClass.argtypes=[ctypes.c_void_p,ctypes.c_uint]
    h=k.GetCurrentProcess();assert k.SetProcessAffinityMask(h,1);assert k.SetPriorityClass(h,0x4000)
    paths=[p for n in('catalogue_slice_probe.py','actor_same_film_probe.py','test_gpu_entry_wait.py','test_actor_same_film_probe.py','test_original_full_group_worker.py') if (p:=HERE/n).is_file()]
    paths += [FAST/n for n in('catalogue_slice_probe.py','actor_same_film_probe.py')]+[WORKER_PATH]
    def pins():return {str(p):hashlib.sha256(p.read_bytes()).hexdigest()for p in paths}
    before=pins();began=time.perf_counter();label='IDLE_BASELINE_RED'if IDLE_BASELINE else'BASELINE_RED'if BASELINE else'FOCUSED_GREEN'
    suite=(unittest.TestSuite(Tests(n)for n in('test_idle_real_busy_predicate_admits_only_with_own_fresh_zero_proof','test_idle_policy_requires_explicit_standard_depth_arm_and_exact_pair')) if IDLE_BASELINE else
           unittest.TestSuite(Tests(n)for n in('test_legacy_zero_pass_keeps_thresholds_one_query_and_three_second_default','test_actual_predicate_sixteen_failure_preserves_raw_sample_and_specific_reason')) if BASELINE else unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    result_root=Path(os.environ.get('CAT_GPU_WAIT_RESULT_ROOT',str(HERE)));result_root.mkdir(parents=True,exist_ok=True)
    with(result_root/(label+'.log')).open('w',encoding='utf8')as log:r=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
    after=pins();body=dict(successful=r.wasSuccessful()and before==after,tests=r.testsRun,failures=len(r.failures),errors=len(r.errors),seconds=time.perf_counter()-began,source_before=before,source_after=after,cpu=1,priority='BelowNormal',actual_GPU_queries=0,native_job_or_worker_launches=0,shared_profile=PROFILE_SOURCE_PIN,scope='Actual GPU entry predicate/wait/classification/AST; nvidia-smi reply and clock/sleep/cooperative control edges are explicit fakes')
    (result_root/(label+'.json')).write_text(json.dumps(body,indent=2)+'\n');print(json.dumps({k:v for k,v in body.items()if k not in('source_before','source_after')}));sys.exit(not body['successful'])
