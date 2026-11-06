"""Real read-only adapter and role factories; only Windows counters are fakes."""
from contextlib import contextmanager
from datetime import datetime,timezone
import ctypes
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=next(path for path in HERE.parents if(path/'runtime/cataphract-fast-export-20261102/hybrid_batch_probe.py').is_file())
FAST=ROOT/'runtime/cataphract-fast-export-20261102';sys.path.insert(0,str(FAST))
import material_probe
BASELINE='--baseline' in sys.argv
if BASELINE:sys.argv.remove('--baseline')
def load(name):
    spec=importlib.util.spec_from_file_location('sampler_scope_'+name,FAST/(name+'.py'))
    value=importlib.util.module_from_spec(spec);sys.modules[spec.name]=value
    exec(compile(((FAST if BASELINE else HERE)/(name+'.py')).read_bytes(),str(FAST/(name+'.py')),'exec'),value.__dict__)
    return value
batch,role=load('hybrid_batch_probe'),load('catalogue_thread_role')
GIB=2**30;LEGACY=11*2**29


class Counters:
    """No OS calls: the actual sampler imports these two explicit factories."""
    def __init__(self,limit):self.limit=self.current=limit;self.enabled=True;self.constructed=[];self.specs=[];self.reads=0
    def job(self):return dict(jobMemoryLimitEnabled=self.enabled,jobMemoryLimit=self.current,peakJobMemory=2*GIB)
    def probe(self):
        self.constructed.append('MemoryProbe')
        return NS(startup=dict(currentJob=self.job()),_api=NS(kernel=NS(GetCurrentProcess=lambda:51),current_job=self.job),
                  snapshot=lambda:dict(availablePhysical=10*GIB,processAvailableCommit=30*GIB,systemAvailableCommit=25*GIB))
    def process(self,own):
        self.reads+=1
        return dict(private=32,ws=64,peak_ws=96,peak_commit=128)
    def windows(self):self.constructed.append('Windows');return NS(counters=self.process)
    @contextmanager
    def imported(self):
        def spec(name,path):
            self.specs.append((name,str(path)))
            target=NS(MemoryProbe=self.probe) if name=='cat_stream_worker_memory' else NS(Windows=self.windows)
            return NS(target=target,loader=NS(exec_module=lambda value:None))
        with patch.object(batch.importlib.util,'spec_from_file_location',side_effect=spec), \
             patch.object(batch.importlib.util,'module_from_spec',side_effect=lambda value:value.target), \
             patch.dict(sys.modules,{'hybrid_batch_probe':batch}):yield


