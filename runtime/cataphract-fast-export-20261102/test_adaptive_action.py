"""Candidate actual action/phase/Writer lifecycle; Blender/shadow IO are fake.

Only the two known file locations are admitted. W candidate imports have their
path constants bound to the canonical source paths; executable logic is intact.
"""
from datetime import datetime, timezone
import importlib.util
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

ROOT=next(p for p in Path(__file__).resolve().parents if (p/'runtime/cataphract-fast-export-20261102/action_export.py').is_file())
FAST=ROOT/'runtime/cataphract-fast-export-20261102'
sys.path.insert(0,str(FAST))
import action_export as original_action
import phase_export as original_phase
import test_action_export as actions
from pressure_gate import PressureGate


def candidate(name,original):
    directory=Path(__file__).resolve().parent
    if directory==FAST:return original
    if directory!=ROOT/'_work/cataphract-fast-export-20261102/adaptive_action_source':
        raise RuntimeError('Unrecognized candidate test location')
    spec=importlib.util.spec_from_file_location('candidate_adaptive_'+name,directory/(name+'.py'))
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    for key in ('HERE','ROOT','WORK','NATIVE','FAST','PROTECTED_BANK','FROZEN','PROJECTION'):
        if hasattr(original,key):setattr(module,key,getattr(original,key))
    return module


subject=candidate('action_export',original_action)
phase=candidate('phase_export',original_phase)


