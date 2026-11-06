"""Actual wait/policy/files with fake host/time/authority, no worker or probes."""
from copy import deepcopy
from dataclasses import asdict
import ctypes
import hashlib
import json
from pathlib import Path
import sys
import time
from types import ModuleType
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=next(path for path in HERE.parents if (path/'runtime/cataphract-fast-export-20261102/adaptive_export_queue.py').is_file())
FAST=ROOT/'runtime/cataphract-fast-export-20261102'
sys.path.insert(0,str(FAST))
import adaptive_export_queue as baseline
import test_adaptive_export_queue as fixtures
GIB=2**30
USE_BASELINE='--baseline' in sys.argv
if USE_BASELINE:sys.argv.remove('--baseline')
candidate=baseline
if HERE!=FAST:
    candidate=ModuleType('queue_wait_observability')
    candidate.__file__=str(FAST/'adaptive_export_queue.py')
    exec(compile((HERE/'adaptive_export_queue.py').read_bytes(),candidate.__file__,'exec'),candidate.__dict__)
selected=baseline if USE_BASELINE else candidate
# Frozen from the unchanged production39a783 wait before this diagnostic delta.
# These remain meaningful after the candidate becomes the canonical module.
EXPECTED_COUNTS=dict(headroom=(20,5,4,4,4,2),dwell=(20,5,4,4,4,2),
    gaps=(16,4,3,3,3,2),allowed=(38,9,9,9,8,1),stop=(6,1,1,1,1,2),critical=(5,1,1,1,0,1))


class Tests(unittest.TestCase):
    def route(self,module,kind):
        with patch.object(fixtures,'subject',module):
            f=fixtures.Fixture(self,target_phases=1,max_wait_seconds=5. if kind=='gaps' else (3. if kind=='allowed' else .8))
            q=f.queue
            f.free=(5 if kind in ('headroom','stop') else (1 if kind=='critical' else 9))*GIB
            q._authority=q.authority()
            path=module.HERE/'adaptive_export_queue.py'
            q._sources={path:module._sha(path)}
            q.run_root.mkdir()
            q.lock=q.run_root/'QUEUE_LOCK.json'
            module._save(q.lock,dict(owner='source-test'),exclusive=True)
            q._lock_sha=module._sha(q.lock)
            value=q.lock.lstat();q._lock_identity=value.st_dev,value.st_ino
            q.deadline=f.now+100.
            calls=dict(clock=0,check=0,observe=0,decide=0,sleep=[],writes=0)
            samples,decisions=[],[]
            def clock():calls['clock']+=1;return f.now
            q.clock=clock
            original_check=q._check
            def check():
                calls['check']+=1;result=original_check()
                if kind=='gaps':f.now+=1.2
                return result
            q._check=check
            def observe():
                calls['observe']+=1;value=f.observe();samples.append(asdict(value));return value
            q.observe_host=observe
            real_decide=q.policy.decide
            def decide(*args,**kwargs):
                calls['decide']+=1;value=real_decide(*args,**kwargs);decisions.append(asdict(value));return value
            q.policy.decide=decide
            def sleep(seconds):
                calls['sleep'].append(seconds);f.sleep(seconds)
                if kind=='stop':q.stop.write_bytes(b'owned test STOP')
            q.sleep=sleep
            real_save=module._save
            def save(*args,**kwargs):calls['writes']+=1;return real_save(*args,**kwargs)
            result,error=None,None
            try:
                with patch.object(module,'_save',side_effect=save):result=q._wait()
            except module.AdaptiveExportQueueError as caught:error=type(caught).__name__+': '+str(caught)
            q._check_lock();q.lock.unlink()
            return dict(queue=q,result=result,error=error,calls=calls,decisions=decisions,samples=samples,
                log=deepcopy(f.log),clock=f.now,state=q.state,summary=q.summary(),
                saved=json.loads((q.run_root/'PROGRESS.json').read_bytes()))

    def compared(self,kind):
        before,after=self.route(baseline,kind),self.route(selected,kind)
        for key in ('result','error','calls','decisions','samples','log','clock','state'):
            self.assertEqual(after[key],before[key],key)
        calls=after['calls']
        self.assertEqual((calls['clock'],calls['check'],calls['observe'],calls['decide'],len(calls['sleep']),calls['writes']),
                         EXPECTED_COUNTS[kind])
        self.assertIn('last_admission',after['summary'],'Baseline drops the last admission decision/sample')
        return after

    def test_timeout_keeps_current_low_headroom_or_dwell_without_extra_poll_writes(self):
        for kind,reason in (('headroom','waiting-for-growth-headroom'),('dwell','recovery-dwell')):
            with self.subTest(kind=kind):
                value=self.compared(kind);last=value['summary']['last_admission'];sample=value['samples'][-1]
                self.assertEqual((value['result'],value['state'],value['calls']['writes']),(False,'WAIT_TIMEOUT',2))
                self.assertEqual(value['saved']['last_admission'],last)
                self.assertEqual(last['reason'],reason)
                self.assertEqual(last['available_physical_bytes'],sample['available_physical_bytes'])
                self.assertEqual(last['available_commit_bytes'],32*GIB)
                self.assertEqual((last['resident_target_bytes'],last['commit_growth_bytes']),(256*2**20,256*2**20))
                self.assertEqual(last['projected_available_physical_bytes'],sample['available_physical_bytes']-256*2**20)
                self.assertEqual(last['projected_available_commit_bytes'],32*GIB-256*2**20)
                self.assertEqual(last['observed_monotonic_seconds'],sample['observed_monotonic_seconds'])
                self.assertEqual(last['owned_monotonic_seconds'],sample['owned_monotonic_seconds'])
                self.assertLessEqual(last['check_verified_monotonic_seconds'],last['decision_monotonic_seconds'])
                self.assertGreaterEqual(last['decision_monotonic_seconds']-last['observed_monotonic_seconds'],sample['query_seconds'])

    def test_unobserved_gaps_keep_reset_dwell_reason_in_one_detached_snapshot(self):
        value=self.compared('gaps');last=value['summary']['last_admission']
        self.assertEqual((last['reason'],last['recovery_remaining_seconds']),('recovery-dwell',2.))
        self.assertGreater(value['calls']['check'],2)
        self.assertLess(len(json.dumps(last).encode()),2048)
        self.assertTrue(all(type(item) in (int,float,str,bool) for item in last.values()))
        last['reason']='caller mutation'
        self.assertEqual(value['queue'].summary()['last_admission']['reason'],'recovery-dwell')

    def test_admitted_stop_and_critical_routes_preserve_existing_control_and_queries(self):
        for kind in ('allowed','stop','critical'):
            with self.subTest(kind=kind):
                value=self.compared(kind);last=value['summary']['last_admission']
                self.assertEqual(value['calls']['observe'],value['calls']['decide'])
                if kind=='allowed':
                    self.assertTrue(value['result']);self.assertTrue(last['allowed'])
                    self.assertEqual(last['reason'],'recovered-bounded-growth-fits')
                    self.assertEqual(value['calls']['writes'],1)
                elif kind=='stop':
                    self.assertFalse(value['result']);self.assertEqual(value['state'],'STOPPED')
                    self.assertFalse(last['allowed']);self.assertEqual(value['calls']['writes'],2)
                else:
                    self.assertIn('Fatal adaptive queue admission: critical-pressure-or-job-cap',value['error'])
                    self.assertTrue(last['fatal']);self.assertEqual(last['reason'],'critical-pressure-or-job-cap')
                    self.assertEqual(value['calls']['writes'],1)

    def test_summary_before_any_sample_preserves_absent_optional_shape(self):
        with patch.object(fixtures,'subject',selected):
            value=fixtures.Fixture(self,target_phases=1)
            self.assertNotIn('last_admission',value.queue.summary())


