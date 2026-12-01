"""Authored W resident activation controls; every process/GPU call is fake.

Existing role/pressure/Job lifecycle fixtures execute the actual supervisor.
The restart test uses real Writer/index/prefix/proof files from the maintained
capability fixture. It does not prove an actor, scheduling or performance.
"""
import hashlib
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'runtime/cataphract-fast-export-20261102/action_pilot.py').is_file())
FAST=ROOT/'runtime/cataphract-fast-export-20261102'
sys.path.insert(0,str(FAST))
import test_action_pilot as cap_fixtures
import test_resident_capability as proof_fixtures
import test_resident_action as worker_fixtures
import test_supervise_adaptive as sup_fixtures
import test_supervise as legacy

cap=cap_fixtures.load('action_pilot',HERE/'action_pilot.py',FAST/'action_pilot.py')
cap_fixtures.subject=proof_fixtures.subject=cap
worker=cap_fixtures.load('resident_activation_worker',HERE/'action_export.py',FAST/'action_export.py')
worker_fixtures.subject=worker
subject=cap_fixtures.load('resident_activation_supervise',HERE/'supervise.py',FAST/'supervise.py')
sup_fixtures.subject=legacy.subject=subject


class SupervisionTests(unittest.TestCase):
    def setUp(self):
        self.base=sup_fixtures.ProductionAdaptiveSupervisorTests('test_exact_production_role_uses_small_bootstrap_below_old_static_admission')
        self.base.setUp();self.addCleanup(self.base.doCleanups)

    def resident(self,requested=2,ceiling=2):
        window=cap.ResidentWindow('lance_walk',requested)
        self.base.cap.action='lance_walk';self.base.cap.maximum=requested;self.base.cap.resident_window=window
        self.base.cap.args=('--cooperative-memory','--max-phases',str(requested),'--resident-phase-commits')
        self.base.hold['residentWindow']=dict(action='lance_walk',maxPhases=ceiling);self.base.save_hold()
        return window

    def test_two_phase_and_narrow_remaining_one_use_same_bound_and_default_gpu_off(self):
        for requested in (2,1):
            with self.subTest(requested=requested):
                self.resident(requested)
                pilot=self.base.supervisor()
                # Exercise the submitted worker arguments and declared capability,
                # not the internal shape of the supervisor's source-identity tuple.
                self.assertEqual(pilot.args,['--cooperative-memory','--max-phases',str(requested),'--resident-phase-commits'])
                self.assertEqual(pilot.bank_capability.resident_window.record,dict(action='lance_walk',maxPhases=requested))
                self.assertEqual(self.base.hold['residentWindow'],dict(action='lance_walk',maxPhases=2))
                self.assertIsNone(pilot._gpu_process)
        result=self.base.run_case()
        self.assertEqual(result['state'],'EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED')
        self.assertTrue(result['startedTokenIssued']);self.base.assert_retired(result)
        self.assertEqual(result['argv'].count('--max-phases'),1)
        self.assertEqual(result['argv'][result['argv'].index('--max-phases')+1],'1')
        self.assertEqual(result['argv'].count('--resident-phase-commits'),1)
        self.assertEqual(result['hardJobCommitLimitBytes'],6*2**30)
        self.assertEqual(result['adaptiveMemory']['commitAccounting'],'job-member-current-private-sum')

    def test_ceiling_expansion_runtime_selection_drift_and_untyped_window_refuse(self):
        self.resident();pilot=self.base.supervisor()
        self.base.hold['residentWindow']['maxPhases']=3;self.base.save_hold()
        with self.assertRaisesRegex(ValueError,'cannot change during a session'):pilot.validate_work_envelope()
        self.base.hold['residentWindow']['maxPhases']=2;self.base.save_hold()
        self.base.cap.resident_window=dict(action='lance_walk',maxPhases=2)
        with self.assertRaisesRegex(ValueError,'typed resident'):pilot.validate_work_envelope()
        self.base.assert_before_probe()

    def test_request_above_ceiling_or_bool_bound_refuses_before_probe(self):
        for maximum in (1,True):
            with self.subTest(maximum=maximum):
                self.resident(requested=2,ceiling=maximum)
                with self.assertRaises(ValueError):self.base.supervisor()
        self.base.assert_before_probe()

    def test_optional_gpu_one_is_still_set_only_before_start_for_resident_worker(self):
        self.resident();helper=FAST/'gpu_process_priority.py'
        self.base.hold['gpuScheduling']=dict(schema='cat-owned-gpu-scheduling/1',priorityClass=1,
            helperSha256=hashlib.sha256(helper.read_bytes()).hexdigest());self.base.save_hold()
        pilot=self.base.supervisor();events=[];root=self.base.root
        class Priority:
            def __init__(self,*args):pass
            def set_below_normal(self):events.append(('set',(root/'run/START').exists()));return dict(priority_class=1)
            def query(self):events.append(('query',(root/'run/START').exists()));return dict(priority_class=1)
        with patch.object(pilot._gpu_module,'GpuProcessPriority',Priority):result=pilot.run_pilot()
        self.assertEqual(events[0],('set',False));self.assertIn(('query',True),events)
        self.assertEqual(result['state'],'EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED');self.base.assert_retired(result)

    def test_positive_prefix_ack_is_only_yield_after_real_protocol_and_fake_retirement(self):
        self.resident();self.base.boundary.runtime_available=3*2**30
        checkpoint=dict(path=str(self.base.root/'progress.json'),bytes=2,sha256=hashlib.sha256(b'{}').hexdigest())
        def positive(value):
            value['checkpoint']=checkpoint
            raw=json.dumps(dict(cleanup_report=value['cleanup_report'],checkpoint=checkpoint),allow_nan=False,
                separators=(',',':')).encode()
            value['proof_sha256']=hashlib.sha256(raw).hexdigest()
        self.base.boundary.ack_edit=positive;result=self.base.run_case()
        self.assertEqual(result['state'],'YIELDED_FOR_MEMORY');self.base.assert_retired(result)
        self.assertEqual(result['adaptiveMemory']['acknowledgment']['checkpoint'],checkpoint)
        self.assertNotIn('completed_phases',result)  # Parent shared proof owns credit.