class AdaptiveTests(unittest.TestCase):
    recipe=actions.Tests.recipe
    capture=actions.Tests.capture
    client=actions.Tests.client
    writer=actions.Tests.writer
    exporter=actions.Tests.exporter
    folder=actions.Tests.folder
    assert_closed=actions.Tests.assert_closed

    def setUp(self):
        actions.Tests.setUp(self)
        module=patch.object(actions,'subject',subject);module.start();self.addCleanup(module.stop)
        self.gate_root=self.outputs/'control';self.gate_root.mkdir()
        token=self.gate_root/'START.json';token.write_text(json.dumps(dict(schema='cat-fast-pilot-start/1',pid=os.getpid(),
            supervisorPid=os.getppid(),issuedUtc=datetime.now(timezone.utc).isoformat(),
            adaptiveMemory=dict(schema='cat-adaptive-start/1',session='a'*32))),encoding='utf8')
        gate_options={} if self.fixture_output is None else dict(allowed_root=self.fixture_output.work_root)
        self.gate=PressureGate.from_start(token,**gate_options)
        self.writers=[]

    def request(self):
        (self.gate_root/'MEMORY_PRESSURE.json').write_text(json.dumps(dict(schema='cat-memory-pressure-request/1',
            session=self.gate.session,sequence=1,reason='controlled fake-source pressure request')),encoding='utf8')

    def adaptive(self,*,boundary=None,phase_factory=None):
        value=self.exporter(phase_factory=phase_factory or phase.PhaseExporter)
        value.pressure_gate=self.gate
        old_capture=value.capture_factory
        def capture(item):
            capture=old_capture(item);close=capture.close;stream=capture.stream_fields
            def closed():
                close();return dict(complete=True,remaining_owned_resources=0)
            def fields(*args,**kwargs):
                subject.adaptive_capture_stage(self.gate)('pre_render')
                result=stream(*args,**kwargs)
                subject.adaptive_capture_stage(self.gate)('after_pool_release')
                return result
            capture.close,capture.stream_fields=closed,fields
            return capture
        value.capture_factory=capture
        old_writer=value.writer_factory
        def writer(*args):
            writer=old_writer(*args);self.writers.append(writer);return writer
        value.writer_factory=writer
        if boundary:
            old=self.gate.poll
            def poll(name):
                if name==boundary:self.request()
                return old(name)
            self.gate.poll=poll
        return value

    def assert_yielded(self,value,result):
        self.assertFalse(result['complete']);self.assertTrue(result['yielded_for_memory'])
        self.assertEqual(result['phase_end'],result['phase_begin'])
        self.assertEqual(result['cleanup_errors'],[])
        self.assertFalse((self.folder/'progress.json').exists())
        self.assert_closed()
        self.assertTrue(all(w.data.closed and w.table.closed for w in self.writers))
        ack=json.loads((self.gate_root/'MEMORY_QUIESCED.json').read_text())
        self.assertEqual(ack['status'],'CLEANED_UP');self.assertIsNone(ack['checkpoint'])
        self.assertTrue(ack['parent_must_verify_exit'])
        self.assertTrue(subject.read(value.attempt/'END.json')['yielded_for_memory'])

    def test_adaptive_window_refuses_more_than_one_phase_before_owned_output(self):
        value=self.adaptive()
        with self.assertRaisesRegex(RuntimeError,'exactly one phase'):value.run(2)
        self.assertFalse(self.bank.exists())

    def test_existing_request_yields_before_constructor_and_releases_owned_lock(self):
        value=self.adaptive();self.request();result=value.run(1)
        self.assert_yielded(value,result);self.assertEqual(self.captures,[])

    def test_capture_yield_drains_queue_preserves_spool_and_never_mutates_writers(self):
        value=self.adaptive(boundary='pre_render');result=value.run(1)
        self.assert_yielded(value,result)
        self.assertTrue(all(w.count==0 for w in self.writers))
        self.assertEqual(len(list((value.attempt/'spool').glob('*.spool'))),1)

    def test_shadow_boundaries_and_pre_replay_yield_give_no_phase_credit(self):
        for boundary,calls in (('before_shadow',0),('after_shadow',1),('before_spool_finish',8)):
            with self.subTest(boundary=boundary):
                # Separate complete fixture/ownership namespace for each boundary.
                case=AdaptiveTests('test_capture_yield_drains_queue_preserves_spool_and_never_mutates_writers')
                case.setUp()
                try:
                    value=case.adaptive(boundary=boundary);result=value.run(1)
                    case.assert_yielded(value,result)
                    self.assertEqual(len(case.clients[0].calls),calls)
                    self.assertTrue(all(w.count==0 for w in case.writers))
                finally:case.doCleanups()

    def test_completed_replay_then_yield_still_leaves_window_uncheckpointed(self):
        owner=self
        class RequestedAfterReplay(phase.PhaseExporter):
            def export_phase(self,*args):
                receipt=super().export_phase(*args);owner.request();return receipt
        value=self.adaptive(phase_factory=RequestedAfterReplay);result=value.run(1)
        self.assert_yielded(value,result)
        self.assertTrue(all(w.count==8 for w in self.writers))
        self.assertEqual(list((value.attempt/'spool').glob('*.spool')),[])

    def test_no_request_keeps_complete_native_one_phase_and_has_no_cleanup_ack(self):
        value=self.adaptive();result=value.run(1)
        self.assertTrue(result['complete']);self.assertNotIn('yielded_for_memory',result)
        self.assertEqual(subject.read(self.folder/'progress.json')['phases_done'],1)
        self.assertFalse((self.gate_root/'MEMORY_QUIESCED.json').exists());self.assert_closed()

    def test_request_during_cleanup_keeps_natural_complete_transaction_pending_parent_proof(self):
        value=self.adaptive();old=value.capture_factory
        def capture(item):
            result=old(item);close=result.close
            def closed():
                report=close();self.request();return report
            result.close=closed;return result
        value.capture_factory=capture;result=value.run(1)
        self.assertTrue(result['complete']);self.assertTrue(result['parent_completion_proof_required'])
        self.assertNotIn('yielded_for_memory',result);self.assertIsNone(self.gate.request)
        self.assertTrue((self.gate_root/'MEMORY_PRESSURE.json').exists())
        self.assertFalse((self.gate_root/'MEMORY_QUIESCED.json').exists())
        progress=subject.read(self.folder/'progress.json')
        self.assertEqual(progress['phases_done'],1)
        self.assertTrue(subject.pinned(progress['fast_completion'])['complete'])
        self.assertTrue(all(row['slots']==8 for row in progress['prefixes'].values()))
        self.assertIn('final-close',self.stages);self.assert_closed()
        # This pure worker control does not mint a parent exit/Job proof.
        self.assertFalse((self.gate_root/'PARENT_CLOSED_PROOF.json').exists())

    def test_capture_cleanup_failure_prevents_ack_and_progress(self):
        value=self.adaptive(boundary='pre_render');old=value.capture_factory
        def capture(item):
            result=old(item);close=result.close
            def broken():close();return dict(complete=False,remaining_owned_resources=1)
            result.close=broken;return result
        value.capture_factory=capture
        with self.assertRaisesRegex(RuntimeError,'cleanup/input verification failed'):value.run(1)
        self.assertFalse((self.gate_root/'MEMORY_QUIESCED.json').exists())
        self.assertFalse((self.folder/'progress.json').exists());self.assert_closed()

    def test_source_guard_remains_active_during_cleanup(self):
        value=self.adaptive(boundary='pre_render')
        def verify(stage):
            if stage=='final-close':raise RuntimeError('final source changed')
        value.verify_inputs=verify
        with self.assertRaisesRegex(RuntimeError,'final source changed'):value.run(1)
        self.assertFalse((self.gate_root/'MEMORY_QUIESCED.json').exists());self.assert_closed()

    def test_stop_requested_during_cleanup_prevents_ack_and_progress(self):
        value=self.adaptive(boundary='pre_render');old=value.capture_factory
        def capture(item):
            result=old(item);close=result.close
            def closed():
                report=close();value.stop_path.touch();return report
            result.close=closed;return result
        value.capture_factory=capture
        with self.assertRaisesRegex(RuntimeError,'STOP requested'):value.run(1)
        self.assertFalse((self.gate_root/'MEMORY_QUIESCED.json').exists())
        self.assertFalse((self.folder/'progress.json').exists());self.assert_closed()

    def test_stage_observer_polls_only_external_pre_render_and_released_pool(self):
        observed=[]
        stage=subject.adaptive_capture_stage(type('Gate',(),dict(poll=lambda self,name:observed.append(name)))())
        for name in ('before_pool','after_pool','pre_render','post_render','after_field_read','after_pool_release'):
            stage(name,arbitrary_metadata=1)
        self.assertEqual(observed,['pre_render','after_pool_release'])

    def test_cli_adaptive_multiphase_refuses_before_start_or_assets(self):
        args=[]
        for name in ('start-token','bank','out','scratch','cache','dll','build-manifest','python'):
            args.extend(('--'+name,str(self.outputs/name)))
        args.extend(('--source-ref','1'*40,'--action','mace_rest','--max-phases','2','--cooperative-memory'))
        with self.assertRaisesRegex(RuntimeError,'exactly one phase'):subject.main(args)
        self.assertFalse(self.bank.exists())

    def cli(self):
        args=[]
        for name in ('start-token','bank','out','scratch','cache','dll','build-manifest','python'):
            args.extend(('--'+name,str(self.outputs/name)))
        return args+['--source-ref','1'*40,'--action','mace_rest','--max-phases','1','--cooperative-memory']

    def test_cooperative_authority_refuses_before_start_and_heavy_import(self):
        with patch.object(subject,'authorize_cooperative_memory',side_effect=RuntimeError('authority refused')):
            with patch.dict(sys.modules,material_probe=NS(await_start=lambda path:self.fail('START must not run'))):
                with self.assertRaisesRegex(RuntimeError,'authority refused'):subject.main(self.cli())
        self.assertFalse(self.bank.exists());self.assertEqual(self.captures,[])

    def test_cooperative_authority_renews_after_start_before_heavy_import(self):
        events=[]
        def authority(**selection):
            self.assertEqual(selection,dict(action_readback=False))
            events.append('authority')
            if len(events)>1:raise RuntimeError('renewal refused')
        with patch.object(subject,'authorize_cooperative_memory',side_effect=authority):
            with patch.dict(sys.modules,material_probe=NS(await_start=lambda path:events.append('START'))):
                with self.assertRaisesRegex(RuntimeError,'renewal refused'):subject.main(self.cli())
        self.assertEqual(events,['authority','START','authority']);self.assertEqual(self.captures,[])

    def test_planned_role_and_exact_protocol_hashes_are_required_without_activating_role(self):
        calls=[]
        authority=dict(enabled=True,policySha256=subject.sha(FAST/'adaptive_memory.py'),
                       pressureGateSha256=subject.sha(FAST/'pressure_gate.py'))
        record=dict(stage='adaptive-export-phase',schema='cat-adaptive-export-phase-work-envelope/1')
        hold=dict(workEnvelope=record,adaptiveMemory=authority,cyclesConcurrentStatesFactor='0.25')
        # This fake covers the default HOLD path, never one-A0 capture authority.
        def released_hold(authority=None):
            self.assertIsNone(authority,'Fake default HOLD authority must be None')
            return hold
        safety=NS(require_released_hold=released_hold,
                  load_work_envelope=lambda value:NS(validate_pilot=lambda *a,**k:calls.append((a,k))))
        with patch.dict(os.environ,{'CYCLES_CONCURRENT_STATES_FACTOR':'0.25'}),patch.dict(sys.modules,resource_safety=safety):
            subject.authorize_cooperative_memory()
            self.assertEqual(calls[-1][1],dict(budget=6*2**30,resident=3*2**30,timeout=300,
                                             blender_threads=2,cycles_allocation_log=True,worker_runtime='blender'))
            for changed in (dict(enabled=1),dict(pressureGateSha256='0'*64),dict(policySha256='0'*64),dict(extra=True)):
                hold['adaptiveMemory']={**authority,**changed}
                with self.assertRaisesRegex(RuntimeError,'HOLD source authority'):subject.authorize_cooperative_memory()
            hold['adaptiveMemory']=authority;hold['workEnvelope']={**record,'stage':'adaptive-cpu-control'}
            with self.assertRaisesRegex(RuntimeError,'single-phase export role'):subject.authorize_cooperative_memory()

    def factor_authority(self):
        hold=dict(workEnvelope=dict(stage='adaptive-export-phase',schema='cat-adaptive-export-phase-work-envelope/1'),
            cyclesConcurrentStatesFactor='0.25',adaptiveMemory=dict(enabled=True,
                policySha256=subject.sha(FAST/'adaptive_memory.py'),
                pressureGateSha256=subject.sha(FAST/'pressure_gate.py')))
        calls=[]
        # This fake covers the default HOLD path, never one-A0 capture authority.
        def released_hold(authority=None):
            self.assertIsNone(authority,'Fake default HOLD authority must be None')
            return hold
        safety=NS(require_released_hold=released_hold,
            load_work_envelope=lambda value:NS(validate_pilot=lambda *a,**k:calls.append((a,k))))
        return hold,calls,safety

    def test_state_factor_missing_or_nonexact_refuses_before_START(self):
        hold,calls,safety=self.factor_authority()
        cases=((None,None),(None,'0.25'),('0.25',None),('0.5','0.25'),('0.25','0.5'),
               (.25,'0.25'),(True,'0.25'),('0.250','0.25'),('0.25','.25'))
        for declared,environment in cases:
            with self.subTest(hold=declared,environment=environment):
                hold.pop('cyclesConcurrentStatesFactor',None)
                if declared is not None:hold['cyclesConcurrentStatesFactor']=declared
                with patch.dict(os.environ,{}):
                    os.environ.pop('CYCLES_CONCURRENT_STATES_FACTOR',None)
                    if environment is not None:os.environ['CYCLES_CONCURRENT_STATES_FACTOR']=environment
                    with patch.dict(sys.modules,resource_safety=safety,
                        material_probe=NS(await_start=lambda path:self.fail('START must not run'))):
                        with self.assertRaisesRegex(RuntimeError,'Exact adaptive Cycles state factor'):
                            subject.main(self.cli())
        self.assertEqual(calls,[]);self.assertFalse(self.bank.exists());self.assertEqual(self.captures,[])

    def test_exact_state_factor_authorizes_without_environment_or_hold_mutation(self):
        hold,calls,safety=self.factor_authority();before=json.loads(json.dumps(hold))
        with patch.dict(os.environ,{'CYCLES_CONCURRENT_STATES_FACTOR':'0.25'}):
            environment=dict(os.environ)
            with patch.dict(sys.modules,resource_safety=safety):subject.authorize_cooperative_memory()
            self.assertEqual(dict(os.environ),environment)
        self.assertEqual(hold,before);self.assertEqual(len(calls),1)

    def test_state_factor_is_renewed_after_START_before_pressure_gate_or_assets(self):
        for changed in ('hold','environment'):
            with self.subTest(changed=changed):
                hold,calls,safety=self.factor_authority()
                def start(path):
                    if changed=='hold':hold['cyclesConcurrentStatesFactor']='0.5'
                    else:os.environ['CYCLES_CONCURRENT_STATES_FACTOR']='0.5'
                with patch.dict(os.environ,{'CYCLES_CONCURRENT_STATES_FACTOR':'0.25'}):
                    with patch.dict(sys.modules,resource_safety=safety,material_probe=NS(await_start=start)):
                        with self.assertRaisesRegex(RuntimeError,'Exact adaptive Cycles state factor'):
                            subject.main(self.cli())
                self.assertEqual(len(calls),1);self.assertEqual(self.captures,[])

    def test_action_readback_missing_field_preserves_false_default_and_refuses_true_HOLD(self):
        hold,calls,safety=self.factor_authority()
        with patch.dict(os.environ,{'CYCLES_CONCURRENT_STATES_FACTOR':'0.25'}):
            with patch.dict(sys.modules,resource_safety=safety):
                subject.authorize_cooperative_memory()
                self.assertEqual(len(calls),1)
                hold['actionReadback']=True
                with self.assertRaisesRegex(RuntimeError,'Adaptive action readback selection'):
                    subject.authorize_cooperative_memory()
        self.assertEqual(len(calls),1)

    def test_action_readback_requires_exact_bool_match_and_accepts_true(self):
        hold,calls,safety=self.factor_authority()
        with patch.dict(os.environ,{'CYCLES_CONCURRENT_STATES_FACTOR':'0.25'}):
            with patch.dict(sys.modules,resource_safety=safety):
                for declared,requested in ((False,True),(True,False),(1,True),(0,False),(None,False),(True,1)):
                    with self.subTest(declared=declared,requested=requested):
                        hold['actionReadback']=declared
                        with self.assertRaisesRegex(RuntimeError,'Adaptive action readback selection'):
                            subject.authorize_cooperative_memory(action_readback=requested)
                self.assertEqual(calls,[])
                hold['actionReadback']=True
                subject.authorize_cooperative_memory(action_readback=True)
                self.assertEqual(len(calls),1)

    def test_action_readback_selection_is_forwarded_and_renewed_after_START(self):
        for requested in (False,True):
            with self.subTest(requested=requested):
                hold,calls,safety=self.factor_authority();hold['actionReadback']=requested
                args=self.cli()
                if requested:
                    args[args.index('--action')+1]='lance_walk';args.append('--action-readback')
                def start(path):hold['actionReadback']=not requested
                with patch.dict(os.environ,{'CYCLES_CONCURRENT_STATES_FACTOR':'0.25'}):
                    with patch.dict(sys.modules,resource_safety=safety,material_probe=NS(await_start=start)):
                        with self.assertRaisesRegex(RuntimeError,'Adaptive action readback selection'):
                            subject.main(args)
                self.assertEqual(len(calls),1);self.assertEqual(self.captures,[])


if __name__=='__main__':unittest.main()
