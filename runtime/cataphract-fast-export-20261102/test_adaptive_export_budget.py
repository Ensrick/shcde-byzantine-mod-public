"""Source-only role budget controls; no real Job, process or allocations.

Existing supervisor/authority fixtures execute real control code. Only bank
source admission and process/Job telemetry are named fake boundaries.
"""
from dataclasses import asdict
import inspect
import json
from pathlib import Path
import sys
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import adaptive_memory as memory
import work_envelope as envelope
import action_pilot as cap
import action_export as worker
import supervise as supervisor
import test_action_pilot as cap_fixtures
import test_supervise as legacy
import test_supervise_adaptive as sup_fixtures

cap_fixtures.subject=cap
legacy.subject=sup_fixtures.subject=supervisor
GIB=2**30
POLICY_SOURCE_PATH=Path(memory.__file__)


def record(stage,budget=None):
    policy=envelope.STAGES[stage]
    value=dict(schema=policy.schema,stage=stage,maxJobBytes=policy.max_job if budget is None else budget,
        maxResidentBytes=policy.max_resident,maxTimeoutSeconds=policy.max_timeout,blenderThreads=policy.threads,
        allowedWorkers=[dict(path=next(iter(policy.workers)),sha256='a'*64)])
    if policy.allocation_log:value['cyclesAllocationLog']=True
    return value


