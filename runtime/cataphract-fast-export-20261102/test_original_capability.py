"""Actual capability and closed-proof authority; explicit fake origin/native IO.

The existing canonical Writer/index and proof inspection execute. Rendering,
source-Git authority, supervisor retirement and envelope validation are fakes.
No original-group pixels, native calls, Job, child or bank promotion is claimed.
"""
from contextlib import ExitStack
import ctypes
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import time
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'runtime/cataphract-fast-export-20261102/action_pilot.py').is_file())
FAST=ROOT/'runtime/cataphract-fast-export-20261102'
sys.path.insert(0,str(FAST))
import test_action_pilot as fixtures
import test_action_export as actions
import action_export as driver
BASELINE='--baseline' in sys.argv
if BASELINE:sys.argv.remove('--baseline')
spec=importlib.util.spec_from_file_location('original_capability_subject',FAST/'action_pilot.py')
subject=importlib.util.module_from_spec(spec);sys.modules[spec.name]=subject
exec(compile(((FAST if BASELINE else HERE)/'action_pilot.py').read_bytes(),str(FAST/'action_pilot.py'),'exec'),subject.__dict__)


class Tests(unittest.TestCase):
    def setUp(self):
        aliases=ExitStack();self.addCleanup(aliases.close)
        aliases.enter_context(patch.object(fixtures,'subject',subject))
        aliases.enter_context(patch.dict(sys.modules,{'action_pilot':subject}))
        self.base=fixtures.Tests('test_existing_foreign_renderer_guard_remains_active')
        self.base.setUp();self.addCleanup(self.base.doCleanups)
        self.envelope_calls=[]
        self.hold={}
        envelope=NS(profile=NS(schema='cat-adaptive-export-phase-work-envelope/1'),
            validate_pilot=lambda *a,**k:self.envelope_calls.append(k))
        aliases.enter_context(patch.object(subject.resource_safety,'require_released_hold',side_effect=lambda:self.hold))
        aliases.enter_context(patch.object(subject.resource_safety,'load_work_envelope',return_value=envelope))

    def capability(self,*,original=True,**changes):
        options=dict(action='lance_walk',cooperative_memory=True,action_readback=True,
                     resident_window=subject.ResidentWindow('lance_walk',1))
        if original:options['original_facing_groups']=True
        options.update(changes)
        return self.base.capability(**options)

    def validate(self,cap):
        return cap.validate(self.base.run,subject.WORKER,cap.args,subject.ADAPTIVE_EXPORT_JOB_BYTES,300.)

    def source(self,path,ref):
        if Path(path)==ROOT/'test-only-authority':return dict(bytes=1,sha256='0'*64)
        return dict(path=str(path),source_ref=ref,bytes=Path(path).stat().st_size,sha256=driver.sha(path))

    def closed(self,*,original=True,zero=False):
        entry=actions.Tests('test_original_checkpoint_without_verified_copy_manifest_refuses');entry.setUp()
        self.addCleanup(entry.doCleanups);entry.bank=self.base.bank
        entry.item=driver.catalog_action(entry.catalog,'lance_walk')
        entry.provenance=dict(source_ref='a'*40,source_files={'test-only-authority':dict(bytes=1,sha256='0'*64)})
        exporter=entry.exporter();exporter.run(1);attempt=exporter.attempt;folder=self.base.bank/'lance_walk'
        window=subject.ResidentWindow('lance_walk',1)
        policy_path=attempt/'POLICY.json';policy=driver.read(policy_path)
        policy['resident_window']=window.record
        if original:policy['original_facing_groups']=True
        driver.save(policy_path,policy);policy_pin=driver.pin(policy_path)
        progress=driver.read(folder/'progress.json')
        provisional=attempt/'PHASE_000000.json'
        driver.save(provisional,dict(schema='cat-fast-resident-phase-provisional/1',phase_complete=True,
            phase_end=1,source_frame=0,policy=policy_pin,prefixes=progress['prefixes'],
            caller_resources_closed=False,parent_completion_proof_required=True))
        end_path=attempt/'END.json';end=driver.read(end_path)
        end.update(policy=policy_pin,resident_window=window.record,requested_window_complete=True,
                   provisional_phases=[driver.pin(provisional)],parent_completion_proof_required=True)
        if zero:end.update(complete=False,yielded_for_memory=True,phase_begin=0,phase_end=0)
        driver.save(end_path,end)
        progress.update(fast_policy=policy_pin,fast_completion=driver.pin(end_path))
        if zero:(folder/'progress.json').unlink();provisional.unlink()
        else:driver.save(folder/'progress.json',progress)
        cap=dict(source_ref='a'*40,bank=str(self.base.bank),action='lance_walk',max_phases=1,
            resident_window=window.record,bank_proof=dict(mode='fresh',phase_begin=0,phase_end=1))
        if original:cap['original_facing_groups']=True
        cap['sha256']=hashlib.sha256(json.dumps(cap,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        argv=['blender','--python',str(subject.WORKER),'--','--source-ref','a'*40,'--bank',str(self.base.bank),
              '--action','lance_walk','--max-phases','1','--out',str(attempt),'--cooperative-memory',
              '--resident-phase-commits','--action-readback']
        if original:argv.append('--original-facing-groups')
        report=dict(schema='cat-fast-pilot-supervision/1',pid=123,exitCode=0,ownedJobCloseCompleted=True,
            error=None,cleanupErrors=[],state='EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED',reason=None,
            bankWriter=True,workerRuntime='blender',blenderThreads=2,hardJobCommitLimitBytes=subject.ADAPTIVE_EXPORT_JOB_BYTES,
            admissionResidentEstimateBytes=(4 if original else 3)*2**30,
            workEnvelope=dict(stage='adaptive-export-phase'),bankCapabilityBeforeStart=cap,
            startToken=dict(bankCapabilitySha256=cap['sha256']),argv=argv,
            sources=[driver.pin(p)for p in(subject.WORKER,FAST/'supervise.py')])
        if zero:
            ack=dict(session='b'*32,pid=123,checkpoint=None,
                     cleanup_report=dict(complete=True,remaining_owned_resources=0,errors=[]))
            driver.save(entry.outputs/'MEMORY_QUIESCED.json',ack)
            report.update(state='YIELDED_FOR_MEMORY',reason='adaptive-memory-yield',adaptiveYielded=True,
                adaptiveMemory=dict(session='b'*32,acknowledgment=ack,
                    acknowledgmentSha256=driver.sha(entry.outputs/'MEMORY_QUIESCED.json')))
        sup=entry.outputs/'SUPERVISION.json';driver.save(sup,report)
        return NS(entry=entry,attempt=attempt,folder=folder,window=window,sup=sup,policy_path=policy_path,
                  end_path=end_path,progress=progress,report=report)

    def mint(self,f,*,original=True,zero=False,name='CLOSED.json'):
        factory=subject.ClosedFastCheckpoint.mint_yield if zero else subject.ClosedFastCheckpoint.mint
        options={} if not original else dict(original_facing_groups=True)
        return factory(self.base.root/name,bank=self.base.bank,action='lance_walk',source_ref='a'*40,
                       supervision=f.sup,verify_source=self.source,resident_window=f.window,**options)

    def load(self,proof,window,*,original=True):
        options={} if not original else dict(original_facing_groups=True)
        return subject.ClosedFastCheckpoint.load(proof,bank=self.base.bank,action='lance_walk',source_ref='a'*40,
                    verify_source=self.source,resident_window=window,**options)

    def test_default_capability_shape_and_zero_option_forwarding(self):
        cap=self.capability(original=False)
        self.hold['residentWindow']=cap.resident_window.record
        body=self.validate(cap)
        self.assertNotIn('--original-facing-groups',cap.args)
        self.assertNotIn('original_facing_groups',body)
        self.assertEqual(self.envelope_calls[-1]['resident'],3*2**30)
        self.assertNotIn(FAST/'original_facing_group.py',self.base.source_calls)
        closed=NS(done=1,terminal=False,bank_proof=dict(phase_begin=1,phase_end=2),files=[])
        cap.closed_checkpoint_proof=dict(path='explicit mocked closed proof')
        with patch.object(subject.ClosedFastCheckpoint,'load',return_value=closed)as load:
            cap._bank(driver,driver.catalog_action(driver.read(driver.FROZEN/'inputs.json'),'lance_walk'))
        self.assertNotIn('original_facing_groups',load.call_args.kwargs)

    def test_original_capability_reports_four_gib_and_renews_exact_mode(self):
        cap=self.capability();self.hold.update(originalFacingGroups=True,residentWindow=cap.resident_window.record)
        body=self.validate(cap)
        self.assertIs(body['original_facing_groups'],True)
        self.assertEqual(cap.args.count('--original-facing-groups'),1)
        self.assertEqual(self.envelope_calls[-1]['resident'],4*2**30)
        self.assertIsNone(cap.metadata_oracle)
        self.assertTrue({FAST/'original_facing_group.py',FAST/'hybrid_batch.py'}<=set(self.base.source_calls))
        self.assertEqual(body['sha256'],hashlib.sha256(json.dumps({k:v for k,v in body.items()if k!='sha256'},sort_keys=True,separators=(',',':')).encode()).hexdigest())
        for bad in (False,None,1,'true'):
            self.hold['originalFacingGroups']=bad
            with self.subTest(bad=bad),self.assertRaises(ValueError):self.validate(cap)
        self.hold['originalFacingGroups']=True
        with self.assertRaises(ValueError):cap.validate(self.base.run,subject.WORKER,cap.args[:-1],subject.ADAPTIVE_EXPORT_JOB_BYTES,300.)
        cap.original_facing_groups=False;self.hold['originalFacingGroups']=False
        with self.assertRaisesRegex(ValueError,'changed'):self.validate(cap)

    def test_typed_prerequisites_and_both_direction_hold_mismatch(self):
        for changes in(dict(original_facing_groups=1),dict(original_facing_groups=None),
                       dict(cooperative_memory=False),dict(resident_window=None),dict(action_readback=False),dict(action='mace_rest')):
            with self.subTest(changes=changes),self.assertRaises(ValueError):self.capability(**changes)
        cap=self.capability(original=False);self.hold.update(originalFacingGroups=True,residentWindow=cap.resident_window.record)
        with self.assertRaisesRegex(ValueError,'selection'):self.validate(cap)
        self.assertEqual(self.base.boundary.spawned,0)

    def test_closed_proof_uses_existing_policy_pin_and_refuses_mode_mixing(self):
        f=self.closed();proof=self.mint(f);body=driver.pinned(proof)
        self.assertNotIn('original_facing_groups',body)
        self.assertEqual(self.load(proof,f.window).done,1)
        before={p.name:p.read_bytes()for p in f.folder.iterdir()}
        with self.assertRaisesRegex(ValueError,'layout differs'):self.load(proof,f.window,original=False)
        self.assertEqual({p.name:p.read_bytes()for p in f.folder.iterdir()},before)
        cap=self.capability();cap.closed_checkpoint_proof=proof;cap._resident_ceiling=f.window;cap.verify_source=self.source
        self.assertEqual(cap._bank(driver,f.entry.item)[0]['phase_begin'],1)
        report=driver.read(f.sup);cap_record=report['bankCapabilityBeforeStart'];cap_record['original_facing_groups']=False
        cap_record['sha256']=hashlib.sha256(json.dumps({k:v for k,v in cap_record.items()if k!='sha256'},sort_keys=True,separators=(',',':')).encode()).hexdigest()
        report['startToken']['bankCapabilitySha256']=cap_record['sha256'];driver.save(f.sup,report)
        with self.assertRaisesRegex(ValueError,'preSTART original-facing layout differs'):self.mint(f,name='MIXED.json')

    def test_shared_policy_type_guard_and_actual_retired_flags_refuse(self):
        for requested,declared in ((True,False),(False,True),(True,1),(False,None)):
            with self.subTest(requested=requested,declared=declared),self.assertRaisesRegex(ValueError,'layout differs'):
                subject.ClosedFastCheckpoint._layout(dict(original_facing_groups=declared),requested)
        report=dict(schema='cat-fast-pilot-supervision/1',pid=123,exitCode=0,ownedJobCloseCompleted=True,error=None,
                    cleanupErrors=[],state='EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED',reason=None,bankWriter=True,
                    workerRuntime='blender',blenderThreads=2,hardJobCommitLimitBytes=subject.ADAPTIVE_EXPORT_JOB_BYTES,
                    workEnvelope=dict(stage='adaptive-export-phase'),admissionResidentEstimateBytes=4*2**30,
                    argv=['blender',str(subject.WORKER),'--source-ref','a'*40,'--bank',str(self.base.bank),
                          '--action','lance_walk','--max-phases','1','--out',str(self.base.root),
                          '--resident-phase-commits','--cooperative-memory','--action-readback','--original-facing-groups'],
                    sources=[driver.pin(p)for p in(subject.WORKER,FAST/'supervise.py')])
        for fault in ('flag','readback','estimate'):
            value=json.loads(json.dumps(report))
            if fault=='flag':value['argv'].remove('--original-facing-groups')
            elif fault=='readback':value['argv'].remove('--action-readback')
            else:value['admissionResidentEstimateBytes']=3*2**30
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                subject.ClosedFastCheckpoint._retired(value,'a'*40,self.base.bank,'lance_walk',self.source,
                    resident_window=subject.ResidentWindow('lance_walk',1),original_facing_groups=True)

    def test_zero_credit_proof_also_requires_requested_layout(self):
        f=self.closed(zero=True);proof=self.mint(f,zero=True)
        self.assertNotIn('original_facing_groups',driver.pinned(proof))
        self.assertEqual(self.load(proof,f.window).done,0)
        with self.assertRaisesRegex(ValueError,'layout differs|supervision flag differs'):self.load(proof,f.window,original=False)

    def test_default_closed_proof_shape_stays_unchanged_and_rejects_original_consumer(self):
        f=self.closed(original=False);proof=self.mint(f,original=False)
        self.assertNotIn('original_facing_groups',driver.pinned(proof))
        self.assertEqual(self.load(proof,f.window,original=False).done,1)
        with self.assertRaisesRegex(ValueError,'layout differs'):self.load(proof,f.window,original=True)

    def test_existing_verified_original_prefix_copy_stays_read_only(self):
        fixtures.Tests.test_verified_separate_copy_is_read_only_and_binds_selected_window(self.base)

    def test_cli_keeps_default_shape_and_passes_original_only_when_selected(self):
        captures=[]
        class Pilot:
            def __init__(inner,*args,**kwargs):captures.append(kwargs)
            def run_pilot(inner):return dict(state='EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED',reason=None,bankWriter=True)
        args=[]
        for name in('run-root','bank','out','scratch','cache','dll','build-manifest','python'):args+=['--'+name,str(self.base.root/name)]
        args+=['--source-ref','a'*40,'--action','lance_walk','--max-phases','1','--cooperative-memory','--action-readback','--resident-phase-commits']
        with patch.dict(sys.modules,{'supervise':NS(PilotSupervisor=Pilot)}),patch('builtins.print'):
            self.assertEqual(subject.main(args),0)
            self.assertEqual(subject.main(args+['--original-facing-groups']),0)
        self.assertEqual([row['resident_gib']for row in captures],[3,4])
        self.assertNotIn('--original-facing-groups',captures[0]['bank_capability'].args)
        self.assertEqual(captures[1]['bank_capability'].args[-1],'--original-facing-groups')


if __name__=='__main__':
    k=ctypes.WinDLL('kernel32',use_last_error=True);k.GetCurrentProcess.restype=ctypes.c_void_p
    k.GetProcessAffinityMask.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_size_t),ctypes.POINTER(ctypes.c_size_t)]
    k.SetProcessAffinityMask.argtypes=[ctypes.c_void_p,ctypes.c_size_t];k.SetPriorityClass.argtypes=[ctypes.c_void_p,ctypes.c_uint]
    h=k.GetCurrentProcess();allowed,system=ctypes.c_size_t(),ctypes.c_size_t()
    assert k.GetProcessAffinityMask(h,ctypes.byref(allowed),ctypes.byref(system))
    assert k.SetProcessAffinityMask(h,allowed.value&-allowed.value);assert k.SetPriorityClass(h,0x4000)
    paths=[HERE/'action_pilot.py',Path(__file__),FAST/'action_pilot.py',FAST/'action_export.py']
    def pins():return {str(p):hashlib.sha256(p.read_bytes()).hexdigest()for p in paths}
    before=pins();began=time.perf_counter();label='BASELINE_RED' if BASELINE else 'CANDIDATE_GREEN'
    names=('test_default_capability_shape_and_zero_option_forwarding','test_original_capability_reports_four_gib_and_renews_exact_mode')
    suite=unittest.TestSuite(Tests(name)for name in names)if BASELINE else unittest.defaultTestLoader.loadTestsFromTestCase(Tests)
    with(HERE/(label+'.log')).open('w',encoding='utf8')as log:result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
    after=pins();body=dict(complete=result.wasSuccessful()and before==after,tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),
        seconds=time.perf_counter()-began,source_before=before,source_after=after,cpu_affinity=allowed.value&-allowed.value,priority='BelowNormal',
        actual_native_queries=0,worker_or_job_launches=0,scope='Actual capability/closed proof/Writer/CLI; source-Git, render, envelope and OS retirement are explicit fakes')
    (HERE/(label+'.json')).write_text(json.dumps(body,indent=2)+'\n');print(json.dumps({k:v for k,v in body.items()if k not in('source_before','source_after')}));sys.exit(not body['complete'])
