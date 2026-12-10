"""Actual main ordering; START, runtime service and asset import are fake."""
import builtins
from pathlib import Path
import sys
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import action_export as subject
from git_batch_reader import GitBatchReader
import test_action_export as actions
import test_adaptive_action as adaptive


class AssetBoundary(Exception):pass


class ShadowPreflightTests(unittest.TestCase):
    cli=adaptive.AdaptiveTests.cli

    def setUp(self,*,action_subject=None):
        actions.Tests.setUp(self,action_subject=subject if action_subject is None else action_subject)
        self.events=[];self.runtime_error=None;self.paths=[];self.preflight_args=None
        self.proof=dict(complete=True,closed=True,child_exited_zero=True,ready={'runtime':{'pillow':'12.3.0'}})

    def main(self):
        owner=self;original=builtins.__import__
        class Client:
            @staticmethod
            def preflight_runtime(*args,**kwargs):
                owner.events.append('runtime');owner.preflight_args=args
                if owner.runtime_error is not None:raise owner.runtime_error
                return owner.proof
        def imported(name,*args,**kwargs):
            if name=='bpy':self.events.append('asset-import');raise AssetBoundary()
            return original(name,*args,**kwargs)
        def pin_sources(ref,paths):self.events.append('source-pins');self.paths.extend(paths);return {}
        def execution(*args, committed_reader):
            self.assertIs(committed_reader, GitBatchReader)
            self.events.append('execution')
            return NS()
        token=self.outputs/'start-token'
        modules=dict(material_probe=NS(await_start=lambda path:self.events.append('START')),
            pressure_gate=NS(PressureGate=NS(from_start=lambda path:NS(token=token)),
                _read=lambda path:({'jobCommitLimitBytes':subject.ADAPTIVE_JOB_BYTES},'fake-start')),
            hybrid_batch_probe=NS(pin_sources=pin_sources,source_paths=lambda:[]),
            execution_inputs=NS(ExecutionInputs=execution),shadow_client=NS(ShadowClient=Client))
        with patch.dict(sys.modules,modules),patch.object(builtins,'__import__',imported):
            with patch.object(subject,'authorize_cooperative_memory',side_effect=lambda **selection:self.events.append('authority')):
                subject.main(self.cli())

    def test_wrong_runtime_refuses_after_START_before_asset_import(self):
        self.runtime_error=RuntimeError('Wrong frozen shadow runtime')
        with self.assertRaisesRegex(RuntimeError,'Wrong frozen shadow runtime'):self.main()
        self.assertEqual(self.events,['authority','START','authority','source-pins','execution','runtime'])
        self.assertFalse((self.outputs/'out').exists())

    def test_closed_runtime_proof_precedes_assets_and_pins_runtime_lock(self):
        with self.assertRaises(AssetBoundary):self.main()
        self.assertEqual(self.events,['authority','START','authority','source-pins','execution','runtime','asset-import'])
        self.assertTrue(any(path.name=='SHADOW_RUNTIME_LOCK.json' for path in self.paths))
        self.assertEqual(self.preflight_args,(self.outputs/'python',self.outputs/'dll',
            self.outputs/'build-manifest',self.outputs/'shadow_preflight'))
        self.assertEqual(subject.read(self.outputs/'SHADOW_RUNTIME_PREFLIGHT.json'),self.proof)
        self.assertFalse((self.outputs/'out').exists())

    def test_nonzero_or_unclosed_runtime_proof_cannot_reach_asset_import(self):
        for field in ('complete','closed','child_exited_zero'):
            for invalid in (False,1):
                with self.subTest(field=field,invalid=invalid):
                    self.proof[field]=invalid;self.events=[]
                    with self.assertRaisesRegex(RuntimeError,'Closed shadow runtime preflight'):self.main()
                    self.assertNotIn('asset-import',self.events)
                    self.proof[field]=True

    def test_prior_runtime_evidence_is_not_overwritten(self):
        path=self.outputs/'SHADOW_RUNTIME_PREFLIGHT.json';path.write_bytes(b'preserved')
        with self.assertRaises(FileExistsError):self.main()
        self.assertEqual(path.read_bytes(),b'preserved')
        self.assertNotIn('asset-import',self.events)

    def test_runtime_proof_changed_after_admission_refuses_before_capture(self):
        fixture=actions.Tests('test_guard_or_cleanup_failure_never_publishes_window')
        if self.fixture_output is not None:
            # Manual setUp can fail after registering owned patches/resources.
            self.addCleanup(lambda:self.assertTrue(fixture.doCleanups(),'Owned nested fixture cleanup failed'))
        fixture.setUp()
        try:
            value=fixture.exporter();path=fixture.outputs/'preflight.json'
            subject.save(path,self.proof);value.provenance['shadow_runtime_preflight']=subject.pin(path)
            path.write_bytes(b'changed')
            with self.assertRaisesRegex(RuntimeError,'provenance pin changed'):value.run(1)
            self.assertEqual(fixture.captures,[])
            self.assertFalse((fixture.folder/'progress.json').exists());fixture.assert_closed()
        finally:
            cleaned=fixture.doCleanups()
            if self.fixture_output is not None:
                self.assertTrue(cleaned,'Owned nested fixture cleanup failed')


if __name__=='__main__':unittest.main()