class CeilingTests(unittest.TestCase):
    def test_worker_accepts_narrow_actual_descriptor_and_rejects_changed_bound_after_start(self):
        entry=worker_fixtures.ResidentTests('test_resident_mode_requires_cooperative_gate_and_exact_bool')
        entry.setUp();self.addCleanup(entry.doCleanups)
        hold,calls,safety=worker_fixtures.fixture.AdaptiveTests.factor_authority(entry)
        hold['residentWindow']=dict(action=entry.item['action'],maxPhases=2)
        with patch.dict(os.environ,{'CYCLES_CONCURRENT_STATES_FACTOR':'0.25'}),\
             patch.dict(sys.modules,resource_safety=safety):
            self.assertEqual(worker.authorize_cooperative_memory(resident_phase_commits=True,
                action=entry.item['action'],max_phases=1),hold['residentWindow'])
            with self.assertRaises(RuntimeError):worker.authorize_cooperative_memory(resident_phase_commits=True,
                action=entry.item['action'],max_phases=3)
        args=entry.cli()+['--resident-phase-commits'];args[args.index('--max-phases')+1]='1'
        def changed(path):hold['residentWindow']['maxPhases']=3
        with patch.dict(os.environ,{'CYCLES_CONCURRENT_STATES_FACTOR':'0.25'}),\
             patch.dict(sys.modules,resource_safety=safety,material_probe=NS(await_start=changed)):
            with self.assertRaisesRegex(RuntimeError,'ceiling changed after initial'):worker.main(args)
        self.assertFalse(entry.bank.exists());self.assertEqual(entry.captures,[])

    def test_prior_actual_two_proof_resumes_actual_one_only_under_latched_bound_two(self):
        entry=proof_fixtures.ResidentCapabilityTests('test_true_two_phase_end_mints_only_after_process_and_job_closure')
        entry.setUp();self.addCleanup(entry.doCleanups)
        f=entry.closed(done=1,maximum=2,yielded=True);proof=entry.mint(f)
        narrow=cap.ResidentWindow('mace_rest',1);bound=cap.ResidentWindow('mace_rest',2)
        with self.assertRaisesRegex(ValueError,'bounded resident proof acceptance'):entry.load(proof,narrow)
        value=entry.base.capability(cooperative_memory=True,max_phases=1,resident_window=narrow,
            closed_checkpoint_proof=proof,verify_source=entry.source)
        envelope=NS(profile=NS(schema='cat-adaptive-export-phase-work-envelope/1'),validate_pilot=lambda *a,**k:None)
        with patch.object(cap.resource_safety,'require_released_hold',return_value=dict(residentWindow=bound.record)),\
             patch.object(cap.resource_safety,'load_work_envelope',return_value=envelope):
            body=value.validate(entry.base.run,cap.WORKER,value.args,cap.ADAPTIVE_EXPORT_JOB_BYTES,30.)
        self.assertEqual(body['resident_window'],narrow.record)
        self.assertEqual(body['resident_window_ceiling'],bound.record)
        self.assertEqual((body['bank_proof']['phase_begin'],body['bank_proof']['phase_end']),(1,2))
        self.assertEqual(value.args[value.args.index('--max-phases')+1],'1')
        self.assertEqual(cap.ResidentWindow.read(body['resident_window']).max_phases,1)


if __name__=='__main__':unittest.main()