class Tests(unittest.TestCase):
    def token(self,limit):
        parent=ROOT/'_work/cataphract-fast-export-20261102/sampler_scope_tests';parent.mkdir(parents=True,exist_ok=True)
        temporary=TemporaryDirectory(dir=parent);self.addCleanup(temporary.cleanup)
        path=Path(temporary.name)/'START'
        path.write_text(json.dumps(dict(schema='cat-fast-pilot-start/1',pid=10,supervisorPid=9,
            jobCommitLimitBytes=limit,blenderThreads=2,issuedUtc=datetime.now(timezone.utc).isoformat())))
        return path
    def identity(self):return dict(pid=10,parent_pid=9,native_arguments=['blender','-t','2'])

    def test_legacy_five_point_five_scope_and_sample_fields_remain_unchanged(self):
        boundary=Counters(LEGACY)
        with boundary.imported():sample,startup=batch.current_memory_sampler();value=sample()
        self.assertEqual(batch.MAX_JOB_BYTES,LEGACY);self.assertEqual(value['job_limit_bytes'],LEGACY)
        self.assertEqual((value['private_bytes'],value['working_set_bytes'],value['job_peak_commit_bytes']),(32,64,2*GIB))
        self.assertIsNone(value['current_job_commit_bytes']);self.assertFalse(value['current_job_commit_available'])
        self.assertEqual(boundary.constructed,['MemoryProbe','Windows']);self.assertEqual(boundary.reads,1)

    def test_legacy_six_gib_is_causally_refused_before_sampling(self):
        boundary=Counters(6*GIB)
        with boundary.imported(),self.assertRaisesRegex(RuntimeError,'at most5.5GiB'):batch.current_memory_sampler()
        self.assertEqual(boundary.constructed,['MemoryProbe','Windows']);self.assertEqual(boundary.reads,0)

    def test_explicit_six_gib_sampler_and_actual_role_factory_admit_scope(self):
        boundary=Counters(6*GIB);path=self.token(6*GIB)
        with boundary.imported(),patch.object(role,'runtime_identity',side_effect=self.identity):
            sample,startup=batch.current_memory_sampler(max_job_bytes=6*GIB)
            self.assertEqual(sample()['job_limit_bytes'],6*GIB)
            admitted=role.Cpu1ToGpu2Role.from_start_token(path,max_job_bytes=6*GIB)
            self.assertEqual(admitted.check_runtime()['job_limit_bytes'],6*GIB)
            fields=dict(policy=dict(render=dict(threads=1,threads_mode='FIXED'),cycles=dict(samples=64)))
            self.assertEqual(admitted.project(fields)['policy']['cycles']['samples'],64)
            self.assertEqual(fields['policy']['render']['threads'],1)

    def test_invalid_explicit_scope_refuses_before_any_downstream_factory(self):
        for limit in (True,False,0,-1,6*GIB+1,float(6*GIB),'six'):
            with self.subTest(limit=limit):
                boundary=Counters(6*GIB)
                with boundary.imported(),self.assertRaises(ValueError):batch.current_memory_sampler(max_job_bytes=limit)
                self.assertEqual(boundary.specs,[])
                with patch.object(batch,'current_memory_sampler',side_effect=AssertionError('No downstream sampler'))as factory, \
                     self.assertRaises(ValueError):role.observe_start('absent',max_job_bytes=limit)
                factory.assert_not_called()
                with patch.object(role,'observe_start',side_effect=AssertionError('No downstream observer'))as observer, \
                     self.assertRaises(ValueError):role.Cpu1ToGpu2Role.from_start_token('absent',max_job_bytes=limit)
                observer.assert_not_called()

    def test_explicit_scope_rejects_larger_or_invalid_actual_job_and_disabled_limit(self):
        for actual in (6*GIB+1,0,True,float(6*GIB)):
            with self.subTest(actual=actual):
                boundary=Counters(actual)
                with boundary.imported(),self.assertRaises(RuntimeError):batch.current_memory_sampler(max_job_bytes=6*GIB)
        boundary=Counters(6*GIB);boundary.enabled=False
        with boundary.imported(),self.assertRaises(RuntimeError):batch.current_memory_sampler(max_job_bytes=6*GIB)

    def test_runtime_job_cap_changes_still_refuse_after_explicit_admission(self):
        for changed in (LEGACY,6*GIB+1,float(6*GIB)):
            with self.subTest(changed=changed):
                boundary=Counters(6*GIB)
                with boundary.imported():
                    sample,startup=batch.current_memory_sampler(max_job_bytes=6*GIB);boundary.current=changed
                    with self.assertRaisesRegex(RuntimeError,'cap changed'):sample()

    def test_omitted_or_none_scope_keeps_exact_legacy_zero_keyword_call_shapes(self):
        path=self.token(LEGACY);identity=self.identity();sample=lambda:dict(job_limit_bytes=LEGACY)
        proof=dict(identity=identity,job_limit_bytes=LEGACY,token_path=str(path),token_threads=2,
                   token_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        for options in ({},dict(max_job_bytes=None)):
            with self.subTest(options=options),patch.object(role,'observe_start',return_value=(proof,sample))as observer, \
                 patch.object(role,'runtime_identity',return_value=identity):role.Cpu1ToGpu2Role.from_start_token(path,**options)
            observer.assert_called_once_with(path)
            with patch.dict(sys.modules,{'hybrid_batch_probe':batch}),patch.object(role,'runtime_identity',return_value=identity), \
                 patch.object(batch,'current_memory_sampler',return_value=(sample,dict(currentJob=dict(jobMemoryLimitEnabled=True,jobMemoryLimit=LEGACY))))as factory:
                role.observe_start(path,**options)
            factory.assert_called_once_with()


if __name__=='__main__':
    k=ctypes.WinDLL('kernel32',use_last_error=True);k.GetCurrentProcess.restype=ctypes.c_void_p
    k.GetProcessAffinityMask.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_size_t),ctypes.POINTER(ctypes.c_size_t)]
    k.SetProcessAffinityMask.argtypes=[ctypes.c_void_p,ctypes.c_size_t];k.SetPriorityClass.argtypes=[ctypes.c_void_p,ctypes.c_uint]
    h=k.GetCurrentProcess();allowed,system=ctypes.c_size_t(),ctypes.c_size_t()
    assert k.GetProcessAffinityMask(h,ctypes.byref(allowed),ctypes.byref(system));assert k.SetProcessAffinityMask(h,allowed.value&-allowed.value);assert k.SetPriorityClass(h,0x4000)
    paths=[HERE/name for name in('hybrid_batch_probe.py','catalogue_thread_role.py','test_sampler_scope.py')]
    paths += [FAST/name for name in('hybrid_batch_probe.py','catalogue_thread_role.py','material_probe.py')]
    def pins():return {str(path):hashlib.sha256(path.read_bytes()).hexdigest()for path in paths}
    before=pins();began=time.perf_counter();label='BASELINE_RED' if BASELINE else 'CANDIDATE_GREEN'
    names=('test_legacy_five_point_five_scope_and_sample_fields_remain_unchanged','test_legacy_six_gib_is_causally_refused_before_sampling','test_explicit_six_gib_sampler_and_actual_role_factory_admit_scope')
    suite=unittest.TestSuite(Tests(name)for name in names)if BASELINE else unittest.defaultTestLoader.loadTestsFromTestCase(Tests)
    with(HERE/(label+'.log')).open('w',encoding='utf8')as log:result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
    after=pins();body=dict(complete=result.wasSuccessful()and before==after,tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),seconds=time.perf_counter()-began,source_before=before,source_after=after,cpu_affinity=allowed.value&-allowed.value,priority='BelowNormal',actual_native_counter_queries=0,job_or_worker_launches=0,scope='Actual readonly sampler/role/observe_start/material START validator, only MemoryProbe/Windows factories and runtime identity explicit fakes')
    (HERE/(label+'.json')).write_text(json.dumps(body,indent=2)+'\n');print(json.dumps({key:value for key,value in body.items()if key not in('source_before','source_after')}));sys.exit(not body['complete'])
