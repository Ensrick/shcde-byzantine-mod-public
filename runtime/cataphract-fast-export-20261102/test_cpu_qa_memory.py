"""Pure host trajectories and real authority/policy validation; no OS queries."""
from copy import deepcopy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import time
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=next(path for path in HERE.parents if(path/'runtime/cataphract-fast-export-20261102/resource_safety.py').is_file())
FAST=ROOT/'runtime/cataphract-fast-export-20261102';sys.path.insert(0,str(FAST))
import resource_safety
spec=importlib.util.spec_from_file_location('cpu_qa_memory_candidate',HERE/'cpu_qa_memory.py')
policy=importlib.util.module_from_spec(spec);sys.modules[spec.name]=policy;spec.loader.exec_module(policy)
GIB=2**30;CAP=GIB//2;BOUND=25*GIB//4


def hold():
    return dict(schema='cat-export-resource-safety-hold/1',active=False,actualPhase0BankDiagnostic=True,
        cpuQaMemory=dict(schema=policy.SCHEMA,enabled=True,
            policySha256=hashlib.sha256((HERE/'cpu_qa_memory.py').read_bytes()).hexdigest()),
        workEnvelope=dict(schema='cat-actor-composition-qa/1',stage='actor-composition-qa',
            maxJobBytes=CAP,maxResidentBytes=CAP,maxTimeoutSeconds=75,blenderThreads=1,
            allowedWorkers=[dict(path=policy.WORKER,sha256=policy.WORKER_SHA256)]))


def sample(stamp,*,physical=BOUND,process_commit=20*GIB,system_commit=20*GIB):
    return dict(schema='cat-native-memory-probe/1',totalPhysical=32*GIB,availablePhysical=physical,
        processAvailableCommit=process_commit,processCommitLimit=40*GIB,
        systemAvailableCommit=system_commit,systemCommitLimit=40*GIB,
        systemCommitTotal=40*GIB-system_commit,scopeProcessCount=150,
        monotonicSeconds=stamp,querySeconds=.05)