if __name__=='__main__':
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.GetCurrentProcess.restype=ctypes.c_void_p
    kernel.GetProcessAffinityMask.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_size_t),ctypes.POINTER(ctypes.c_size_t)]
    kernel.SetProcessAffinityMask.argtypes=[ctypes.c_void_p,ctypes.c_size_t]
    kernel.SetPriorityClass.argtypes=[ctypes.c_void_p,ctypes.c_uint]
    handle=kernel.GetCurrentProcess();allowed,system=ctypes.c_size_t(),ctypes.c_size_t()
    assert kernel.GetProcessAffinityMask(handle,ctypes.byref(allowed),ctypes.byref(system))
    assert kernel.SetProcessAffinityMask(handle,allowed.value&-allowed.value)
    assert kernel.SetPriorityClass(handle,0x4000)
    paths=[Path(__file__),HERE/'adaptive_export_queue.py',FAST/'adaptive_export_queue.py',FAST/'adaptive_memory.py',FAST/'test_adaptive_export_queue.py']
    def pins():return {str(path):hashlib.sha256(path.read_bytes()).hexdigest()for path in paths}
    label='BASELINE_RED' if USE_BASELINE else 'CANDIDATE_GREEN'
    before=pins();began=time.perf_counter()
    with (HERE/(label+'.log')).open('w',encoding='utf8')as log:
        result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    after=pins()
    body=dict(complete=result.wasSuccessful()and before==after,tests=result.testsRun,failures=len(result.failures),
        errors=len(result.errors),seconds=time.perf_counter()-began,source_before=before,source_after=after,
        cpu_affinity=allowed.value&-allowed.value,priority='BelowNormal',real_host_queries=0,worker_launches=0,
        scope='Actual _wait/policy/source+lock checks and files; host/time/authority are explicit fakes')
    (HERE/(label+'.json')).write_text(json.dumps(body,indent=2)+'\n',encoding='utf8')
    print(json.dumps({key:value for key,value in body.items()if key not in('source_before','source_after')}))
    sys.exit(not body['complete'])
