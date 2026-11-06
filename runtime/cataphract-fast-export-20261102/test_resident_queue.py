"""Actual Wqueue/typed cap constructor; explicit process/host/proof fakes.

No worker, native Job, assets or GPU calls. Shared proof internals are exercised
by the independent maintained cap/proof file fixtures; this owns orchestration.
"""
from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import action_pilot
from action_pilot import ResidentWindow
import adaptive_export_queue as subject
import test_adaptive_export_queue as base


def report(done,maximum=2,*,yielded=False,checkpoint=True):
    value=base.completed(done)
    value['expected_window']=ResidentWindow('lance_walk',maximum).record
    if yielded:
        value.update(state='YIELDED_FOR_MEMORY',reason='adaptive-memory-yield',adaptiveYielded=True,
            adaptiveMemory=dict(acknowledgment=dict(checkpoint=dict(fixture='positive') if checkpoint else None)))
    return value


class Fixture:
    def __init__(self,test,reports=(),*,resident=True,initial_done=None,maximum=2):
        self.base=base.Fixture(test,reports)
        f=self.base
        self.cap_calls=[];self.load_windows=[];self.mint_windows=[];self.zero_windows=[]
        self.cap_objects=[];self.hold={'test':True}
        self.ceiling=ResidentWindow('lance_walk',maximum) if resident else None
        if resident:self.hold['residentWindow']=self.ceiling.record
        owner=self
        def make_cap(path,**kwargs):
            # Real typed constructor and canonical argv, with OS/admission/source
            # validation outside this fake-supervisor boundary.
            cap=action_pilot.FiniteBankCapability(path,**kwargs)
            owner.cap_calls.append(deepcopy(kwargs));owner.cap_objects.append(cap)
            f.capabilities.append(dict(path=path,**kwargs))
            return cap
        self.legacy_api=f.queue.checkpoint_api
        class Proof:
            @staticmethod
            def load(pin,**kwargs):
                assert not f.live
                path=Path(pin['path']) if type(pin)is dict else Path(pin)
                body=json.loads(path.read_text())
                if type(pin)is dict:subject.need(f.pin(path)==pin,'Fake shared immutable proof changed')
                recorded=ResidentWindow.read(body['resident_window'])
                ceiling=kwargs.get('resident_window');owner.load_windows.append(ceiling)
                subject.need(type(ceiling)is ResidentWindow and recorded.action==ceiling.action
                    and recorded.max_phases<=ceiling.max_phases,'Fake shared proof exceeds acceptance ceiling')
                return NS(done=body['done'],pin=f.pin(path),mode=body['mode'],terminal=False,
                    supervision=base.completed(body['done']))
            @staticmethod
            def mint(path,**kwargs):
                assert not f.live
                if f.mint_failure:raise subject.AdaptiveExportQueueError('Fake shared mint refused')
                value=json.loads(Path(kwargs['supervision']).read_text())
                actual=kwargs.get('resident_window');owner.mint_windows.append(actual)
                subject.need(type(actual)is ResidentWindow and actual.record==value['expected_window'],
                             'Fake shared proof actual window mismatch')
                return owner.write_proof(path,value['proof_done'],actual)
            @staticmethod
            def mint_yield(path,**kwargs):
                assert not f.live
                actual=kwargs.get('resident_window');owner.zero_windows.append(actual)
                return owner.write_proof(path,0,actual,zero=True)
        options=dict(f.options,capability_factory=make_cap,authority=lambda:deepcopy(self.hold))
        if resident:options.update(resident_window=self.ceiling,checkpoint_api=Proof)
        f.queue=subject.AdaptiveExportQueue(f.root/'resident_queue',**options)
        self.queue=f.queue
        if initial_done is not None:
            self.queue.proof=self.write_proof(f.root/'INITIAL.json',initial_done,self.ceiling)
            self.initial_bytes=Path(self.queue.proof['path']).read_bytes()

    def write_proof(self,path,done,actual,zero=False):
        f=self.base
        subject._save(path,dict(done=done,mode='resident-zero-credit-yield' if zero else 'resident-closed-window',
            resident_window=actual.record),exclusive=True)
        pin=f.pin(path);f.proofs.append(pin);f.log.append(('proof',done));return pin


