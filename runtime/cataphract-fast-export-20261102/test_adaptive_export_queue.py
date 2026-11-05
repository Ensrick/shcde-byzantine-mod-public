"""Actual queue/files/policy, with explicit process/host/proof authority fakes.

No actor, native process, Job, GPU query or pressure is launched. Shared proof
internals belong to their actual authority's separate file/codec regressions.
"""
from copy import deepcopy
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import tempfile
import time
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

from adaptive_memory import MemoryObservation
import adaptive_export_queue as subject

GIB=2**30


def completed(done,**changes):
    return dict(state='EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED',reason=None,pid=101,exitCode=0,
        ownedJobCloseCompleted=True,error=None,cleanupErrors=[],proof_done=done,
        maximumObservedParent_peak_ws=128*2**20,finalJob=dict(peakJobCommitBytes=128*2**20),**changes)


def yielded():
    value=completed(0);value.update(state='YIELDED_FOR_MEMORY',reason='adaptive-memory-yield',adaptiveYielded=True)
    return value


def actual_critical_supervision_shape():
    """Closed20261105T173308Z failure, SUP SHA cede53a8a8a73389... .

    Preserve exact guard/lifecycle/peak values, without making the maintained
    regression depend on disposable runtime output or launching that worker.
    """
    value=completed(0)
    value.update(schema='cat-fast-pilot-supervision/1',pid=38764,state='STOPPED_BY_GUARD',
        reason='adaptive-critical: critical-pressure-or-job-cap',maximumObservedParent_peak_ws=3373850624,
        finalJob=dict(limitBytes=5637144576,flags=8752,affinity=20480,
                      peakJobCommitBytes=5661810688,priorityClass=16384))
    return value


