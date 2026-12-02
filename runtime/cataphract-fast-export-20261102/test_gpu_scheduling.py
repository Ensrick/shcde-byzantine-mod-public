"""Real supervisor with fake process/Job/GPU API and ordinary admission boundaries.

The exact lease type is retained; its already-tested scope/parent protocol is an
explicit double here. These controls execute Supervisor selection, held-proof
joins and START ordering. They grant no native/ordinary-profile acceptance.
"""
from pathlib import Path
import argparse,sys,types,hashlib,unittest
from copy import deepcopy
from unittest.mock import patch
PARSER=argparse.ArgumentParser()
PARSER.add_argument('--canonical-fast',required=True,type=Path)
PARSER.add_argument('--work-dir',required=True,type=Path)
ARGS,REST=PARSER.parse_known_args();sys.argv=[sys.argv[0],*REST]
FAST=ARGS.canonical_fast.resolve();ROOT=FAST.parents[1];HERE=Path(__file__).resolve().parent
HELPER=HERE/'gpu_process_priority.py'
sys.path.insert(0,str(FAST))
import test_supervise as legacy
import test_supervise_adaptive as base
from ordinary_resident_lease import OrdinaryResidentLease
subject=types.ModuleType('gpu_scheduling_tests');subject.__file__=str(FAST/'supervise.py')
exec(compile((HERE/'supervise.py').read_bytes(),subject.__file__,'exec'),subject.__dict__)
subject.WORK=ARGS.work_dir.resolve()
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
        self.calls=[];self.mode='valid';self.lease=None;self.authorized=False
    def select_idle(self):
        self.hold['gpuScheduling']['priorityClass']=0;self.save_hold()
        self.selected=deepcopy(self.hold['gpuScheduling'])
        lease=self.lease=object.__new__(OrdinaryResidentLease)
        lease.profile=types.SimpleNamespace(diagnostic=False)
        lease.descriptor=dict(scope=dict(path=str(self.root/'SCOPE.json'),bytes=1,sha256='b'*64))
        def selection(unused):return deepcopy(self.selected)
        def bind(current,pilot):current._pilot=pilot
        def before(current,child,job):
            self.assertFalse((self.root/'run/START').exists())
            bundle=current._pilot.ordinary_gpu_scheduling_proof()
            self.assertEqual(bundle['selection'],self.selected)
            self.calls.append(('ordinary-ready',False))
        def authorize(current):
            self.assertFalse((self.root/'run/START').exists())
            current._pilot.ordinary_gpu_scheduling_proof()
            self.authorized=True;self.calls.append(('ordinary-final',False))
            if self.mode=='authority-at-final':self.selected['helperSha256']='0'*64
        for name,fn in (('gpu_scheduling_selection',selection),('bind_pilot',bind),
                        ('permit_nested_parent',lambda unused:True),('before_start',before),
                        ('completed_prestart_validation',lambda unused:None),('authorize_start',authorize),
                        ('pulse',lambda *a,**k:None)):
            v=patch.object(OrdinaryResidentLease,name,fn,create=True);v.start();self.addCleanup(v.stop)
        self.boundary.startup['currentJob']=dict(inAnyJob=True,memoryLimitsKnown=True,limitFlags=0x2330)
        original_spawn=self.boundary.spawn
        def spawn(command,**kwargs):
            # Generic legacy boundary expects BREAKAWAY for any parent Job.
            # Ordinary inheritance forbids it; preserve its other real checks.
            held=self.boundary.startup['currentJob'];self.boundary.startup['currentJob']=dict(inAnyJob=False)
            try:return original_spawn(command,**kwargs)
            finally:self.boundary.startup['currentJob']=held
        self.boundary.spawn=spawn
    def supervisor(self,**changes):
        if self.lease is not None:changes.setdefault('ordinary_guardian',self.lease)
        pilot=base.ProductionAdaptiveSupervisorTests.supervisor(self,**changes);owner=self
        class Priority:
            def __init__(self,handle,pid,job):
                self.process,self.pid,self.job=handle,pid,job;self.priority=2
                self.identity=dict(pid=pid,creation_filetime=42,live=True)
            def proof(self):
                row=dict(priority_class=self.priority,pid=self.pid,process_handle=self.process,
                         job_handle=self.job,identity=dict(self.identity))
                if owner.mode=='wrong-pid':row['pid']+=1
                if owner.mode=='wrong-handle':row['process_handle']+=1
                if owner.mode=='wrong-job':row['job_handle']+=1
                if owner.mode=='wrong-identity':row['identity']['creation_filetime']+=1
                return row
            def set_below_normal(self):
                owner.calls.append(('set',(owner.root/'run/START').exists()))
                if owner.mode=='set-fails':raise OSError('unsupported setter')
                self.priority=1;return self.proof()
            def set_idle(self):
                owner.calls.append(('set-idle',(owner.root/'run/START').exists()))
                if owner.mode=='set-fails':raise OSError('unsupported setter')
                self.priority=1 if owner.mode=='wrong-set' else 0
                return self.proof()
            def query(self):
                started=(owner.root/'run/START').exists();owner.calls.append(('query',started))
                if not started and owner.authorized:owner.calls.append(('final-query',False))
                if not started and owner.mode=='pre-query-fails':raise OSError('preSTART query failure')
                if started and owner.mode=='changed':return dict(priority_class=2)
                if started and owner.mode=='query-fails':raise OSError('live query failure')
                return self.proof()
        v=patch.object(pilot._gpu_module,'GpuProcessPriority',Priority);v.start();self.addCleanup(v.stop)
        return pilot
    def test_set_before_start_and_runtime_readback(self):
        d=self.run_case();self.assertEqual(d['state'],'EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED');self.assertEqual(self.calls[0],('set',False));self.assertIn(('query',True),self.calls);self.assert_retired(d)
        self.assertNotIn('gpuScheduling',d['startToken']);self.assertNotIn('gpuSchedulingProof',d['startToken'])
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
    def test_idle_without_exact_ordinary_lease_refuses_before_probe(self):
        self.hold['gpuScheduling']['priorityClass']=0;self.save_hold()
        with self.assertRaisesRegex(ValueError,'exact matching ordinary'):self.supervisor()
        self.assert_before_probe();self.assertEqual(self.calls,[])
    def test_idle_actual_child_set_precedes_ready_and_final_proof_precedes_start(self):
        self.select_idle();d=self.run_case();self.assertEqual(d['state'],'EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED')
        self.assertEqual(self.calls[0],('set-idle',False))
        self.assertLess(self.calls.index(('ordinary-ready',False)),self.calls.index(('ordinary-final',False)))
        self.assertIn(('final-query',False),self.calls)
        token=d['startToken'];self.assertEqual(token['gpuScheduling'],self.selected)
        proof=token['gpuSchedulingProof'];self.assertEqual(proof['priority_class'],0)
        self.assertEqual(proof['pid'],self.boundary.child.pid)
        self.assertEqual(proof['identity'],dict(pid=self.boundary.child.pid,creation_filetime=42,live=True))
        self.assertEqual(proof['scope'],self.lease.descriptor['scope'])
        self.assertLessEqual(proof['measuredAt'],self.boundary.now);self.assert_retired(d)
    def test_idle_wrong_set_or_foreign_proof_cannot_issue_start(self):
        # Each actual run owns a fresh test fixture; cover all proof joins at the
        # real Supervisor seam rather than trusting a copied receipt validator.
        self.select_idle();self.mode='wrong-set';d=self.run_case()
        self.assertFalse(d['startedTokenIssued']);self.assert_retired(d)
    def test_idle_setter_failure_cannot_issue_start(self):
        self.select_idle();self.mode='set-fails';d=self.run_case()
        self.assertFalse(d['startedTokenIssued']);self.assertIn('unsupported setter',d['error']);self.assert_retired(d)
    def test_idle_prestart_query_failure_cannot_issue_start(self):
        self.select_idle();self.mode='pre-query-fails';d=self.run_case()
        self.assertFalse(d['startedTokenIssued']);self.assertIn('preSTART query failure',d['error']);self.assert_retired(d)
    def test_idle_wrong_pid_proof_cannot_issue_start(self):
        self.select_idle();self.mode='wrong-pid';d=self.run_case()
        self.assertFalse(d['startedTokenIssued']);self.assertIn('different child or Job',d['error']);self.assert_retired(d)
    def test_idle_wrong_handle_proof_cannot_issue_start(self):
        self.select_idle();self.mode='wrong-handle';d=self.run_case()
        self.assertFalse(d['startedTokenIssued']);self.assertIn('different child or Job',d['error']);self.assert_retired(d)
    def test_idle_wrong_job_proof_cannot_issue_start(self):
        self.select_idle();self.mode='wrong-job';d=self.run_case()
        self.assertFalse(d['startedTokenIssued']);self.assertIn('different child or Job',d['error']);self.assert_retired(d)
    def test_idle_reused_identity_proof_cannot_issue_start(self):
        self.select_idle();self.mode='wrong-identity';d=self.run_case()
        self.assertFalse(d['startedTokenIssued']);self.assertIn('different child or Job',d['error']);self.assert_retired(d)
    def test_idle_authority_change_at_final_admission_prevents_start(self):
        self.select_idle();self.mode='authority-at-final';d=self.run_case()
        self.assertFalse(d['startedTokenIssued']);self.assertIn('authority changed',d['error'])
        self.assertFalse((self.root/'run/START.pending').exists());self.assert_retired(d)
    def test_idle_selection_and_lease_binding_are_immutable(self):
        self.select_idle();pilot=self.supervisor()
        self.lease.descriptor['scope']['sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'scope changed'):pilot.validate_work_envelope()
        self.assert_before_probe()
    def test_idle_live_priority_change_uses_existing_owned_cleanup(self):
        self.select_idle();self.mode='changed';d=self.run_case()
        self.assertTrue(d['startedTokenIssued']);self.assertEqual(d['state'],'FAILED')
        self.assertIn('priority changed',d['error']);self.assert_retired(d)
if __name__=='__main__':unittest.main()
