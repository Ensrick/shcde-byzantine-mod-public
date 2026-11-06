"""Real staged parser/supervisor/protocol; fake host, child, Job and worker.

No Blender, renderer, native asset, OS memory probe or owned Job is launched.
"""
from copy import deepcopy
from contextlib import ExitStack
import ctypes
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import time
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=next(path for path in HERE.parents if (path/'runtime/cataphract-fast-export-20261102/supervise.py').is_file())
FAST=ROOT/'runtime/cataphract-fast-export-20261102'
sys.path.insert(0,str(FAST))
import work_envelope as original_envelope
import test_supervise as old_tests
import test_supervise_adaptive as fixtures
BASELINE='--baseline' in sys.argv
if BASELINE:sys.argv.remove('--baseline')

def load(name):
    path=(FAST if BASELINE else HERE)/(name+'.py')
    spec=importlib.util.spec_from_file_location('same_film_candidate_'+name,FAST/(name+'.py'))
    value=importlib.util.module_from_spec(spec);sys.modules[spec.name]=value
    exec(compile(path.read_bytes(),str(FAST/(name+'.py')),'exec'),value.__dict__)
    return value

envelope=load('work_envelope');subject=load('supervise')
GIB=2**30
WORKER='runtime/cataphract-fast-export-20261102/actor_same_film_probe.py'