class Tests(unittest.TestCase):
    def make(self,value=None):
        self.current=hold()if value is None else value
        self.mock=patch.object(resource_safety,'require_released_hold',side_effect=lambda:deepcopy(self.current))
        self.mock.start();self.addCleanup(self.mock.stop)
        return policy.CpuQaMemoryPolicy(deepcopy(self.current))

    def reason(self,value,row,now=None,*,admission=True,**kwargs):
        options=dict(resident=CAP,budget=CAP,admission=admission,physical_credit=0);options.update(kwargs)
        return value.reason(row,row['monotonicSeconds']+.05 if now is None else now,**options)[0]

    def ready(self,value,start=10.,**kwargs):
        results=[self.reason(value,sample(start+tick/4,**kwargs))for tick in range(9)]
        self.assertTrue(all(reason=='cpu-qa-admission-stability'for reason in results[:-1]))
        self.assertIsNone(results[-1]);return sample(start+2.,**kwargs)

    def test_old_eight_point_184_headroom_refuses_but_new_stable_gate_allows(self):
        value=self.make();free=int(8.184*GIB)
        old=resource_safety.DesktopReservePolicy()
        old_reason,_=old.reason(sample(10.,physical=free,process_commit=free,system_commit=free),10.05,
            resident=CAP,budget=CAP,admission=True)
        self.assertEqual(old_reason,'insufficient-headroom-for-capped-pilot')
        self.ready(value,physical=free,process_commit=free,system_commit=free)
        self.assertEqual(value.last_decision['requiredBytes'],BOUND)
        self.assertEqual(old.reason(sample(20.,physical=free,process_commit=free,system_commit=free),20.05,
            resident=CAP,budget=CAP,admission=True)[0],old_reason)

    def test_exact_six_point_25_boundary_and_each_low_dimension_reset_dwell(self):
        for key in ('physical','process_commit','system_commit'):
            with self.subTest(key=key):
                value=self.make();self.ready(value)
                self.assertEqual(self.reason(value,sample(12.25,**{key:BOUND-1})),
                    'cpu-qa-insufficient-headroom')
                self.assertFalse(value.last_decision['ready'])
                self.ready(value,start=12.5)

    def test_runtime_four_gib_boundary_and_no_admission_bootstrap_or_credit(self):
        value=self.make()
        self.assertIsNone(self.reason(value,sample(10.,physical=4*GIB,process_commit=4*GIB,
            system_commit=4*GIB),admission=False))
        for tick,key in enumerate(('physical','process_commit','system_commit'),1):
            self.assertEqual(self.reason(value,sample(10.+tick/4,**{key:4*GIB-1}),admission=False),
                'cpu-qa-memory-reserve')
        for kwargs in (dict(resident=CAP-1),dict(budget=CAP+1),dict(physical_credit=1),dict(admission=1)):
            with self.subTest(kwargs=kwargs),self.assertRaises(resource_safety.ResourceSafetyError):
                self.reason(value,sample(12.),**kwargs)

    def test_duplicate_fresh_observation_cannot_advance_dwell_but_ready_prestart_reuse_is_valid(self):
        value=self.make();row=sample(10.)
        self.assertEqual(self.reason(value,row),'cpu-qa-admission-stability')
        self.assertEqual(self.reason(value,row,10.75),'cpu-qa-admission-stability')
        row=self.ready(value,start=11.1)
        self.assertIsNone(self.reason(value,row,13.2))
        self.assertTrue(value.last_decision['ready'])
        changed=dict(row,scopeProcessCount=151)
        with self.assertRaisesRegex(resource_safety.ResourceSafetyError,'reused observation'):
            self.reason(value,changed,13.25)

    def test_observation_gap_resets_stability_even_after_ready(self):
        value=self.make();self.ready(value)
        self.assertEqual(self.reason(value,sample(13.1)),'cpu-qa-admission-stability')
        for tick in range(1,9):
            result=self.reason(value,sample(13.1+tick/4))
            if tick<8:self.assertEqual(result,'cpu-qa-admission-stability')
        self.assertIsNone(result)

    def test_stale_slow_malformed_scope_and_regressed_clocks_refuse(self):
        for row,now in ((sample(10.),11.01),(dict(sample(10.),querySeconds=.51),10.6),
                (dict(sample(10.),systemCommitTotal=0),10.05),(dict(sample(10.),scopeProcessCount=99),10.05)):
            with self.subTest(row=row),self.assertRaises(resource_safety.ResourceSafetyError):
                self.reason(self.make(),row,now)
        value=self.make();self.reason(value,sample(10.))
        with self.assertRaisesRegex(resource_safety.ResourceSafetyError,'clock regressed'):
            self.reason(value,sample(9.9),9.96)
        value=self.make();self.reason(value,sample(10.))
        with self.assertRaisesRegex(resource_safety.ResourceSafetyError,'observation regressed'):
            self.reason(value,sample(9.99),10.1)

    def test_exact_authority_types_role_caps_worker_and_no_gpu_or_ack_mode(self):
        mutations=[lambda h:h.pop('cpuQaMemory'),lambda h:h['cpuQaMemory'].update(enabled=1),
            lambda h:h['cpuQaMemory'].update(schema='wrong'),lambda h:h['cpuQaMemory'].update(policySha256='0'*64),
            lambda h:h.update(actualPhase0BankDiagnostic=1),lambda h:h.update(ordinaryBaselineDiagnostic=True),
            lambda h:h.update(gpuScheduling=None),lambda h:h.update(adaptiveMemory={}),
            lambda h:h['workEnvelope'].update(stage='actor-single-film'),
            lambda h:h['workEnvelope'].update(maxJobBytes=CAP-1),
            lambda h:h['workEnvelope'].update(maxResidentBytes=CAP-1),
            lambda h:h['workEnvelope'].update(maxTimeoutSeconds=74),
            lambda h:h['workEnvelope'].update(blenderThreads=2),
            lambda h:h['workEnvelope']['allowedWorkers'][0].update(sha256='0'*64)]
        for index,change in enumerate(mutations):
            with self.subTest(index=index):
                current=hold();change(current)
                with self.assertRaises((resource_safety.ResourceSafetyError,ValueError)):
                    self.make(current)

    def test_hold_and_raw_policy_and_worker_source_renew_before_each_decision(self):
        for method in ('validate','reason'):
            with self.subTest(method=method):
                value=self.make();self.current['unrelatedDrift']=True
                with self.assertRaisesRegex(resource_safety.ResourceSafetyError,'authority changed'):
                    getattr(value,method)(sample(10.),10.05,**({}if method=='validate'else dict(resident=CAP,budget=CAP)))
        original_open=Path.open
        for target,message in ((HERE/'cpu_qa_memory.py','policy bytes changed'),(ROOT/policy.WORKER,'worker bytes changed')):
            with self.subTest(target=target):
                value=self.make();raw=target.read_bytes()
                def changed_open(path,*args,**kwargs):
                    if path.resolve()==target.resolve():return io.BytesIO(raw+b'\n# source drift\n')
                    return original_open(path,*args,**kwargs)
                with patch.object(Path,'open',changed_open),self.assertRaisesRegex(resource_safety.ResourceSafetyError,message):
                    value.validate(sample(10.),10.05)

    def test_default_policy_and_detached_small_snapshot_remain_unchanged(self):
        old=resource_safety.DesktopReservePolicy();self.assertIs(type(old),resource_safety.DesktopReservePolicy)
        value=self.make();self.assertIsNone(value.last_decision)
        self.ready(value);snapshot=value.last_decision;snapshot['ready']=False
        self.assertTrue(value.last_decision['ready'])
        self.assertLess(len(json.dumps(value.last_decision)),2048)
        self.assertEqual(value.validate(sample(15.),15.05),
            dict(physicalReserveBytes=4*GIB,commitReserveBytes=4*GIB))
        self.assertEqual(old.validate(sample(15.),15.05),
            dict(physicalReserveBytes=8*GIB,commitReserveBytes=8*GIB))