class ResidentQueueTests(unittest.TestCase):
    def test_default_off_keeps_actual_one_phase_capability_arguments(self):
        f=Fixture(self,[base.completed(1),base.completed(2)],resident=False)
        result=f.queue.run()
        self.assertEqual((result['state'],len(f.cap_objects)),('COMPLETE',2))
        self.assertTrue(all(cap.maximum==1 and cap.resident_window is None for cap in f.cap_objects))
        self.assertTrue(all('resident_window'not in row for row in f.cap_calls))
        self.assertTrue(all('--resident-phase-commits'not in cap.args for cap in f.cap_objects))
        self.assertNotIn('resident_window_ceiling',result)

    def test_opt_in_two_phase_natural_window_uses_one_actual_two_request(self):
        f=Fixture(self,[report(2)])
        result=f.queue.run()
        self.assertEqual((result['state'],result['completed_phases'],len(f.cap_objects)),('COMPLETE',2,1))
        self.assertEqual(f.cap_objects[0].maximum,2)
        self.assertEqual(f.mint_windows,[ResidentWindow('lance_walk',2)])
        self.assertTrue(all(value==f.ceiling for value in f.load_windows))
        self.assertEqual(result['attempts'][0]['resident_window'],f.ceiling.record)

    def test_positive_prefix_yield_credits_one_then_requests_actual_remaining_one(self):
        f=Fixture(self,[report(1,yielded=True),report(2,maximum=1)])
        result=f.queue.run()
        self.assertEqual((result['state'],result['completed_phases']),('COMPLETE',2))
        self.assertEqual([cap.maximum for cap in f.cap_objects],[2,1])
        self.assertEqual([cap.args[cap.args.index('--max-phases')+1] for cap in f.cap_objects],['2','1'])
        self.assertEqual([value.max_phases for value in f.mint_windows],[2,1])
        self.assertTrue(all(value==f.ceiling for value in f.load_windows))
        self.assertEqual([row['requested_phases'] for row in result['attempts']],[2,1])
        self.assertEqual([row['resident_window']['maxPhases'] for row in result['attempts']],[2,1])
        self.assertEqual(result['resident_window_ceiling'],f.ceiling.record)
        first=json.loads(Path(f.base.proofs[0]['path']).read_text())
        self.assertEqual(first['resident_window']['maxPhases'],2)
        self.assertEqual(result['attempt_phase_window'],1)

    def test_fresh_zero_credit_yield_mints_actual_two_without_phase_credit(self):
        f=Fixture(self,[report(0,yielded=True,checkpoint=False),report(2)])
        result=f.queue.run()
        self.assertEqual([cap.maximum for cap in f.cap_objects],[2,2])
        self.assertEqual(f.zero_windows,[f.ceiling])
        self.assertEqual(sum(event['state']=='CHECKPOINTED'for event in result['events']),1)
        self.assertEqual(result['completed_phases'],2)

    def test_initial_proof_two_zero_credit_yield_retains_pin_and_requests_one(self):
        f=Fixture(self,[report(1,maximum=1,yielded=True,checkpoint=False),report(2,maximum=1)],initial_done=1)
        prior=deepcopy(f.queue.proof)
        result=f.queue.run()
        self.assertEqual([cap.maximum for cap in f.cap_objects],[1,1])
        self.assertEqual([row['closed_checkpoint_proof']for row in f.cap_calls],[prior,prior])
        self.assertEqual(Path(prior['path']).read_bytes(),f.initial_bytes)
        self.assertFalse(f.zero_windows)
        self.assertEqual(result['completed_phases'],2)

    def test_natural_partial_skipped_regressed_or_boolean_credit_refuses(self):
        for done in (0,1,3,True):
            with self.subTest(done=done):
                f=Fixture(self,[report(done)])
                with self.assertRaisesRegex(subject.AdaptiveExportQueueError,'actual requested window'):f.queue.run()
                self.assertEqual(f.queue.done,0);self.assertIsNone(f.queue.proof)

    def test_missing_job_closure_preserves_lock_without_credit(self):
        value=report(1,yielded=True);value['ownedJobCloseCompleted']=False
        f=Fixture(self,[value])
        with self.assertRaisesRegex(subject.AdaptiveExportQueueError,'actual owned Job closure'):f.queue.run()
        self.assertFalse(f.mint_windows or f.zero_windows)
        self.assertTrue(f.queue.summary()['closure_pending'])
        self.assertTrue((f.queue.run_root/'QUEUE_LOCK.json').exists())

    def test_critical_stop_is_classified_before_resident_credit(self):
        f=Fixture(self,[base.actual_critical_supervision_shape()])
        with self.assertRaisesRegex(subject.AdaptiveExportQueueError,'adaptive-critical:'):f.queue.run()
        self.assertFalse(f.mint_windows or f.zero_windows)
        self.assertEqual(f.queue.done,0)

    def test_exact_hold_ceiling_and_explicit_selection_required_before_output(self):
        for selection in ('smaller','action','off'):
            with self.subTest(selection=selection):
                f=Fixture(self,[report(2)],resident=selection!='off')
                f.hold['residentWindow']=dict(action='mace_walk'if selection=='action'else'lance_walk',
                                             maxPhases=1 if selection=='smaller'else 2)
                with self.assertRaisesRegex(subject.AdaptiveExportQueueError,'resident|Resident'):f.queue.run()
                self.assertFalse(f.queue.run_root.exists());self.assertFalse(f.base.log)

    def test_boolean_hold_ceiling_cannot_equal_typed_width_one_before_output(self):
        f=Fixture(self,[report(1,maximum=1)],maximum=1)
        f.hold['residentWindow']['maxPhases']=True
        with self.assertRaisesRegex(subject.AdaptiveExportQueueError,'typed resident ceiling'):f.queue.run()
        self.assertFalse(f.queue.run_root.exists());self.assertFalse(f.base.log)

    def test_existing_gpu_authority_is_projected_and_cannot_disappear_between_attempts(self):
        import resource_safety
        schedule=dict(fixture_only=True,priority=1)
        hold=dict(workEnvelope={},gpuScheduling=schedule,adaptiveMemory=dict(enabled=True,
            policySha256='a'*64,pressureGateSha256='a'*64))
        envelope=NS(profile=NS(schema='cat-adaptive-export-phase-work-envelope/1'),validate_pilot=lambda *a,**k:None)
        with patch.object(resource_safety,'require_released_hold',return_value=hold), \
             patch.object(resource_safety,'load_work_envelope',return_value=envelope), \
             patch.object(subject,'_sha',return_value='a'*64):
            self.assertEqual(subject.production_authority()['gpuScheduling'],schedule)
            hold.pop('gpuScheduling')
            self.assertNotIn('gpuScheduling',subject.production_authority())
        f=Fixture(self,[report(1,yielded=True),report(2,maximum=1)])
        f.hold['gpuScheduling']=schedule
        def changed(event):
            if event['state']=='CHECKPOINTED':f.hold.pop('gpuScheduling')
        f.base.on_progress=changed
        with self.assertRaisesRegex(subject.AdaptiveExportQueueError,'role/authority changed'):f.queue.run()
        self.assertEqual((len(f.cap_objects),f.queue.done),(1,1))
        self.assertEqual(f.queue.proof,f.base.proofs[0])

    def test_forged_actual_attempt_record_never_reaches_shared_mint(self):
        f=Fixture(self,[report(2)])
        def changed(path):f.queue.attempts[-1]['resident_window']=ResidentWindow('lance_walk',1).record
        f.base.during=changed
        with self.assertRaisesRegex(subject.AdaptiveExportQueueError,'attempt descriptor changed'):f.queue.run()
        self.assertFalse(f.mint_windows);self.assertIsNone(f.queue.proof)

    def test_failed_shared_mint_preserves_last_closed_proof(self):
        f=Fixture(self,[report(2,maximum=1)],initial_done=1)
        prior=deepcopy(f.queue.proof);f.base.mint_failure=True
        with self.assertRaisesRegex(subject.AdaptiveExportQueueError,'shared mint refused'):f.queue.run()
        self.assertEqual((f.queue.done,f.queue.proof),(1,prior))
        self.assertEqual(Path(prior['path']).read_bytes(),f.initial_bytes)

    def test_resident_cli_is_explicit_typed_ceiling(self):
        with patch.object(subject,'AdaptiveExportQueue') as queue:
            queue.return_value.run.return_value={'complete':True}
            args=[value for key in ('run-root','bank','scratch-root','cache','dll','build-manifest','python')
                  for value in ('--'+key,'owned-'+key)]
            args+=['--source-ref','a'*40,'--action','lance_walk','--target-phases','2','--resident-max-phases','2']
            self.assertEqual(subject.main(args),0)
            self.assertEqual(queue.call_args.kwargs['resident_window'],ResidentWindow('lance_walk',2))


if __name__=='__main__':unittest.main()