class SameFilmTests(unittest.TestCase):
    save_hold=fixtures.AdaptiveSupervisorTests.save_hold
    assert_before_probe=fixtures.AdaptiveSupervisorTests.assert_before_probe
    assert_retired=fixtures.AdaptiveSupervisorTests.assert_retired
    run_case=fixtures.AdaptiveSupervisorTests.run_case
    def setUp(self):
        aliases=ExitStack();self.addCleanup(aliases.close)
        aliases.enter_context(patch.object(old_tests,'subject',subject))
        aliases.enter_context(patch.object(fixtures,'subject',subject))
        aliases.enter_context(patch.object(subject.resource_safety,'WorkEnvelope',envelope.WorkEnvelope))
        fixtures.AdaptiveSupervisorTests.setUp(self)
        self.worker=self.root/WORKER;self.worker.write_text('# Explicit fake worker; never executed.\n')
        self.hold['workEnvelope']=dict(schema='cat-adaptive-same-film-control-work-envelope/1',
            stage='adaptive-same-film-control',maxJobBytes=6*GIB,maxResidentBytes=3*GIB,
            maxTimeoutSeconds=300.,blenderThreads=2,cyclesAllocationLog=True,
            allowedWorkers=[dict(path=WORKER,sha256=hashlib.sha256(self.worker.read_bytes()).hexdigest())])
        self.hold['cyclesConcurrentStatesFactor']='0.25';self.save_hold()
        self.args=('--source-ref','a'*40,'--out',str(self.root/'run/worker'),'--scratch',str(self.root/'scratch'))
    def supervisor(self,**changes):
        options=dict(job_gib=6.,resident_gib=3.,timeout=300.,blender_threads=2,
            cycles_allocation_log=True,worker_args=self.args)
        options.update(changes)
        return fixtures.AdaptiveSupervisorTests.supervisor(self,**options)

    def test_ten_gib_host_admits_exact_fixed_role_via_existing_small_bootstrap(self):
        self.boundary.available=10*GIB
        result=self.run_case()
        self.assertEqual(result['state'],'EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED')
        self.assertEqual((result['hardJobCommitLimitBytes'],result['admissionResidentEstimateBytes'],result['timeoutSeconds']),
                         (6*GIB,3*GIB,300.))
        self.assertEqual(result['admissionPhysicalRequirementBytes'],4*GIB+GIB//2)
        self.assertEqual(result['admissionCommitRequirementBytes'],4*GIB+GIB//2)
        self.assertEqual(result['adaptiveMemory']['cleanupGraceSeconds'],60.)
        self.assertEqual(result['preStartAdmission']['physicalCreditBytes'],0)
        self.assertFalse(result['bankWriter']);self.assertFalse(result['adaptiveYielded'])
        self.assert_retired(result)

    def test_new_role_default_off_wrong_caps_flags_and_export_arguments_refuse_before_probe(self):
        for change in (dict(adaptive_memory=False),dict(job_gib=6.+1/GIB),dict(resident_gib=3.+1/GIB),
                dict(timeout=300.1),dict(blender_threads=1),dict(cycles_allocation_log=False),
                dict(physical_prestart_credit=True),dict(bank_capability=object()),
                dict(worker_args=self.args+('--resident-phase-commits',)),
                dict(worker_args=self.args+('--max-phases','1')),dict(worker_args=self.args+('--bank','bad')),
                dict(worker_args=('--source-ref','bad','--out','out','--scratch','scratch'))):
            with self.subTest(change=change),self.assertRaises(ValueError):self.supervisor(**change)
            self.assert_before_probe()
        self.hold['residentWindow']=dict(action='lance_walk',maxPhases=2);self.save_hold()
        with self.assertRaises(ValueError):self.supervisor()
        self.assert_before_probe()

    def test_worker_hash_factor_and_helper_authority_are_renewed(self):
        pilot=self.supervisor()
        for factor in ('0.5',None,.25):
            self.hold['cyclesConcurrentStatesFactor']=factor;self.save_hold()
            with self.subTest(factor=factor),self.assertRaises(ValueError):pilot.validate_work_envelope()
        self.hold['cyclesConcurrentStatesFactor']='0.25';self.save_hold()
        pilot.args[-1]+='_changed'
        with self.assertRaisesRegex(ValueError,'identities cannot change'):pilot.validate_work_envelope()
        pilot.args=list(self.args)
        self.hold['adaptiveMemory']['policySha256']='0'*64;self.save_hold()
        with self.assertRaises(ValueError):pilot.validate_work_envelope()
        self.hold['adaptiveMemory']['policySha256']=hashlib.sha256((FAST/'adaptive_memory.py').read_bytes()).hexdigest();self.save_hold()
        self.worker.write_text('# Changed after authority snapshot.\n')
        with self.assertRaises(ValueError):pilot.validate_work_envelope()
        self.assert_before_probe()

    def test_valid_generic_ack_has_no_checkpoint_or_phase_credit_and_requires_retirement(self):
        self.boundary.runtime_available=7*GIB//2
        result=self.run_case()
        self.assertEqual(result['state'],'YIELDED_FOR_MEMORY')
        self.assertIsNone(result['adaptiveMemory']['acknowledgment']['checkpoint'])
        self.assertNotIn('parentCompletionProofRequired',result)
        self.assertFalse(result['bankWriter']);self.assert_retired(result)

    def test_requested_clean_exit_without_ack_is_fatal_not_export_pending_proof(self):
        self.boundary.runtime_available=7*GIB//2;self.boundary.ack_mode='exit_without_ack'
        result=self.run_case()
        self.assertEqual(result['state'],'FAILED');self.assertFalse(result['adaptiveYielded'])
        self.assertIn('cleanup acknowledgment missing',result['error'])
        self.assertNotIn('parentCompletionProofRequired',result);self.assert_retired(result)

    def test_checkpoint_bearing_ack_is_refused_even_with_valid_digest(self):
        def checkpoint(value):
            value['checkpoint']=dict(provisional=True,phase=1)
            raw=json.dumps(dict(cleanup_report=value['cleanup_report'],checkpoint=value['checkpoint']),allow_nan=False,separators=(',',':')).encode()
            value['proof_sha256']=hashlib.sha256(raw).hexdigest()
        self.boundary.runtime_available=7*GIB//2;self.boundary.ack_edit=checkpoint
        result=self.run_case();self.assertEqual(result['state'],'FAILED')
        self.assertIn('Invalid or foreign adaptive cleanup acknowledgment',result['error'])
        self.assertFalse(result['adaptiveYielded']);self.assert_retired(result)

    def test_retained_temporary_ack_refuses_yield(self):
        self.boundary.runtime_available=7*GIB//2
        self.boundary.ack_edit=lambda value:(self.root/'run/.MEMORY_QUIESCED.tmp').write_text('retained')
        result=self.run_case();self.assertEqual(result['state'],'FAILED')
        self.assertIn('incomplete adaptive acknowledgment',result['error'])
        self.assertFalse(result['adaptiveYielded']);self.assert_retired(result)

    def test_unrequested_orphan_temporary_ack_refuses_natural_completion(self):
        self.boundary.runtime_hook=lambda:(self.root/'run/.MEMORY_QUIESCED.tmp').write_text('retained')
        result=self.run_case();self.assertEqual(result['state'],'FAILED')
        self.assertIn('incomplete adaptive acknowledgment',result['error'])
        self.assertFalse(result['adaptiveYielded']);self.assert_retired(result)

    def test_owned_stop_remains_fatal(self):
        self.boundary.runtime_hook=lambda:(self.root/'run/STOP').write_text('owned STOP')
        result=self.run_case()
        self.assertEqual((result['state'],result['reason']),('STOPPED_BY_GUARD','owned-stop'))
        self.assertFalse(result['adaptiveYielded']);self.assert_retired(result)

    def test_new_role_critical_pressure_remains_fatal(self):
        self.boundary.runtime_available=GIB
        result=self.run_case()
        self.assertEqual(result['state'],'STOPPED_BY_GUARD')
        self.assertEqual(result['reason'],'adaptive-critical: critical-pressure-or-job-cap')
        self.assertFalse(result['adaptiveYielded']);self.assert_retired(result)

    def test_new_role_stale_telemetry_remains_fatal(self):
        self.boundary.runtime_stale=True
        result=self.run_case()
        self.assertNotEqual(result['state'],'YIELDED_FOR_MEMORY')
        self.assertFalse(result['adaptiveYielded']);self.assert_retired(result)

    def test_natural_completion_does_not_accept_unknown_job_retirement(self):
        self.boundary.close_error=True
        result=self.run_case()
        self.assertEqual(result['state'],'FAILED');self.assertFalse(result['adaptiveYielded'])
        self.assertTrue(result['cleanupErrors'])

    def test_all_existing_stage_profiles_are_byte_for_byte_value_equivalent(self):
        for key,profile in original_envelope.STAGES.items():
            self.assertEqual(vars(envelope.STAGES[key]),vars(profile),key)
        self.assertEqual(envelope.ACTOR_MAX_JOB_BYTES,21*GIB//4)
        self.assertEqual(envelope.STAGES['adaptive-export-phase'].max_job,6*GIB)
        if not BASELINE:
            profile=envelope.STAGES['adaptive-same-film-control']
            self.assertEqual(profile.workers,frozenset((WORKER,)));self.assertTrue(profile.requires_scoped_job)
            with self.assertRaises(ValueError):envelope.WorkEnvelope(self.hold['workEnvelope']).validate_native_job(6*GIB)


if __name__=='__main__':
    kernel=ctypes.WinDLL('kernel32',use_last_error=True);kernel.GetCurrentProcess.restype=ctypes.c_void_p
    kernel.GetProcessAffinityMask.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_size_t),ctypes.POINTER(ctypes.c_size_t)]
    kernel.SetProcessAffinityMask.argtypes=[ctypes.c_void_p,ctypes.c_size_t];kernel.SetPriorityClass.argtypes=[ctypes.c_void_p,ctypes.c_uint]
    handle=kernel.GetCurrentProcess();allowed,system=ctypes.c_size_t(),ctypes.c_size_t()
    assert kernel.GetProcessAffinityMask(handle,ctypes.byref(allowed),ctypes.byref(system))
    assert kernel.SetProcessAffinityMask(handle,allowed.value&-allowed.value);assert kernel.SetPriorityClass(handle,0x4000)
    paths=[HERE/name for name in('supervise.py','work_envelope.py','test_same_film_safety.py')]
    paths += [FAST/name for name in('supervise.py','work_envelope.py','adaptive_memory.py','pressure_gate.py','job_private_commit.py')]
    def pins():return {str(path):hashlib.sha256(path.read_bytes()).hexdigest()for path in paths}
    before=pins();began=time.perf_counter();label='BASELINE_RED' if BASELINE else 'CANDIDATE_GREEN'
    suite=(unittest.TestSuite([SameFilmTests('test_ten_gib_host_admits_exact_fixed_role_via_existing_small_bootstrap')])
           if BASELINE else unittest.defaultTestLoader.loadTestsFromTestCase(SameFilmTests))
    # Three existing controls remain exact, outside the new-role fixture.
    for name in('test_default_off_normal_exit_omits_adaptive_session_and_pressure_files',
                 'test_stale_runtime_telemetry_is_fatal_and_never_becomes_soft_yield',
                 'test_zero_exit_without_ack_is_not_successful_memory_yield'):
        suite.addTest(fixtures.AdaptiveSupervisorTests(name))
    with ExitStack()as aliases:
        aliases.enter_context(patch.object(old_tests,'subject',subject))
        aliases.enter_context(patch.object(fixtures,'subject',subject))
        aliases.enter_context(patch.object(subject.resource_safety,'WorkEnvelope',envelope.WorkEnvelope))
        with(HERE/(label+'.log')).open('w',encoding='utf8')as log:result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
    after=pins();body=dict(complete=result.wasSuccessful()and before==after,tests=result.testsRun,
        failures=len(result.failures),errors=len(result.errors),seconds=time.perf_counter()-began,
        source_before=before,source_after=after,cpu_affinity=allowed.value&-allowed.value,priority='BelowNormal',
        actual_host_queries=0,worker_or_job_launches=0,scope='Real role parser/supervisor/PressureGate; host/child/Job/worker and sourceGit admission are explicit fakes; no native64SPP qualification')
    (HERE/(label+'.json')).write_text(json.dumps(body,indent=2)+'\n');print(json.dumps({key:value for key,value in body.items()if key not in('source_before','source_after')}));sys.exit(not body['complete'])