class BudgetTests(unittest.TestCase):
    def test_only_export_profile_changes_and_all_other_stage_budgets_stay_exact(self):
        expected={'tiny-cpu-api':GIB//2,'tiny-gpu-api':4*GIB,'actor-single-film':21*GIB//4,
            'actor-single-phase':21*GIB//4,'actor-transport-control':21*GIB//4,
            'actor-repeat-control':21*GIB//4,'actor-composition-qa':GIB//2,'adaptive-cpu-control':GIB//8,
            'adaptive-export-phase':6*GIB}
        self.assertEqual({k:v.max_job for k,v in envelope.STAGES.items()},expected)
        for stage,maximum in expected.items():
            hold=dict(schema='cat-export-resource-safety-hold/1',active=False,workEnvelope=record(stage))
            auth=envelope.WorkEnvelope.from_hold(hold);auth.validate_job(maximum)
            with self.subTest(stage=stage),self.assertRaises(ValueError):auth.validate_job(maximum+1)
            if stage!='adaptive-export-phase':
                hold['workEnvelope']['maxJobBytes']=6*GIB
                with self.subTest(stage=stage),self.assertRaises(ValueError):envelope.WorkEnvelope.from_hold(hold)

    def test_explicit_six_policy_retains_legacy_default_and_every_desktop_threshold(self):
        self.assertEqual(inspect.signature(memory.MemoryObservation).parameters['job_limit_bytes'].default,21*GIB//4)
        self.assertEqual(inspect.signature(memory.MemoryObservation.from_probe).parameters['job_limit_bytes'].default,21*GIB//4)
        settings=asdict(memory.AdaptiveMemorySettings())
        self.assertEqual([settings[k]for k in ('physical_critical_bytes','physical_pause_bytes','physical_resume_bytes',
            'commit_critical_bytes','commit_pause_bytes','commit_resume_bytes','burst_margin_bytes')],
            [2*GIB,4*GIB,11*GIB//2,2*GIB,4*GIB,11*GIB//2,GIB//4])
        self.assertEqual(settings['recovery_dwell_seconds'],2.)
        def observation(free=int(6.09*GIB),private=21*GIB//4+2**21,limit=6*GIB):
            commit=int(23.45*GIB)
            return memory.MemoryObservation(32*GIB,free,64*GIB,commit,64*GIB,commit,64*GIB-commit,
                10.,.01,int(3.19*GIB),private,10.,limit)
        decision=memory.AdaptiveMemoryPolicy().decide(observation(),memory.BoundedMemoryRequest(3*GIB,0),10.1)
        self.assertTrue(decision.allowed)
        for changed in (dict(free=2*GIB-1),dict(private=6*GIB+1)):
            self.assertTrue(memory.AdaptiveMemoryPolicy().decide(observation(**changed),
                memory.BoundedMemoryRequest(3*GIB,0),10.1).fatal)
        with self.assertRaises(ValueError):observation(limit=6*GIB+1)
        with self.assertRaises(ValueError):memory.BoundedMemoryRequest(0,6*GIB+1)

    def test_legacy_cap_rejects_six_while_cooperative_budget_must_equal_six(self):
        entry=cap_fixtures.Tests('test_existing_foreign_renderer_guard_remains_active');entry.setUp()
        self.addCleanup(entry.doCleanups)
        ordinary=entry.capability()
        with self.assertRaisesRegex(ValueError,'role Job/time bound'):
            ordinary.validate(entry.run,cap.WORKER,ordinary.args,6*GIB,30.)
        adaptive=entry.capability(cooperative_memory=True)
        for budget in (21*GIB//4,6*GIB+1,True):
            with self.subTest(budget=budget),self.assertRaisesRegex(ValueError,'Exact adaptive-export6GiB'):
                adaptive.validate(entry.run,cap.WORKER,adaptive.args,budget,300.)
        self.assertEqual(cap.MAX_JOB_BYTES,21*GIB//4);self.assertEqual(entry.boundary.spawned,0)

    def test_cli_defaults_are_legacy_five_point_two_five_and_explicit_cooperative_six(self):
        entry=cap_fixtures.Tests('test_existing_foreign_renderer_guard_remains_active');entry.setUp()
        self.addCleanup(entry.doCleanups);calls=[]
        class Pilot:
            def __init__(self,*args,**kwargs):calls.append(kwargs)
            def run_pilot(self):return dict(state='EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED',reason=None,bankWriter=True)
        args=[]
        for name,path in dict(run_root=entry.run,bank=entry.bank,out=entry.run/'numeric',scratch=entry.bank.parent/'scratch',
            cache=entry.cache,dll=entry.dll,build_manifest=entry.build,python=sys.executable).items():
            args+=['--'+name.replace('_','-'),str(path)]
        args+=['--source-ref','a'*40,'--action','mace_rest','--max-phases','1']
        with patch.dict(sys.modules,supervise=NS(PilotSupervisor=Pilot)),patch('builtins.print'):
            self.assertEqual(cap.main(args),0);self.assertEqual(cap.main(args+['--cooperative-memory']),0)
        self.assertEqual([v['job_gib']for v in calls],[5.25,6.])
        self.assertEqual([v['timeout']for v in calls],[600.,300.])

    def test_supervisor_six_is_uniform_through_fake_job_start_and_retirement(self):
        entry=sup_fixtures.ProductionAdaptiveSupervisorTests('test_exact_production_role_uses_small_bootstrap_below_old_static_admission')
        entry.setUp();self.addCleanup(entry.doCleanups)
        entry.hold['workEnvelope']['maxJobBytes']=6*GIB
        entry.hold['adaptiveMemory']['policySha256']=supervisor.hashlib.sha256(POLICY_SOURCE_PATH.read_bytes()).hexdigest()
        entry.save_hold()
        def admission(instance,run,path,args,budget,timeout):
            self.assertIs(instance,entry.cap);self.assertEqual((budget,timeout),(6*GIB,300.))
            self.assertFalse((entry.root/'run/START').exists());return dict(sha256='a'*64)
        with patch.object(cap.FiniteBankCapability,'validate',admission),\
             patch.object(supervisor,'ADAPTIVE_POLICY_PATH',POLICY_SOURCE_PATH):
            with self.assertRaises(ValueError):entry.supervisor(job_gib=5.25)
            result=entry.run_case(job_gib=6.)
        self.assertEqual(result['state'],'EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED');entry.assert_retired(result)
        self.assertEqual([result[k]for k in ('hardJobCommitLimitBytes',)],[6*GIB])
        self.assertEqual(result['startToken']['jobCommitLimitBytes'],6*GIB)
        self.assertEqual(result['jobBeforeStart']['limitBytes'],6*GIB)
        self.assertEqual(result['finalJob']['limitBytes'],6*GIB)
        self.assertEqual((result['blenderThreads'],result['timeoutSeconds'],result['admissionResidentEstimateBytes']),(2,300.,3*GIB))
        self.assertEqual(worker.ADAPTIVE_JOB_BYTES,6*GIB)

    def test_retired_cooperative_proof_accepts_only_exact_six_and_rejects_stale_cap(self):
        bank=cap.PILOT_BANKS/'budget-proof-fixture';out=cap.WORK/'budget-proof-fixture/worker'
        report=dict(schema='cat-fast-pilot-supervision/1',pid=123,exitCode=0,ownedJobCloseCompleted=True,
            error=None,cleanupErrors=[],state='EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED',reason=None,
            bankWriter=True,workerRuntime='blender',blenderThreads=2,hardJobCommitLimitBytes=6*GIB,
            workEnvelope=dict(stage='adaptive-export-phase'),
            argv=['blender',str(cap.WORKER),'--source-ref','a'*40,'--bank',str(bank),'--action','lance_walk',
                '--max-phases','1','--out',str(out),'--cooperative-memory'],
            sources=[dict(path=str(path),bytes=1,sha256='b'*64)for path in (cap.WORKER,cap.HERE/'supervise.py')])
        reads=[]
        def source(path,ref):reads.append(path);return dict(bytes=1,sha256='b'*64)
        self.assertEqual(cap.ClosedFastCheckpoint._retired(report,'a'*40,bank,'lance_walk',source),out)
        self.assertEqual(len(reads),2)
        for budget in (21*GIB//4,6*GIB+1,True):
            with self.subTest(budget=budget),self.assertRaisesRegex(ValueError,'supervisor role'):
                cap.ClosedFastCheckpoint._retired(dict(report,hardJobCommitLimitBytes=budget),
                    'a'*40,bank,'lance_walk',source)
        self.assertEqual(len(reads),2)