if __name__=='__main__':
    import ctypes
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.GetCurrentProcess.restype=ctypes.c_void_p
    handle=kernel.GetCurrentProcess();mask=ctypes.c_size_t();system=ctypes.c_size_t()
    kernel.GetProcessAffinityMask.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_size_t),ctypes.POINTER(ctypes.c_size_t)]
    kernel.SetProcessAffinityMask.argtypes=[ctypes.c_void_p,ctypes.c_size_t]
    kernel.SetPriorityClass.argtypes=[ctypes.c_void_p,ctypes.c_uint]
    if not kernel.GetProcessAffinityMask(handle,ctypes.byref(mask),ctypes.byref(system)):
        raise OSError(ctypes.get_last_error(),'Test affinity read')
    if not kernel.SetProcessAffinityMask(handle,mask.value&-mask.value)or not kernel.SetPriorityClass(handle,0x4000):
        raise OSError(ctypes.get_last_error(),'CPU1 BelowNormal test scope')
    began=time.perf_counter();suite=unittest.defaultTestLoader.loadTestsFromTestCase(Tests)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    report=dict(testsRun=result.testsRun,failures=len(result.failures),errors=len(result.errors),
        seconds=time.perf_counter()-began,cpu1=True,belowNormal=True,nativeQueries=False,
        policySha256=hashlib.sha256((HERE/'cpu_qa_memory.py').read_bytes()).hexdigest(),
        testSha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (HERE/'POLICY_TESTS.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    raise SystemExit(0 if result.wasSuccessful()else 1)
