"""Real W supervisor with fake process/Job/GPU API boundaries."""
from pathlib import Path
import sys,types,hashlib,unittest
from unittest.mock import patch
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'runtime/cataphract-fast-export-20261102').is_dir())
FAST=ROOT/'runtime/cataphract-fast-export-20261102';HERE=Path(__file__).resolve().parent
HELPER=(FAST/'gpu_process_priority.py' if HERE==FAST else
    ROOT/'_work/cataphract-fast-export-20261102/gpu_priority_source/gpu_process_priority.py')
sys.path.insert(0,str(FAST))
import test_supervise as legacy
import test_supervise_adaptive as base
subject=types.ModuleType('gpu_scheduling_tests');subject.__file__=str(FAST/'supervise.py')
exec(compile((HERE/'supervise.py').read_bytes(),subject.__file__,'exec'),subject.__dict__)
base.subject=legacy.subject=subject
class Tests(unittest.TestCase):
    save_hold=base.ProductionAdaptiveSupervisorTests.save_hold
    assert_before_probe=base.ProductionAdaptiveSupervisorTests.assert_before_probe
    assert_retired=base.ProductionAdaptiveSupervisorTests.assert_retired
    run_case=base.ProductionAdaptiveSupervisorTests.run_case
    def setUp(self):
        base.ProductionAdaptiveSupervisorTests.setUp(self)
        self.helper=self.root/'gpu_helper.py';self.helper.write_bytes(HELPER.read_bytes())
        v=patch.object(subject,'GPU_PRIORITY_PATH',self.helper);v.start();self.addCleanup(v.stop)
        self.hold['gpuScheduling']=dict(schema='cat-owned-gpu-scheduling/1',priorityClass=1,helperSha256=hashlib.sha256(self.helper.read_bytes()).hexdigest());self.save_hold()
        self.calls=[];self.mode='valid'
    def supervisor(self,**changes):
        pilot=base.ProductionAdaptiveSupervisorTests.supervisor(self,**changes);owner=self
        class Priority:
            def __init__(self,handle,pid,job):self.pid=pid
            def set_below_normal(self):
                owner.calls.append(('set',(owner.root/'run/START').exists()))
                if owner.mode=='set-fails':raise OSError('unsupported setter')
                return dict(priority_class=1,pid=self.pid)
            def query(self):
                started=(owner.root/'run/START').exists();owner.calls.append(('query',started))
                if started and owner.mode=='changed':return dict(priority_class=2)
                if started and owner.mode=='query-fails':raise OSError('live query failure')
                return dict(priority_class=1,pid=self.pid)
        v=patch.object(pilot._gpu_module,'GpuProcessPriority',Priority);v.start();self.addCleanup(v.stop)
        return pilot
    def test_set_before_start_and_runtime_readback(self):
        d=self.run_case();self.assertEqual(d['state'],'EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED');self.assertEqual(self.calls[0],('set',False));self.assertIn(('query',True),self.calls);self.assert_retired(d)
    def test_unsupported_set_refuses_before_start(self):
        self.mode='set-fails';d=self.run_case();self.assertFalse(d['startedTokenIssued']);self.assertIn('unsupported setter',d['error']);self.assert_retired(d)
    def test_changed_live_priority_stops(self):
        self.mode='changed';d=self.run_case();self.assertTrue(d['startedTokenIssued']);self.assertEqual(d['state'],'FAILED');self.assertIn('priority changed',d['error']);self.assert_retired(d)
    def test_live_query_failure_stops(self):
        self.mode='query-fails';d=self.run_case();self.assertEqual(d['state'],'FAILED');self.assertIn('live query failure',d['error']);self.assert_retired(d)
    def test_wrong_priority_type_refuses_before_probe(self):
        self.hold['gpuScheduling']['priorityClass']=True;self.save_hold()
        with self.assertRaises(ValueError):self.supervisor()
        self.assertEqual(self.calls,[])
    def test_changed_helper_and_disappearing_config_refuse(self):
        pilot=self.supervisor();self.helper.write_bytes(b'changed')
        with self.assertRaises(ValueError):pilot.validate_work_envelope()
        self.helper.write_bytes(HELPER.read_bytes());self.hold.pop('gpuScheduling');self.save_hold()
        with self.assertRaises(ValueError):pilot.validate_work_envelope()
    def test_off_selection_cannot_activate_during_runtime(self):
        selected=self.hold.pop('gpuScheduling');self.save_hold()
        pilot=base.ProductionAdaptiveSupervisorTests.supervisor(self)
        self.hold['gpuScheduling']=selected;self.save_hold()
        with self.assertRaisesRegex(ValueError,'cannot activate'):pilot.validate_work_envelope()  # First gate in runtime reason().
        self.assertIsNone(pilot._gpu_process);self.assertEqual(self.calls,[])
    def test_exit_race_requires_normal_parent_proof_without_priority_credit(self):
        pilot=self.supervisor();child=types.SimpleNamespace(poll=lambda:None)
        class Exits:
            def query(self):child.poll=lambda:0;raise OSError('exited during query')
        pilot._gpu_process=Exits();pilot._check_gpu_scheduling(child)
        self.assertEqual(pilot._gpu_record['verifiedReadbacks'],0);self.assertIn('exited during query',pilot._gpu_record['postExitQueryError'])
if __name__=='__main__':unittest.main()
