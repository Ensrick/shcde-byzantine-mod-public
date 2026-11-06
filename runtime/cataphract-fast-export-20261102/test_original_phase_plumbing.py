"""Real profile/role/queue control flow; host, Job, phase and bank proof fakes."""
from contextlib import ExitStack
from copy import deepcopy
import ctypes
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import time
from types import ModuleType
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if(p/'runtime/cataphract-fast-export-20261102/action_pilot.py').is_file())
FAST=ROOT/'runtime/cataphract-fast-export-20261102';sys.path.insert(0,str(FAST))
import resource_safety
import test_supervise as old_supervisor
import test_supervise_adaptive as supervision
import test_adaptive_export_queue as queues
from execution_inputs import git_blob
def load(name):
    spec=importlib.util.spec_from_file_location('original_phase_'+name,FAST/(name+'.py'))
    value=importlib.util.module_from_spec(spec);sys.modules[spec.name]=value
    exec(compile((HERE/(name+'.py')).read_bytes(),str(FAST/(name+'.py')),'exec'),value.__dict__);return value
envelope,subject,queue,capability=(load(name)for name in('work_envelope','supervise','adaptive_export_queue','action_pilot'))
old_raw=git_blob(ROOT,'0e13114e67d2f5bfb01484d7bcb0d0a44ff53f2d','runtime/cataphract-fast-export-20261102/work_envelope.py')
old_envelope=ModuleType('original_phase_old_envelope');old_envelope.__file__=str(FAST/'work_envelope.py');sys.modules[old_envelope.__name__]=old_envelope
exec(compile(old_raw,old_envelope.__file__,'exec'),old_envelope.__dict__)
GIB=2**30

