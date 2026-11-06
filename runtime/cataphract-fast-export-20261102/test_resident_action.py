"""W-only resident prefix transaction candidate, real Writer/codec/spool.

Blender, shadow IO, authority and OS Job interfaces remain fake. Provisional
phase observations never replace the parent-closed progress before cleanup.
"""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT=next(p for p in Path(__file__).resolve().parents if (p/'runtime/cataphract-fast-export-20261102/action_export.py').is_file())
FAST=ROOT/'runtime/cataphract-fast-export-20261102'
sys.path.insert(0,str(FAST))
import action_export as original
import test_adaptive_action as fixture

spec=importlib.util.spec_from_file_location('candidate_resident_action',Path(__file__).with_name('action_export.py'))
subject=importlib.util.module_from_spec(spec);spec.loader.exec_module(subject)
for name in ('HERE','ROOT','WORK','NATIVE','FAST','PROTECTED_BANK','FROZEN'):
    setattr(subject,name,getattr(original,name))


class ResidentTests(unittest.TestCase):
    recipe=fixture.AdaptiveTests.recipe
    capture=fixture.AdaptiveTests.capture
    client=fixture.AdaptiveTests.client
    writer=fixture.AdaptiveTests.writer
    exporter=fixture.AdaptiveTests.exporter
    folder=fixture.AdaptiveTests.folder
    assert_closed=fixture.AdaptiveTests.assert_closed
    request=fixture.AdaptiveTests.request
    adaptive=fixture.AdaptiveTests.adaptive
    cli=fixture.AdaptiveTests.cli

    def setUp(self):
        fixture.AdaptiveTests.setUp(self)
        for module in (fixture,fixture.actions):
            replacement=patch.object(module,'subject',subject);replacement.start();self.addCleanup(replacement.stop)

    def resident(self,**kwargs):
        value=self.adaptive(**kwargs);value.resident_phase_commits=True;return value

    def seed(self):
        result=self.exporter(phase_factory=fixture.phase.PhaseExporter).run(1)
        self.assertTrue(result['complete'])
        return subject.pin(self.folder/'progress.json')

    def verify_committed(self,value,result,count):
        self.assertTrue(result['complete']);self.assertEqual(result['phase_end'],count)
        progress=subject.read(self.folder/'progress.json')
        self.assertEqual(progress['phases_done'],count)
        completion=subject.pinned(progress['fast_completion'])
        self.assertEqual(completion,result);self.assertEqual(completion['cleanup_errors'],[])
        self.assertTrue(completion['parent_completion_proof_required'])
        self.assertEqual(progress['fast_completion'],subject.pin(value.attempt/'END.json'))
        self.assert_closed()
        return progress

    def test_resident_mode_requires_cooperative_gate_and_exact_bool(self):
        value=self.exporter();value.resident_phase_commits=True
        with self.assertRaisesRegex(RuntimeError,'cooperative supervision'):value.run(1)
        self.assertFalse(self.bank.exists())
        value=self.adaptive();value.resident_phase_commits=False
        with self.assertRaisesRegex(RuntimeError,'exactly one phase'):value.run(2)
        constructor=subject.ActionExporter
        with patch.object(subject,'ActionExporter',lambda *a,**k:constructor(*a,**k,resident_phase_commits=1)):
            with self.assertRaisesRegex(RuntimeError,'exact bool'):self.exporter()

    def test_three_phase_resident_bytes_equal_three_closed_single_phase_attempts(self):
        baseline=self.root/'baseline'
        for _ in range(3):
            value=self.exporter(phase_factory=fixture.phase.PhaseExporter,bank=baseline);value.run(1)
        count=len(self.captures);value=self.resident();result=value.run(3)
        self.verify_committed(value,result,3)
        self.assertEqual(len(self.captures),count+1)
        self.assertEqual(self.captures[-1].snapshots,self.item['frames'][:3])
        for key in fixture.actions.KEYS:
            for suffix in ('.bin.partial','.idx.partial'):
                self.assertEqual((self.folder/(key+suffix)).read_bytes(),
                    (baseline/self.item['action']/(key+suffix)).read_bytes())
        self.assertEqual(len(result['provisional_phases']),3)
        self.assertFalse((self.gate_root/'MEMORY_QUIESCED.json').exists())

    def test_provisional_phase_never_advances_progress_or_claims_close_while_live(self):
        owner=self;observed=[]
        class Observed(fixture.phase.PhaseExporter):
            def export_phase(self,phase,frame):
                if phase==1:
                    owner.assertFalse((owner.folder/'progress.json').exists())
                    row=subject.read(self.directory.parent/'PHASE_000000.json')
                    owner.assertTrue(row['phase_complete'])
                    owner.assertIs(row['caller_resources_closed'],False)
                    owner.assertTrue(row['parent_completion_proof_required'])
                    owner.assertFalse((self.directory.parent/'END.json').exists())
                    owner.assertFalse(self.capture.closed);observed.append(row)
                return super().export_phase(phase,frame)
        value=self.resident(phase_factory=Observed);result=value.run(2)
        self.verify_committed(value,result,2);self.assertEqual(len(observed),1)
        self.assertEqual(self.stages,['before-construction','after-construction','before-close','final-close'])

    def test_yield_in_second_phase_commits_only_verified_first_after_cleanup(self):
        owner=self
        class Requested(fixture.phase.PhaseExporter):
            def export_phase(self,phase,frame):
                if phase==1:owner.request()
                return super().export_phase(phase,frame)
        value=self.resident(phase_factory=Requested);result=value.run(3)
        self.verify_committed(value,result,1)
        self.assertTrue(result['yielded_for_memory']);self.assertFalse(result['requested_window_complete'])
        self.assertEqual(len(result['provisional_phases']),1)
        ack=subject.read(self.gate_root/'MEMORY_QUIESCED.json')
        self.assertEqual(ack['checkpoint'],subject.pin(self.folder/'progress.json'))
        self.assertTrue(ack['parent_must_verify_exit'])
        self.assertTrue(all(w.data.closed and w.table.closed for w in self.writers))
        self.assertEqual(len(list((value.attempt/'spool').glob('*.spool'))),1)

    def test_native_failure_in_later_phase_preserves_parent_closed_prefix(self):
        before=self.seed()
        class Broken(fixture.phase.PhaseExporter):
            def export_phase(self,phase,frame):
                if phase==2:raise RuntimeError('native failed')
                return super().export_phase(phase,frame)
        value=self.resident(phase_factory=Broken)
        with self.assertRaisesRegex(RuntimeError,'native failed'):value.run(3)
        self.assertEqual(subject.pin(self.folder/'progress.json'),before)
        self.assertTrue((value.attempt/'PHASE_000001.json').exists());self.assert_closed()
        self.assertFalse((self.gate_root/'MEMORY_QUIESCED.json').exists())

    def test_yield_before_first_completed_phase_never_creates_progress(self):
        value=self.resident();self.request();result=value.run(2)
        self.assertFalse(result['complete']);self.assertFalse((self.folder/'progress.json').exists())
        self.assertIsNone(subject.read(self.gate_root/'MEMORY_QUIESCED.json')['checkpoint'])
        self.assert_closed()

    def test_source_failure_after_resident_yield_keeps_previous_progress(self):
        before=self.seed();owner=self
        class Requested(fixture.phase.PhaseExporter):
            def export_phase(self,phase,frame):
                if phase==2:owner.request()
                return super().export_phase(phase,frame)
        value=self.resident(phase_factory=Requested)
        def verify(stage):
            if stage=='before-resident-yield-close':raise RuntimeError('source changed')
        value.verify_inputs=verify
        with self.assertRaisesRegex(RuntimeError,'source changed'):value.run(3)
        self.assertEqual(subject.pin(self.folder/'progress.json'),before)
        self.assertFalse((self.gate_root/'MEMORY_QUIESCED.json').exists());self.assert_closed()

    def test_stop_during_cleanup_keeps_previous_progress_even_after_verified_phase(self):
        before=self.seed();owner=self
        class Requested(fixture.phase.PhaseExporter):
            def export_phase(self,phase,frame):
                if phase==2:owner.request()
                return super().export_phase(phase,frame)
        value=self.resident(phase_factory=Requested);capture=value.capture_factory
        def stopped(item):
            result=capture(item);close=result.close
            def closed():
                report=close();value.stop_path.touch();return report
            result.close=closed;return result
        value.capture_factory=stopped
        with self.assertRaisesRegex(RuntimeError,'STOP requested'):value.run(3)
        self.assertEqual(subject.pin(self.folder/'progress.json'),before)
        self.assertFalse((self.gate_root/'MEMORY_QUIESCED.json').exists());self.assert_closed()

    def test_capture_cleanup_failure_keeps_previous_progress(self):
        before=self.seed();owner=self
        class Requested(fixture.phase.PhaseExporter):
            def export_phase(self,phase,frame):
                if phase==2:owner.request()
                return super().export_phase(phase,frame)
        value=self.resident(phase_factory=Requested);capture=value.capture_factory
        def broken(item):
            result=capture(item);close=result.close
            def closed():
                close();return dict(complete=False,remaining_owned_resources=1)
            result.close=closed;return result
        value.capture_factory=broken
        with self.assertRaisesRegex(RuntimeError,'cleanup/input verification failed'):value.run(3)
        self.assertEqual(subject.pin(self.folder/'progress.json'),before)
        self.assertFalse((self.gate_root/'MEMORY_QUIESCED.json').exists());self.assert_closed()

    def test_closed_yield_checkpoint_resumes_without_reencoding_verified_prefix(self):
        owner=self
        class Requested(fixture.phase.PhaseExporter):
            def export_phase(self,phase,frame):
                if phase==1:owner.request()
                return super().export_phase(phase,frame)
        value=self.resident(phase_factory=Requested);result=value.run(3)
        self.verify_committed(value,result,1)
        result=self.exporter(phase_factory=fixture.phase.PhaseExporter).run(1)
        self.assertTrue(result['complete']);self.assertEqual(result['phase_begin'],1)
        self.assertEqual(subject.read(self.folder/'progress.json')['phases_done'],2)
        self.assertEqual(self.captures[-1].snapshots,[self.item['frames'][1]])
        self.assert_closed()

    def test_yield_after_replay_before_tail_verification_retains_only_prior_verified_prefix(self):
        original_prefix=subject.prefix_state
        def interrupted(folder,keys,slots,**kwargs):
            if kwargs.get('records') is not None and slots==16:
                self.request();self.gate.poll('before_tail_verification')
            return original_prefix(folder,keys,slots,**kwargs)
        value=self.resident()
        with patch.object(subject,'prefix_state',interrupted):result=value.run(3)
        self.verify_committed(value,result,1)
        self.assertEqual(len(result['provisional_phases']),1)
        # The later fully replayed but unverified tails are not checkpointed.
        before={p.name:p.read_bytes() for p in self.folder.glob('*.partial')}
        self.assertTrue(all(w.count==16 for w in self.writers))
        result=self.exporter(phase_factory=fixture.phase.PhaseExporter).run(1)
        self.assertTrue(result['complete']);self.assertEqual(result['phase_begin'],1)
        self.assertEqual(before,{p.name:p.read_bytes() for p in self.folder.glob('*.partial')})
        self.assert_closed()

    def test_verified_last_phase_can_finalize_after_cooperative_request(self):
        owner=self
        class Requested(fixture.phase.PhaseExporter):
            def export_phase(self,phase,frame):
                row=super().export_phase(phase,frame)
                if phase==1:owner.request()
                return row
        value=self.resident(phase_factory=Requested)
        # Tiny fake action has two source frames; no production catalog changes.
        value.item['phases']=2;value.item['frames']=value.item['frames'][:2]
        result=value.run(2);progress=self.verify_committed(value,result,2)
        self.assertTrue(result['requested_window_complete']);self.assertTrue(progress['complete'])
        self.assertTrue((self.folder/'receipt.json').exists())
        self.assertEqual(len(list(self.folder.glob('*.bin'))),80)
        self.assertEqual(len(list(self.folder.glob('*.bin.idx'))),80)
        self.assertFalse(list(self.folder.glob('*.partial')))

    def test_cleanup_late_request_keeps_natural_completion_and_no_ack(self):
        value=self.resident();capture=value.capture_factory
        def requested(item):
            result=capture(item);close=result.close
            def closed():
                report=close();self.request();return report
            result.close=closed;return result
        value.capture_factory=requested;result=value.run(2)
        self.verify_committed(value,result,2)
        self.assertNotIn('yielded_for_memory',result)
        self.assertFalse((self.gate_root/'MEMORY_QUIESCED.json').exists())

    def test_previous_closed_progress_bytes_survive_interrupt_after_new_publication(self):
        self.seed();before=(self.folder/'progress.json').read_bytes();save=subject.save
        value=self.resident()
        def interrupted(path,data,**kwargs):
            save(path,data,**kwargs)
            if Path(path)==self.folder/'progress.json':raise KeyboardInterrupt('critical publication simulation')
        with patch.object(subject,'save',interrupted):
            with self.assertRaisesRegex(KeyboardInterrupt,'critical publication'):value.run(1)
        retained=value.attempt/'PREVIOUS_PROGRESS.json'
        self.assertEqual(retained.read_bytes(),before)
        self.assertEqual(subject.read(retained)['phases_done'],1)
        self.assertEqual(subject.read(self.folder/'progress.json')['phases_done'],2)
        self.assertEqual(subject.read(value.attempt/'END.json')['parent_closed_progress_before'],subject.pin(retained))
        self.assertFalse((self.gate_root/'MEMORY_QUIESCED.json').exists())
        self.assert_closed()
        # No source-fake test can mint parent exit/Job closure for this attempt.

    def test_prior_progress_size_is_rejected_before_open_hash_or_destination(self):
        source=self.outputs/'oversized.json';source.write_bytes(b'x')
        destination=self.outputs/'retained.json'
        with patch.object(subject.Path,'stat',return_value=SimpleNamespace(st_size=16*1024**2+1)):
            with patch.object(subject.Path,'open',side_effect=AssertionError('must not open')):
                with patch.object(subject.hashlib,'sha256',side_effect=AssertionError('must not hash')):
                    with self.assertRaisesRegex(RuntimeError,'Bounded prior action progress'):
                        subject.retain_progress(source,destination)
        self.assertFalse(destination.exists())

    def test_resident_cli_requires_cooperative_supervision_before_authorization(self):
        args=self.cli()+['--resident-phase-commits']
        args[args.index('--max-phases')+1]='2'
        args.remove('--cooperative-memory')
        with patch.object(subject,'authorize_cooperative_memory',side_effect=AssertionError('must refuse first')):
            with self.assertRaisesRegex(RuntimeError,'cooperative supervision'):subject.main(args)

    def test_resident_descriptor_is_exact_and_original_window_limit_remains(self):
        value=self.exporter()
        with self.assertRaisesRegex(RuntimeError,'original1..4'):value.run(5)
        self.assertFalse(self.bank.exists())
        for action,maximum in ((self.item['action'],True),(self.item['action'],0),
                               (self.item['action'],subject.COUNTS[self.item['action']]+1),('unknown',2)):
            with self.subTest(action=action,maximum=maximum):
                with self.assertRaisesRegex(RuntimeError,'action-bounded'):subject.resident_window(action,maximum)
        args=self.cli()+['--resident-phase-commits']
        args[args.index('--max-phases')+1]=str(subject.COUNTS[self.item['action']]+1)
        with patch.object(subject,'authorize_cooperative_memory',side_effect=AssertionError('must refuse first')):
            with self.assertRaisesRegex(RuntimeError,'action-bounded'):subject.main(args)

    def test_resident_HOLD_selection_refuses_missing_malformed_or_different_window(self):
        hold,calls,safety=fixture.AdaptiveTests.factor_authority(self)
        descriptor=dict(action=self.item['action'],maxPhases=2)
        with patch.dict(os.environ,{'CYCLES_CONCURRENT_STATES_FACTOR':'0.25'}),patch.dict(sys.modules,resource_safety=safety):
            for declared in (None,False,{},dict(descriptor,maxPhases=True),dict(descriptor,maxPhases=1),
                             dict(descriptor,action='lance_walk'),dict(descriptor,extra=True)):
                with self.subTest(declared=declared):
                    hold.pop('residentWindow',None)
                    if declared is not None:hold['residentWindow']=declared
                    with self.assertRaisesRegex(RuntimeError,'window ceiling'):
                        subject.authorize_cooperative_memory(resident_phase_commits=True,
                            action=self.item['action'],max_phases=2)
            self.assertEqual(calls,[])
            hold['residentWindow']=descriptor;before=json.loads(json.dumps(hold));environment=dict(os.environ)
            subject.authorize_cooperative_memory(resident_phase_commits=True,action=self.item['action'],max_phases=2)
            self.assertEqual(hold,before);self.assertEqual(dict(os.environ),environment);self.assertEqual(len(calls),1)
            hold['residentWindow']=dict(descriptor,maxPhases=3)
            self.assertEqual(subject.authorize_cooperative_memory(resident_phase_commits=True,
                action=self.item['action'],max_phases=2),hold['residentWindow'])
            with self.assertRaisesRegex(RuntimeError,'window ceiling'):
                subject.authorize_cooperative_memory(resident_phase_commits=True,action=self.item['action'],max_phases=4)
            with self.assertRaisesRegex(RuntimeError,'explicit worker selection'):subject.authorize_cooperative_memory()

    def test_resident_window_is_forwarded_and_renewed_before_assets(self):
        hold,calls,safety=fixture.AdaptiveTests.factor_authority(self)
        hold['residentWindow']=dict(action=self.item['action'],maxPhases=2)
        args=self.cli()+['--resident-phase-commits'];args[args.index('--max-phases')+1]='2'
        def start(path):hold['residentWindow']['maxPhases']=3
        with patch.dict(os.environ,{'CYCLES_CONCURRENT_STATES_FACTOR':'0.25'}):
            with patch.dict(sys.modules,resource_safety=safety,material_probe=SimpleNamespace(await_start=start)):
                with self.assertRaisesRegex(RuntimeError,'ceiling changed after initial'):subject.main(args)
        self.assertEqual(len(calls),2);self.assertFalse(self.bank.exists());self.assertEqual(self.captures,[])

    def finalizer(self,value,events,*,fail=False):
        owner=self
        class Option:
            scope=SimpleNamespace(active=True)
            def finish(self):
                owner.assertTrue(all(c.closed for c in (*owner.captures,*owner.clients)))
                owner.assertTrue(all(w.data.closed and w.table.closed for w in owner.writers))
                owner.assertEqual(owner.stages[-1],'final-close')
                events.append('metadata.restore');self.scope.active=False
                if fail:raise RuntimeError('metadata restore refused')
            def report(self):return dict(helpers_restored=not self.scope.active)
            def publish(self,path):subject.save(path,self.report())
        class Images:
            def begin_bookend(self):events.append('images.begin')
            def finish_bookend(self):
                owner.assertFalse(owner.captures[-1].closed);events.append('images.finish')
                return dict(preserved=True)
        value.metadata_finish=subject.MetadataFinalizer(Option(),value.attempt/'METADATA.json',images_factory=lambda cap:Images())

    def test_resident_reuses_readback_and_restores_metadata_before_progress(self):
        value=self.resident();events=[];scopes=[];owner=self
        class Readback:
            entered=False;closed=False;record={'fake_public_transport':True}
            def __enter__(self):self.entered=True;events.append('readback.enter');return self
            def close(self):
                if not self.closed:
                    owner.assertFalse(owner.captures[-1].closed)
                    self.closed=True;events.append('readback.close')
        def readback(capture,guard):
            result=Readback();scopes.append(result);return result
        value.readback_factory=readback;self.finalizer(value,events)
        save=subject.save
        def checked(path,data,**kwargs):
            if Path(path)==self.folder/'progress.json':
                self.assertEqual(events,['images.begin','readback.enter','readback.close','images.finish','metadata.restore'])
            return save(path,data,**kwargs)
        with patch.object(subject,'save',checked):result=value.run(2)
        self.verify_committed(value,result,2)
        self.assertEqual(len(scopes),1);self.assertTrue(scopes[0].closed)
        self.assertTrue(result['qualified_metadata']['helpers_restored'])
        descriptor=dict(action=self.item['action'],maxPhases=2)
        self.assertEqual(result['resident_window'],descriptor)
        self.assertEqual(subject.pinned(result['policy'])['resident_window'],descriptor)
        self.assertTrue(result['requested_window_complete'])
        self.assertEqual(result['phase_begin'],0)

    def test_metadata_failure_after_resident_yield_preserves_parent_closed_progress(self):
        before=self.seed();owner=self
        class Requested(fixture.phase.PhaseExporter):
            def export_phase(self,phase,frame):
                if phase==2:owner.request()
                return super().export_phase(phase,frame)
        value=self.resident(phase_factory=Requested);events=[];self.finalizer(value,events,fail=True)
        with self.assertRaisesRegex(RuntimeError,'qualified_metadata'):value.run(3)
        self.assertEqual(subject.pin(self.folder/'progress.json'),before)
        self.assertTrue(value.metadata_finish.finished)
        self.assertFalse(subject.read(value.attempt/'END.json')['complete'])
        self.assertFalse((self.gate_root/'MEMORY_QUIESCED.json').exists());self.assert_closed()


if __name__=='__main__':unittest.main()