class Fixture:
    def __init__(self,test,reports=(),**options):
        parent=subject.WORK/'adaptive_export_queue_tests';parent.mkdir(parents=True,exist_ok=True)
        temp=tempfile.TemporaryDirectory(dir=parent);test.addCleanup(temp.cleanup)
        self.root=Path(temp.name).resolve();self.now=10.
        self.live=False;self.free=6*GIB;self.reports=list(reports);self.log=[]
        self.capabilities=[];self.supervisors=[];self.proofs=[]
        self.during=None;self.on_progress=None;self.mint_failure=False
        owner=self
        class Proof:
            @staticmethod
            def load(pin,**kwargs):
                assert not owner.live,'No checkpoint verification/wait before child closure'
                path=Path(pin['path']) if type(pin) is dict else Path(pin)
                raw=path.read_bytes()
                if type(pin) is dict:
                    subject.need(pin['bytes']==len(raw) and pin['sha256']==hashlib.sha256(raw).hexdigest(),'Fake proof pin changed')
                body=json.loads(raw)
                owner.log.append(('load',body['done']))
                return NS(done=body['done'],pin=owner.pin(path),terminal=False,mode=body['mode'],
                          supervision=completed(body['done']))
            @staticmethod
            def mint(path,**kwargs):
                assert not owner.live
                if owner.mint_failure:raise subject.AdaptiveExportQueueError('Shared natural completion proof refused')
                report=json.loads(Path(kwargs['supervision']).read_text())
                owner.log.append(('mint',report['proof_done']))
                return owner.write_proof(path,report['proof_done'],'complete')
            @staticmethod
            def mint_yield(path,**kwargs):
                assert not owner.live
                owner.log.append(('mint_yield',0))
                return owner.write_proof(path,0,'zero-credit-yield')
        class Supervisor:
            def __init__(self,path,worker,args,**kwargs):
                owner.supervisors.append(dict(path=path,worker=worker,args=args,**kwargs))
                self.path=path
            def run_pilot(self):
                assert not owner.live
                self.path.mkdir(parents=True,exist_ok=False)
                owner.live=True;owner.log.append(('launch',owner.now))
                if owner.during is not None:owner.during(self.path)
                owner.now+=.1
                report=deepcopy(owner.reports.pop(0))
                subject._save(self.path/'SUPERVISION.json',report,exclusive=True)
                owner.live=False;owner.log.append(('closed',owner.now))
                return report
        def capability(path,**kwargs):
            self.capabilities.append(dict(path=path,**kwargs))
            return NS(args=('--cooperative-memory',))
        defaults=dict(bank=self.root/'bank',scratch_root=self.root/'scratch',cache=self.root/'cache',
            dll=self.root/'shadow.dll',build_manifest=self.root/'BUILD.json',python=self.root/'python.exe',
            source_ref='a'*40,action='lance_walk',target_phases=2,supervisor_factory=Supervisor,
            capability_factory=capability,checkpoint_api=Proof,observe_host=self.observe,authority=lambda:{'test':True},
            verify_source=lambda *unused:None,clock=lambda:self.now,sleep=self.sleep,progress=self.progress)
        defaults.update(options)
        self.options=defaults
        self.queue=subject.AdaptiveExportQueue(self.root/'queue',**defaults)

    def pin(self,path):
        raw=path.read_bytes();return dict(path=str(path),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
    def write_proof(self,path,done,mode):
        subject._save(path,dict(done=done,mode=mode),exclusive=True)
        result=self.pin(path);self.proofs.append(result);return result
    def observe(self):
        assert not self.live,'Never query idle memory while child is retained'
        self.now+=.01;self.log.append(('observe',self.now))
        return MemoryObservation(32*GIB,self.free,64*GIB,32*GIB,64*GIB,32*GIB,32*GIB,
            self.now-.02,.01,0,0,self.now-.02,subject.JOB_BYTES)
    def sleep(self,seconds):
        assert not self.live
        self.now+=seconds;self.log.append(('sleep',seconds))
    def progress(self,event):
        if self.on_progress is not None:self.on_progress(event)


class QueueTests(unittest.TestCase):
    def test_measured_resident_above_three_gib_is_forecast_with_explicit_full_cap_commit(self):
        report=completed(1);report.update(maximumObservedParent_peak_ws=3422179328,
            finalJob=dict(peakJobCommitBytes=subject.JOB_BYTES+348160))
        f=Fixture(self,[report,completed(2)]);f.free=10233712640
        result=f.queue.run()
        self.assertEqual((result['state'],result['completed_phases']),('COMPLETE',2))
        self.assertEqual(result['reload_resident_target_bytes'],3422179328)
        self.assertEqual(result['maximum_reported_job_peak_commit_bytes'],subject.JOB_BYTES+348160)
        self.assertEqual(result['reload_commit_growth_bytes'],subject.JOB_BYTES)
        self.assertEqual(result['reload_commit_forecast_kind'],'configured-hard-job-cap-new-allocation')
        self.assertEqual([row['resident_gib'] for row in f.supervisors],[3.,3.])

    def test_reload_uses_full_physical_and_commit_projection_boundaries_before_retry(self):
        for kind in ('physical','commit'):
            with self.subTest(kind=kind):
                report=yielded();report.update(maximumObservedParent_peak_ws=3422179328,
                    finalJob=dict(peakJobCommitBytes=subject.JOB_BYTES+348160))
                f=Fixture(self,[report,completed(1)],target_phases=1)
                f.free=10233712640  # Keep the unrelated physical dimension ample in commit case.
                observe=f.observe;low=[];high=[]
                def constrained():
                    value=observe()
                    if f.queue.attempts:
                        deficient=len(low)<12
                        (low if deficient else high).append(f.now)
                        if kind=='physical':
                            value=replace(value,available_physical_bytes=3422179328+17*GIB//4-(1 if deficient else 0))
                        else:
                            commit=subject.JOB_BYTES+17*GIB//4-(1 if deficient else 0)
                            value=replace(value,process_available_commit_bytes=commit,
                                system_available_commit_bytes=commit,system_commit_total_bytes=64*GIB-commit)
                    return value
                f.queue.observe_host=constrained
                result=f.queue.run()
                self.assertEqual(result['state'],'COMPLETE')
                self.assertGreaterEqual(len(low),12);self.assertGreaterEqual(len(high),9)
                launches=[value for name,value in f.log if name=='launch']
                self.assertGreaterEqual(launches[1],high[0]+2.)
                self.assertEqual(result['reload_commit_growth_bytes'],subject.JOB_BYTES)

    def test_invalid_or_outside_bounded_resident_forecast_is_refused_without_clipping(self):
        for resident in (True,0,-1,subject.JOB_BYTES+1):
            with self.subTest(resident=resident):
                report=completed(1);report['maximumObservedParent_peak_ws']=resident
                f=Fixture(self,[report,completed(1)],target_phases=1)
                with self.assertRaisesRegex(subject.AdaptiveExportQueueError,'bounded request envelope'):f.queue.run()
                self.assertEqual(len(f.queue.attempts),1);self.assertFalse(f.proofs)
        for peak in (True,0,-1,2**64):
            with self.subTest(peak=peak):
                report=completed(1);report['finalJob']['peakJobCommitBytes']=peak
                f=Fixture(self,[report,completed(1)],target_phases=1)
                with self.assertRaisesRegex(subject.AdaptiveExportQueueError,'reported historical'):f.queue.run()
                self.assertEqual(len(f.queue.attempts),1);self.assertFalse(f.proofs)

    def test_empty_parent_observation_uses_current_private_sum_tag_only_after_retirement(self):
        f=Fixture(self,target_phases=1)
        self.assertEqual((f.queue.reload_resident_bytes,f.queue.reload_commit_bytes),
                         (subject.BOOTSTRAP_BYTES,subject.BOOTSTRAP_BYTES))
        f.queue.observe_host=None
        calls=[]
        def snapshot():
            calls.append(True)
            return dict(schema='cat-native-memory-probe/1',totalPhysical=32*GIB,availablePhysical=9*GIB,
                processCommitLimit=64*GIB,processAvailableCommit=29*GIB,systemCommitLimit=64*GIB,
                systemAvailableCommit=29*GIB,systemCommitTotal=35*GIB,monotonicSeconds=f.now-.02,
                querySeconds=.01,scopeProcessCount=100)
        f.queue._probe=NS(snapshot=snapshot)
        value=f.queue._observe()
        self.assertEqual(value.commit_accounting,'job-member-current-private-sum')
        self.assertEqual(f.queue.reload_commit_forecast_kind,'bounded-bootstrap-increment')
        self.assertEqual((value.own_working_set_bytes,value.observed_job_commit_bytes),(0,0))
        f.queue._closure_pending=True
        with self.assertRaisesRegex(subject.AdaptiveExportQueueError,'positively retired'):f.queue._observe()
        self.assertEqual(len(calls),1)

    def test_metadata_oracle_default_omits_capability_arg_and_never_qualifies(self):
        import metadata_option
        f=Fixture(self,[completed(1)],target_phases=1)
        with patch.object(metadata_option,'MetadataOption',side_effect=AssertionError('Default OFF must not qualify')):
            result=f.queue.run()
        self.assertNotIn('metadata_oracle',f.capabilities[0])
        self.assertNotIn('metadata_oracle',result)
        self.assertTrue(all(subject.HERE/name not in f.queue._sources for name in subject.METADATA_SOURCES))

    def test_metadata_oracle_explicit_cli_path_pins_and_change_refusal_across_attempts(self):
        import metadata_option
        def configured():
            f=Fixture(self,[completed(1),completed(2)])
            directory=f.root/'oracle';directory.mkdir();oracle=directory/'ORACLE.json'
            oracle.write_text(json.dumps(dict(source_ref='a'*40)))
            oracle.with_name('RESULT.json').write_text(json.dumps(dict(execution_inputs=dict(source_ref='a'*40),
                close_errors=[],error=None,render_calls=0,installed=False,
                inventory=dict(roles=dict(core=12,horse=6,shield=60)))))
            files={str(path):dict(bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
                   for path in (oracle,oracle.with_name('RESULT.json'))}
            authority={key:dict(path=str(path),**files[str(path)]) for key,path in (
                ('metadataOracle',oracle),('metadataResult',oracle.with_name('RESULT.json')))}
            options=dict(f.options,metadata_oracle=directory/'..'/'oracle'/'ORACLE.json',authority=lambda:authority)
            f.queue=subject.AdaptiveExportQueue(f.root/'queue_metadata',**options)
            return f,oracle,files
        # Only payload qualification is a fixture boundary; actual maintained
        # MetadataOption reading, raw-byte pinning and verification execute.
        catalog=NS(keys={'fixture':None},dimensions={'fixture':(1,1)})
        with patch.object(metadata_option.QualifiedMetadata,'from_oracle',return_value=catalog), \
             patch.object(metadata_option.MetadataOption,'activate',side_effect=AssertionError('Queue never activates')):
            f,oracle,files=configured();result=f.queue.run()
            self.assertEqual([row['metadata_oracle'] for row in f.capabilities],[oracle,oracle])
            self.assertEqual(result['metadata_reference_files'],files)
            self.assertTrue(all(subject.HERE/name in f.queue._sources for name in subject.METADATA_SOURCES))
            self.assertIsNone(f.queue._metadata.scope)
            for name in ('ORACLE.json','RESULT.json'):
                with self.subTest(changed=name):
                    f,oracle,files=configured()
                    def changed(event):
                        if event['state']=='CHECKPOINTED':
                            path=oracle.with_name(name);path.write_text(path.read_text()+' ')
                    f.on_progress=changed
                    with self.assertRaisesRegex(RuntimeError,'Qualified metadata oracle bytes changed'):f.queue.run()
                    self.assertEqual((len(f.capabilities),f.queue.done),(1,1))
                    self.assertEqual(f.queue.proof,f.proofs[0])
                    self.assertEqual(f.queue._metadata_files,files)
            f,oracle,files=configured();authority=f.queue.authority()
            f.queue.authority=lambda:dict(authority,metadataResult=dict(authority['metadataResult'],sha256='0'*64))
            with self.assertRaisesRegex(subject.AdaptiveExportQueueError,'exact HOLD authority'):f.queue.run()
            self.assertFalse(f.capabilities or f.queue.run_root.exists())
            f,oracle,files=configured();f.reports=[actual_critical_supervision_shape()]
            f.during=lambda path:oracle.write_text(oracle.read_text()+' ')
            with self.assertRaisesRegex(subject.AdaptiveExportQueueError,'adaptive-critical: critical-pressure-or-job-cap'):
                f.queue.run()
            self.assertEqual((len(f.capabilities),f.queue.done),(1,0))
        with patch.object(subject,'AdaptiveExportQueue') as queue:
            queue.return_value.run.return_value={'complete':True}
            args=[value for key in ('run-root','bank','scratch-root','cache','dll','build-manifest','python')
                  for value in ('--'+key,'owned-'+key)]
            args+=['--source-ref','a'*40,'--action','lance_walk','--target-phases','2',
                   '--metadata-oracle','owned-reference/ORACLE.json']
            self.assertEqual(subject.main(args),0)
            self.assertEqual(queue.call_args.kwargs['metadata_oracle'],Path('owned-reference/ORACLE.json'))

    def test_actual_critical_supervision_preserves_cause_before_overforecast_learning(self):
        report=actual_critical_supervision_shape()
        f=Fixture(self,[report,completed(1)],target_phases=1)
        with self.assertRaisesRegex(subject.AdaptiveExportQueueError,report['reason']) as caught:f.queue.run()
        self.assertNotIn('reload',str(caught.exception))
        self.assertEqual((f.queue.done,len(f.queue.attempts)),(0,1))
        self.assertEqual((f.queue.reload_resident_bytes,f.queue.reload_commit_bytes),
                         (subject.BOOTSTRAP_BYTES,subject.BOOTSTRAP_BYTES))
        self.assertFalse(f.proofs or f.queue.summary()['closure_pending'])
        result=json.loads((f.queue.run_root/'RESULT.json').read_text())
        self.assertIn(report['reason'],result['events'][-1]['error'])
        self.assertEqual(result['attempts'][0]['reason'],report['reason'])

    def test_actual_critical_stop_preserves_previous_closed_prefix_and_never_retries(self):
        report=actual_critical_supervision_shape()
        f=Fixture(self,[completed(1),report,completed(2)])
        with self.assertRaisesRegex(subject.AdaptiveExportQueueError,report['reason']):f.queue.run()
        self.assertEqual((f.queue.done,len(f.queue.attempts)),(1,2))
        self.assertEqual(f.queue.proof,f.proofs[0]);self.assertEqual(len(f.proofs),1)
        self.assertEqual((f.queue.reload_resident_bytes,f.queue.reload_commit_bytes),
                         (subject.BOOTSTRAP_BYTES,subject.JOB_BYTES))

    def test_fatal_report_stop_deadline_or_nonzero_precedes_overforecast(self):
        for reason,code in (('owned-stop',0),('pilot-timeout',0),('native-worker-failed',23)):
            with self.subTest(reason=reason):
                report=actual_critical_supervision_shape();report.update(reason=reason,exitCode=code)
                f=Fixture(self,[report,completed(1)],target_phases=1)
                with self.assertRaisesRegex(subject.AdaptiveExportQueueError,reason):f.queue.run()
                self.assertEqual((f.queue.done,len(f.queue.attempts)),(0,1))
                self.assertFalse(f.proofs)

    def test_real_orchestration_one_phase_typed_cap_proof_then_next_attempt(self):
        f=Fixture(self,[completed(1),completed(2)])
        result=f.queue.run()
        self.assertEqual((result['state'],result['completed_phases']),('COMPLETE',2))
        self.assertEqual(len(f.supervisors),2)
        self.assertEqual([c['max_phases'] for c in f.capabilities],[1,1])
        self.assertTrue(all(c['cooperative_memory'] is True for c in f.capabilities))
        self.assertIsNone(f.capabilities[0]['closed_checkpoint_proof'])
        self.assertEqual(f.capabilities[1]['closed_checkpoint_proof'],f.proofs[0])
        for row in f.supervisors:
            self.assertEqual((row['job_gib'],row['resident_gib'],row['timeout'],row['blender_threads']),(5.25,3.,300.,2))
            self.assertIs(row['adaptive_memory'],True);self.assertIs(row['cycles_allocation_log'],True)
        self.assertEqual([k for k,v in f.log if k in ('launch','closed','mint')],['launch','closed','mint']*2)
        self.assertTrue(result['qualification_only'] and result['resident_multiphase_worker_pending'])
        self.assertFalse((f.queue.run_root/'QUEUE_LOCK.json').exists())

    def test_reload_forecast_waits_at_six_point_four_then_resumes_at_six_point_nine(self):
        first=yielded();first['maximumObservedParent_peak_ws']=int(2.6*GIB)
        first['finalJob']['peakJobCommitBytes']=int(2.6*GIB)
        f=Fixture(self,[first,completed(1)],target_phases=1)
        original=f.observe;low_samples=[];high_samples=[]
        def observe():
            if f.queue.attempts:
                f.free=int((6.4 if len(low_samples)<12 else 6.9)*GIB)
                (low_samples if f.free<int(6.5*GIB) else high_samples).append(f.now)
            return original()
        f.queue.observe_host=observe
        result=f.queue.run()
        self.assertEqual(result['state'],'COMPLETE')
        self.assertGreaterEqual(len(low_samples),12)
        self.assertGreaterEqual(len(high_samples),9)
        launches=[v for k,v in f.log if k=='launch']
        self.assertGreaterEqual(launches[1],high_samples[0]+2.)
        self.assertEqual(result['reload_resident_target_bytes'],int(2.6*GIB))
        self.assertEqual(result['reload_commit_growth_bytes'],subject.JOB_BYTES)

    def test_measured_forecasts_never_lower_and_overforecast_does_not_silently_clip(self):
        for change in (dict(maximumObservedParent_peak_ws=subject.JOB_BYTES+1),
                       dict(finalJob=dict(peakJobCommitBytes=-1))):
            report=completed(1);report.update(change)
            f=Fixture(self,[report,completed(1)],target_phases=1)
            with self.assertRaises(subject.AdaptiveExportQueueError):f.queue.run()
            self.assertEqual(len(f.queue.attempts),1)

    def test_initial_early_yield_mints_zero_credit_authority_then_resumes_same_phase(self):
        f=Fixture(self,[yielded(),completed(1)],target_phases=1)
        result=f.queue.run()
        self.assertEqual((result['completed_phases'],len(result['attempts'])),(1,2))
        self.assertEqual([c['max_phases'] for c in f.capabilities],[1,1])
        self.assertEqual([e['state'] for e in result['events']].count('CHECKPOINTED'),1)
        self.assertEqual([k for k,v in f.log if k in ('mint_yield','mint')],['mint_yield','mint'])
        self.assertEqual(f.capabilities[1]['closed_checkpoint_proof'],f.proofs[0])

    def test_positive_last_closed_pin_is_unchanged_across_yield_and_deferral(self):
        deferred=dict(state='STOPPED_BY_GUARD',reason='adaptive-admission-deferred: recovery',error=None,
                      cleanupErrors=[],jobBeforeLaunch={},ownedJobCloseCompleted=True)
        f=Fixture(self,[completed(1),yielded(),deferred,completed(2)])
        result=f.queue.run();first=f.proofs[0]
        self.assertEqual([c['closed_checkpoint_proof'] for c in f.capabilities],[None,first,first,first])
        self.assertEqual(sum(k=='mint_yield' for k,v in f.log),0)
        self.assertEqual(result['completed_phases'],2)

    def test_late_natural_exit_requires_shared_complete_phase_proof(self):
        late=completed(1);late.update(state='UNACKNOWLEDGED_PAUSE_REQUIRES_COMPLETION_PROOF',
            reason='parent-natural-completion-proof-required',adaptiveYielded=False,parentCompletionProofRequired=True)
        f=Fixture(self,[late],target_phases=1)
        self.assertEqual(f.queue.run()['completed_phases'],1)
        f=Fixture(self,[late],target_phases=1);f.mint_failure=True
        with self.assertRaisesRegex(subject.AdaptiveExportQueueError,'Shared natural completion'):f.queue.run()
        self.assertEqual((f.queue.done,len(f.queue.attempts)),(0,1));self.assertIsNone(f.queue.proof)

    def test_missing_exit_jobclose_and_unclean_or_critical_never_wait_or_retry(self):
        for changes in (dict(exitCode=None),dict(exitCode=True),dict(ownedJobCloseCompleted=False),
            dict(cleanupErrors=['close failed']),dict(error='source changed'),
            dict(state='STOPPED_BY_GUARD',reason='adaptive-critical: pressure'),
            dict(state='STOPPED_BY_GUARD',reason='owned-stop')):
            with self.subTest(changes=changes):
                report=completed(1);report.update(changes)
                f=Fixture(self,[report,completed(1)],target_phases=1)
                with self.assertRaises(subject.AdaptiveExportQueueError):f.queue.run()
                self.assertEqual((len(f.queue.attempts),f.queue.done),(1,0))
                self.assertFalse(f.proofs)

    def test_unclosed_admission_job_and_nonmemory_admission_are_fatal(self):
        for changes in (dict(ownedJobCloseCompleted=False),dict(reason='game-or-other-renderer')):
            value=dict(state='STOPPED_BY_GUARD',reason='adaptive-admission-deferred: low',error=None,
                cleanupErrors=[],jobBeforeLaunch={},ownedJobCloseCompleted=True);value.update(changes)
            f=Fixture(self,[value])
            with self.assertRaises(subject.AdaptiveExportQueueError):f.queue.run()
            self.assertEqual(len(f.queue.attempts),1)

    def test_stop_and_deadline_after_exit_ignore_new_output_and_never_retry(self):
        for control in ('stop','deadline'):
            f=Fixture(self,[completed(1)],target_phases=1)
            def during(path):
                if control=='stop':f.queue.stop.write_bytes(b'STOP')
                else:f.now=f.queue.deadline+.1
            f.during=during
            result=f.queue.run()
            self.assertEqual(result['state'],'STOPPED' if control=='stop' else 'DEADLINE')
            self.assertEqual(result['completed_phases'],0);self.assertFalse(f.proofs)

    def test_stop_or_deadline_cannot_bypass_missing_process_or_job_closure(self):
        for control in ('stop','deadline'):
            for field in ('exitCode','ownedJobCloseCompleted'):
                report=completed(1);report[field]=None
                f=Fixture(self,[report,completed(1)],target_phases=1)
                def during(path):
                    if control=='stop':f.queue.stop.write_bytes(b'STOP')
                    else:f.now=f.queue.deadline+.1
                f.during=during
                with self.assertRaisesRegex(subject.AdaptiveExportQueueError,'actual owned Job closure'):f.queue.run()
                self.assertEqual(len(f.queue.attempts),1);self.assertFalse(f.proofs)
                self.assertTrue(f.queue.summary()['closure_pending'])
                self.assertTrue((f.queue.run_root/'QUEUE_LOCK.json').exists())

    def test_run_exception_retains_owned_queue_lock_until_closure_is_proven(self):
        f=Fixture(self,target_phases=1)
        class Broken:
            def __init__(self,*args,**kwargs):pass
            def run_pilot(self):raise RuntimeError('unknown owned attempt closure')
        f.queue.supervisor_factory=Broken
        with self.assertRaisesRegex(RuntimeError,'unknown owned attempt closure'):f.queue.run()
        self.assertTrue(f.queue.summary()['closure_pending'])
        self.assertTrue((f.queue.run_root/'QUEUE_LOCK.json').exists())
        self.assertIsNone(f.queue.proof)

    def test_proven_closed_nonzero_exit_is_fatal_but_releases_only_own_queue_lock(self):
        report=completed(0);report['exitCode']=23
        f=Fixture(self,[report],target_phases=1)
        with self.assertRaisesRegex(subject.AdaptiveExportQueueError,'Nonzero worker exit'):f.queue.run()
        self.assertFalse(f.queue.summary()['closure_pending'])
        self.assertFalse((f.queue.run_root/'QUEUE_LOCK.json').exists())

    def test_fresh_incremental_admission_can_run_with_six_gib_without_old_eleven(self):
        f=Fixture(self,[completed(1)],target_phases=1)
        result=f.queue.run()
        self.assertEqual(result['state'],'COMPLETE')
        self.assertEqual(subject.BOOTSTRAP_BYTES,256*2**20)

    def test_low_memory_wait_and_attempts_are_separately_bounded(self):
        f=Fixture(self,max_wait_seconds=1.);f.free=5*GIB
        result=f.queue.run()
        self.assertEqual((result['state'],len(f.supervisors)),('WAIT_TIMEOUT',0))
        f=Fixture(self,[yielded(),yielded()],max_attempts=2)
        result=f.queue.run()
        self.assertEqual((result['state'],result['completed_phases']),('ATTEMPT_LIMIT',0))

    def test_foreign_bank_lock_refusal_from_shared_api_preserves_previous_pin(self):
        f=Fixture(self,[completed(1),completed(2)])
        original=f.queue.checkpoint_api.load
        def load(pin,**kwargs):
            if f.queue.done==1:raise subject.AdaptiveExportQueueError('Shared authority: foreign writer lock')
            return original(pin,**kwargs)
        f.queue.checkpoint_api.load=load
        with self.assertRaisesRegex(subject.AdaptiveExportQueueError,'foreign writer lock'):f.queue.run()
        self.assertEqual((f.queue.done,len(f.queue.attempts)),(1,1))
        self.assertEqual(f.queue.proof,f.proofs[0])

    def test_source_or_hold_rebinding_is_fatal_before_another_launch(self):
        f=Fixture(self,[completed(1),completed(2)])
        base=f.queue.authority
        f.queue.authority=lambda:{'test':False} if f.queue.done else base()
        with self.assertRaisesRegex(subject.AdaptiveExportQueueError,'role/authority changed'):f.queue.run()
        self.assertEqual((f.queue.done,len(f.queue.attempts)),(1,1))

    def test_shared_proof_skip_or_regression_never_advances_queue(self):
        for done in (0,2,True):
            f=Fixture(self,[completed(done)],target_phases=2)
            with self.assertRaisesRegex(subject.AdaptiveExportQueueError,'One verified complete phase'):f.queue.run()
            self.assertEqual(f.queue.done,0)

    def test_active_hold_precedes_files_telemetry_supervisor_or_proof(self):
        f=Fixture(self,[completed(1)],target_phases=1)
        def held():raise subject.AdaptiveExportQueueError('Active HOLD')
        f.queue.authority=held
        with self.assertRaisesRegex(subject.AdaptiveExportQueueError,'Active HOLD'):f.queue.run()
        self.assertFalse(f.queue.run_root.exists());self.assertFalse(f.log)

    def test_actual_shared_closed_bank_proof_seeds_new_controller_reload_forecast(self):
        import test_action_pilot as pilot
        from action_pilot import ClosedFastCheckpoint
        entry=pilot.ClosedCheckpointTests('test_closed_snapshot_load_is_read_only_and_real_writer_owns_tail_trimming')
        entry.setUp();self.addCleanup(entry.doCleanups)
        unused,supervision,verify=entry.closed_fixture()
        report=json.loads(supervision.read_text())
        report.update(maximumObservedParent_peak_ws=int(2.6*GIB),finalJob=dict(peakJobCommitBytes=int(2.7*GIB)))
        pilot.driver.save(supervision,report)
        proof=entry.mint(supervision,verify)
        class Authenticated:
            @staticmethod
            def load(pin,**kwargs):return ClosedFastCheckpoint.load(pin,verify_source=verify,**kwargs)
        f=Fixture(self,target_phases=1)
        f.queue.action='mace_rest';f.queue.paths['bank']=entry.bank
        f.queue.proof=proof;f.queue.checkpoint_api=Authenticated
        result=f.queue.run()
        self.assertEqual((result['state'],result['completed_phases']),('COMPLETE',1))
        self.assertEqual(result['reload_resident_target_bytes'],int(2.6*GIB))
        self.assertEqual(result['reload_commit_growth_bytes'],subject.JOB_BYTES)
        self.assertFalse(f.supervisors or f.log)

    def test_global_stop_relay_reaches_only_active_owned_attempt(self):
        f=Fixture(self,[completed(1)],target_phases=1)
        def during(path):
            f.queue.stop.write_bytes(b'STOP')
            until=time.perf_counter()+.8
            while not (path/'STOP').exists() and time.perf_counter()<until:time.sleep(.01)
            self.assertTrue((path/'STOP').exists())
        f.during=during
        self.assertEqual(f.queue.run()['state'],'STOPPED')

    def test_stop_relay_refuses_replaced_attempt_directory_before_writing(self):
        f=Fixture(self,[completed(1)],target_phases=1)
        resolve=Path.resolve
        def during(path):
            def replaced(candidate,*args,**kwargs):
                return f.root/'foreign' if candidate==path else resolve(candidate,*args,**kwargs)
            with patch.object(Path,'resolve',replaced):
                f.queue.stop.write_bytes(b'STOP');time.sleep(.2)
                self.assertFalse((path/'STOP').exists())
        f.during=during
        with self.assertRaisesRegex(subject.AdaptiveExportQueueError,'Owned STOP relay failed'):f.queue.run()
        self.assertEqual((len(f.queue.attempts),f.queue.done),(1,0));self.assertFalse(f.proofs)

    def test_cli_is_actual_queue_and_has_no_worker_runtime_or_multiphase_attempt_escape(self):
        with patch.object(subject,'AdaptiveExportQueue') as queue:
            queue.return_value.run.return_value={'complete':True}
            args=[]
            for key in ('run-root','bank','scratch-root','cache','dll','build-manifest','python'):
                args+=['--'+key,'owned-'+key]
            args+=['--source-ref','a'*40,'--action','lance_walk','--target-phases','2']
            self.assertEqual(subject.main(args),0)
            self.assertEqual(queue.call_args.kwargs['target_phases'],2)
            self.assertNotIn('max_phases',queue.call_args.kwargs)


if __name__=='__main__':unittest.main()