class RoleTests(unittest.TestCase):
    save_hold=supervision.AdaptiveSupervisorTests.save_hold
    assert_before_probe=supervision.AdaptiveSupervisorTests.assert_before_probe
    assert_retired=supervision.AdaptiveSupervisorTests.assert_retired
    def setUp(self):
        aliases=ExitStack();self.addCleanup(aliases.close)
        aliases.enter_context(patch.dict(sys.modules,{'action_pilot':capability}))
        aliases.enter_context(patch.object(old_supervisor,'subject',subject));aliases.enter_context(patch.object(supervision,'subject',subject))
        aliases.enter_context(patch.object(resource_safety,'WorkEnvelope',envelope.WorkEnvelope))
        supervision.ProductionAdaptiveSupervisorTests.setUp(self)
        self.hold['workEnvelope']['maxResidentBytes']=4*GIB
        self.cap.action='lance_walk';self.cap.action_readback=True;self.cap.original_facing_groups=True
        self.cap.resident_window=capability.ResidentWindow('lance_walk',1)
        self.cap.args=('--cooperative-memory','--max-phases','1','--action-readback','--resident-phase-commits','--original-facing-groups')
        self.hold['residentWindow']=self.cap.resident_window.record;self.hold['originalFacingGroups']=True;self.save_hold()
    def supervisor(self,resident=4,**changes):
        options=dict(job_gib=6,resident_gib=resident,timeout=300,blender_threads=2,cycles_allocation_log=True,
                     bank_capability=self.cap,worker_args=self.cap.args);options.update(changes)
        return supervision.AdaptiveSupervisorTests.supervisor(self,**options)
    def test_export_ceiling_only_and_actual_on_four_bootstrap_before_start(self):
        for key,profile in old_envelope.STAGES.items():
            expected=vars(profile).copy()
            if key=='adaptive-export-phase':expected['max_resident']=4*GIB
            self.assertEqual(vars(envelope.STAGES[key]),expected,key)
        self.assertEqual(envelope.ACTOR_MAX_RESIDENT_BYTES,3*GIB)
        self.boundary.available=10*GIB
        report=self.supervisor().run_pilot()
        self.assertEqual(report['state'],'EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED')
        self.assertEqual((report['hardJobCommitLimitBytes'],report['admissionResidentEstimateBytes'],report['timeoutSeconds']),
                         (6*GIB,4*GIB,300))
        self.assertEqual(report['admissionPhysicalRequirementBytes'],4*GIB+GIB//2)
        self.assert_retired(report)
    def test_old_missing_false_three_preserved_and_on_wrong_budget_or_flags_refuse_before_probe(self):
        with self.assertRaises(ValueError):self.supervisor(3)
        for value in(None,1,'true'):
            self.hold['originalFacingGroups']=value;self.save_hold()
            with self.subTest(flag=value),self.assertRaises(ValueError):self.supervisor()
        self.hold['originalFacingGroups']=False;self.cap.original_facing_groups=False
        self.cap.resident_window=None;self.cap.args=('--cooperative-memory','--max-phases','1');self.hold.pop('residentWindow');self.save_hold()
        self.supervisor(3)
        with self.assertRaises(ValueError):self.supervisor(4)
        self.hold.pop('originalFacingGroups');self.save_hold();self.supervisor(3)
        self.assert_before_probe()
    def test_original_flag_and_capability_cannot_change_during_renewal(self):
        pilot=self.supervisor();self.cap.original_facing_groups=False
        with self.assertRaises(ValueError):pilot.validate_work_envelope()
        self.cap.original_facing_groups=True;self.hold['originalFacingGroups']=False;self.save_hold()
        with self.assertRaises(ValueError):pilot.validate_work_envelope()
        self.assert_before_probe()

class QueueTests(unittest.TestCase):
    def setUp(self):
        aliases=ExitStack();self.addCleanup(aliases.close)
        aliases.enter_context(patch.dict(sys.modules,{'action_pilot':capability}))
        aliases.enter_context(patch.object(queues,'subject',queue))
        real_sha=queue._sha
        # Source-Git admission is an explicit fixture boundary; no W helper dependency.
        def sha(path):return 'f'*64 if Path(path)==queue.HERE/'original_facing_group.py'else real_sha(path)
        aliases.enter_context(patch.object(queue,'_sha',side_effect=sha))
    def configured(self,original=True,**options):
        window=capability.ResidentWindow('lance_walk',1)
        authority={'test':True,'residentWindow':window.record}
        if original:authority['originalFacingGroups']=True
        defaults=dict(target_phases=1,action_readback=True,resident_window=window,original_facing_groups=original,authority=lambda:authority)
        defaults.update(options)
        f=queues.Fixture(self,[queues.completed(1)],**defaults);calls=[];old=f.queue.checkpoint_api
        class Proof:
            @staticmethod
            def load(pin,**kwargs):
                calls.append(('load',deepcopy(kwargs)))
                path=Path(pin['path'])if type(pin)is dict else Path(pin)
                body=json.loads(path.read_bytes())
                queue.need(body.get('original_facing_groups',False)==kwargs.get('original_facing_groups',False),'Fake shared proof mode mismatch')
                return old.load(pin,**kwargs)
            @staticmethod
            def mint(path,**kwargs):
                calls.append(('mint',deepcopy(kwargs)));pin=old.mint(path,**kwargs)
                if kwargs.get('original_facing_groups')is True:
                    body=json.loads(path.read_bytes());body['original_facing_groups']=True;path.write_text(json.dumps(body));pin=f.pin(path)
                return pin
            @staticmethod
            def mint_yield(path,**kwargs):
                calls.append(('mint_yield',deepcopy(kwargs)));return old.mint_yield(path,**kwargs)
        f.queue.checkpoint_api=Proof
        return f,authority,calls
    def test_default_off_keeps_cap_proof_report_shape_and_three_gib(self):
        f,authority,calls=self.configured(False);result=f.queue.run()
        self.assertEqual(result['state'],'COMPLETE')
        self.assertNotIn('original_facing_groups',result)
        self.assertNotIn('original_facing_groups',f.capabilities[0])
        self.assertEqual(f.supervisors[0]['resident_gib'],3)
        self.assertTrue(all('original_facing_groups'not in values for name,values in calls))
    def test_production_authority_projects_and_binds_typed_flag_with_exact_profile_forecast(self):
        record=dict(schema='cat-adaptive-export-phase-work-envelope/1',stage='adaptive-export-phase',
            maxJobBytes=6*GIB,maxResidentBytes=4*GIB,maxTimeoutSeconds=300,blenderThreads=2,cyclesAllocationLog=True,
            allowedWorkers=[dict(path='runtime/cataphract-fast-export-20261102/action_export.py',sha256=queue._sha(queue.HERE/'action_export.py'))])
        hold=dict(schema='cat-export-resource-safety-hold/1',active=False,workEnvelope=record,
            originalFacingGroups=True,adaptiveMemory=dict(enabled=True,policySha256=queue._sha(queue.HERE/'adaptive_memory.py'),
                pressureGateSha256=queue._sha(queue.HERE/'pressure_gate.py')))
        with patch.object(resource_safety,'WorkEnvelope',envelope.WorkEnvelope),patch.object(resource_safety,'require_released_hold',side_effect=lambda:deepcopy(hold)):
            self.assertIs(queue.production_authority()['originalFacingGroups'],True)
            hold['workEnvelope']['maxResidentBytes']=3*GIB
            with self.assertRaises(ValueError):queue.production_authority()
            hold['originalFacingGroups']=False;self.assertIs(queue.production_authority()['originalFacingGroups'],False)
            hold.pop('originalFacingGroups');self.assertNotIn('originalFacingGroups',queue.production_authority())
            hold['originalFacingGroups']=1
            with self.assertRaises(queue.AdaptiveExportQueueError):queue.production_authority()
    def test_on_forwards_four_capability_and_shared_proof_without_metadata_dependency(self):
        f,authority,calls=self.configured();result=f.queue.run()
        self.assertEqual((result['state'],result['completed_phases']),('COMPLETE',1))
        self.assertTrue(result['original_facing_groups']);self.assertTrue(f.capabilities[0]['original_facing_groups'])
        self.assertNotIn('metadata_oracle',f.capabilities[0]);self.assertEqual(f.supervisors[0]['resident_gib'],4)
        self.assertTrue(all(values.get('original_facing_groups')is True for name,values in calls))
        self.assertTrue(queue.HERE/'original_facing_group.py'in f.queue._sources)
    def test_wrong_authority_or_malformed_flag_fails_before_output_probe_or_capability(self):
        for value in(False,None,1):
            f,authority,calls=self.configured();authority['originalFacingGroups']=value
            with self.subTest(value=value),self.assertRaises(queue.AdaptiveExportQueueError):f.queue.run()
            self.assertFalse(f.queue.run_root.exists());self.assertFalse(f.log);self.assertFalse(f.capabilities)
        f,authority,calls=self.configured();authority.pop('originalFacingGroups')
        with self.assertRaises(queue.AdaptiveExportQueueError):f.queue.run()
        self.assertFalse(f.queue.run_root.exists())
    def test_on_resume_shared_mode_is_forwarded_and_mixed_proof_is_refused_without_mutation(self):
        f,authority,calls=self.configured(target_phases=2)
        path=f.root/'prior.json';pin=f.write_proof(path,1,'complete')
        body=json.loads(path.read_bytes());body['original_facing_groups']=True;path.write_text(json.dumps(body));pin=f.pin(path)
        f.queue.proof=pin;f.reports=[queues.completed(2)];result=f.queue.run()
        self.assertEqual(result['completed_phases'],2);self.assertTrue(all(v.get('original_facing_groups')is True for n,v in calls))
        f,authority,calls=self.configured();path=f.root/'old_mode.json';pin=f.write_proof(path,0,'zero-credit-yield');before=path.read_bytes();f.queue.proof=pin
        with self.assertRaisesRegex(queue.AdaptiveExportQueueError,'mode mismatch'):f.queue.run()
        self.assertEqual(path.read_bytes(),before);self.assertFalse(f.capabilities);self.assertFalse(f.queue.run_root.exists())
    def test_queue_mode_renewal_rejects_type_equal_boolean_alias_and_constructor_dependencies(self):
        f,authority,calls=self.configured();f.reports=[dict(state='STOPPED_BY_GUARD',reason='adaptive-admission-deferred: low',error=None,cleanupErrors=[])]
        f.on_progress=lambda event:authority.update(originalFacingGroups=1)if event['state']=='ADMISSION_DEFERRED'else None
        with self.assertRaisesRegex(queue.AdaptiveExportQueueError,'authority changed'):f.queue.run()
        self.assertEqual(len(f.capabilities),1);self.assertEqual(f.queue.done,0)
        for changes in(dict(original_facing_groups=1),dict(action_readback=False),dict(resident_window=None)):
            with self.subTest(changes=changes),self.assertRaises(queue.AdaptiveExportQueueError):self.configured(**changes)

if __name__=='__main__':
    k=ctypes.WinDLL('kernel32');k.GetCurrentProcess.restype=ctypes.c_void_p;k.SetProcessAffinityMask.argtypes=[ctypes.c_void_p,ctypes.c_size_t];k.SetPriorityClass.argtypes=[ctypes.c_void_p,ctypes.c_uint]
    h=k.GetCurrentProcess();assert k.SetProcessAffinityMask(h,1);assert k.SetPriorityClass(h,0x4000)
    paths=[HERE/n for n in('work_envelope.py','supervise.py','adaptive_export_queue.py','action_pilot.py','test_original_phase_plumbing.py')]
    paths += [FAST/n for n in('work_envelope.py','supervise.py','adaptive_export_queue.py','action_pilot.py')]
    def pins():return {str(p):hashlib.sha256(p.read_bytes()).hexdigest()for p in paths}
    before=pins();began=time.perf_counter()
    suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromTestCase(c)for c in(RoleTests,QueueTests))
    with(HERE/'PLUMBING_GREEN.log').open('w',encoding='utf8')as log:r=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
    after=pins();body=dict(successful=r.wasSuccessful()and before==after,tests=r.testsRun,failures=len(r.failures),errors=len(r.errors),seconds=time.perf_counter()-began,source_before=before,source_after=after,cpu=1,priority='BelowNormal',actual_host_queries=0,job_or_worker_launches=0,scope='Actual work envelope/supervisor/queue, phase/host/Job/sourceGit and queuebankproof explicit fakes; shared proof nativefile controls owned by cap test')
    (HERE/'PLUMBING_GREEN.json').write_text(json.dumps(body,indent=2)+'\n');print(json.dumps({k:v for k,v in body.items()if k not in('source_before','source_after')}));sys.exit(not body['successful'])
