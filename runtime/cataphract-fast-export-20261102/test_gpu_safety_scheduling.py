"""Real tiny worker/main/hash guards; explicitly fake Blender/Job/GDI/Git boundaries."""
from contextlib import ExitStack
from copy import deepcopy
import hashlib
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import Mock, patch

HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'runtime/cataphract-fast-export-20261102').is_dir())
FAST=ROOT/'runtime/cataphract-fast-export-20261102'
sys.path.insert(0,str(FAST))
import test_gpu_safety_probe as legacy
subject=types.ModuleType('cat_gpu_safety_scheduling_candidate')
subject.__file__=str(FAST/'gpu_safety_probe.py')
exec(compile((HERE/'gpu_safety_probe.py').read_bytes(),subject.__file__,'exec'),subject.__dict__)
legacy.subject=subject


class Tests(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory(prefix='gpu-priority-worker-test-',dir=ROOT/'_work/cataphract-fast-export-20261102')
        self.addCleanup(temporary.cleanup);self.root=Path(temporary.name);self.fast=self.root/'fast';self.fast.mkdir()
        self.helper=self.fast/'gpu_process_priority.py';self.helper.write_text('# Explicit fake source bytes; not executed.\n')
        self.hold={'workEnvelope':{},'gpuScheduling':dict(schema='cat-owned-gpu-scheduling/1',priorityClass=1,
            helperSha256=hashlib.sha256(self.helper.read_bytes()).hexdigest())}
        self.events=[];self.source_calls=[];self.observed=1;self.saved=None;self.operation=None
        owner=self
        class Fixture:
            def __init__(self,*args,**kw):
                owner.events.append('construct');self.device_id='fake';self.log_nonce='fake'
                self.result=dict(stage='fake_render',errors=[],cleanup_errors=[],api_supported=True,gpu_execution_verified=False)
            def run(self):
                owner.events.append('run')
                if owner.operation:owner.operation()
            def close(self):
                owner.events.append('close');self.result.update(cleanup=dict(complete=True),gpu_preferences_restored=True)
        class Api:
            k=types.SimpleNamespace(GetCurrentProcess=lambda:99)
            def query(self,handle):
                owner.assertEqual(handle,99);owner.events.append('query')
                if isinstance(owner.observed,Exception):raise owner.observed
                return owner.observed
        self.module=types.SimpleNamespace(__file__=str(self.helper),NativeApi=Api)
        self.out=self.root/'run/numeric';self.out.parent.mkdir();(self.out.parent/'stderr.log').write_bytes(b'fake native log')
        self.argv=legacy.native_argv()+['--','--out',str(self.out),'--start-token',str(self.root/'START'),'--source-ref','a'*40]
        self.stack=ExitStack();self.addCleanup(self.stack.close)
        for obj,name,value in ((subject,'HERE',self.fast),(subject,'WORK',self.root),(subject,'GpuSafetyFixture',Fixture)):
            self.stack.enter_context(patch.object(obj,name,value))
        self.stack.enter_context(patch.object(subject.safety,'require_released_hold',side_effect=lambda:deepcopy(self.hold)))
        self.stack.enter_context(patch.object(subject.safety,'load_work_envelope',return_value=Mock()))
        self.stack.enter_context(patch.object(subject,'allocation_unit',return_value=4096))
        self.stack.enter_context(patch.object(subject,'native_contract'))
        self.stack.enter_context(patch.object(subject,'official_signature',return_value={}))
        self.stack.enter_context(patch.object(subject,'check_output',return_value=0))
        self.stack.enter_context(patch.object(subject,'parse_native_log',return_value={}))
        def pins(ref,paths):
            self.source_calls.append(tuple(paths));return {str(p):'fake-Git-pin' for p in paths}
        self.stack.enter_context(patch.object(subject,'pin_sources',side_effect=pins))
        def save(path,value):self.saved=deepcopy(value)
        self.stack.enter_context(patch.object(subject,'save',side_effect=save))
        self.stack.enter_context(patch.dict(sys.modules,{'bpy':types.SimpleNamespace(),'cycles':types.SimpleNamespace(),
            'assembly_probe':types.SimpleNamespace(await_budget=lambda token:4*2**30),
            'gpu_process_priority':self.module}))
        self.stack.enter_context(patch.object(sys,'argv',self.argv))

    def test_enabled_query_is_after_real_run_boundary_before_close_and_pinned(self):
        subject.main()
        self.assertEqual(self.events,['construct','run','query','close'])
        self.assertEqual([len(p) for p in self.source_calls],[4,5,5])
        self.assertIn(self.helper,self.source_calls[-1])
        self.assertEqual(self.saved['gpu_scheduling_after_context']['priority_class'],1)
        self.assertIs(self.saved['gpu_scheduling_after_context']['read_only'],True)
        self.assertTrue(self.saved['complete'])

    def test_default_none_omits_import_query_proof_and_extra_source(self):
        self.hold.pop('gpuScheduling');self.module.NativeApi=Mock(side_effect=AssertionError('Unexpected GDI'))
        subject.main();self.assertEqual(self.events,['construct','run','close'])
        self.module.NativeApi.assert_not_called();self.assertNotIn('gpu_scheduling_after_context',self.saved)
        self.assertEqual([len(p) for p in self.source_calls],[4,4])

    def test_malformed_authority_refuses(self):
        original=deepcopy(self.hold)
        for selected in (False,{},dict(original['gpuScheduling'],priorityClass=True),
                dict(original['gpuScheduling'],priorityClass=2),dict(original['gpuScheduling'],extra=1)):
            with self.subTest(selected=selected),self.assertRaises(RuntimeError):
                subject.gpu_scheduling_sources(dict(gpuScheduling=selected))

    def test_helper_hash_mismatch_refuses_before_fixture(self):
        self.helper.write_text('# Changed helper bytes')
        with self.assertRaisesRegex(RuntimeError,'helper hash'):subject.main()
        self.assertEqual(self.events,[])

    def test_wrong_priority_and_query_error_preserve_cleanup_failure_receipt(self):
        for value in (2,True,OSError('inaccessible GDI')):
            self.events=[];self.observed=value
            with self.subTest(value=value),self.assertRaisesRegex(RuntimeError,'incomplete'):subject.main()
            self.assertEqual(self.events,['construct','run','query','close'])
            self.assertFalse(self.saved['complete']);self.assertTrue(self.saved['errors'])
            self.assertNotIn('gpu_scheduling_after_context',self.saved)

    def test_authority_changed_after_run_refuses_before_query(self):
        self.operation=lambda:self.hold['gpuScheduling'].update(priorityClass=2)
        with self.assertRaisesRegex(RuntimeError,'incomplete'):subject.main()
        self.assertEqual(self.events,['construct','run','close']);self.assertTrue(self.saved['errors'])

    def test_helper_changed_after_run_refuses_before_query(self):
        self.operation=lambda:self.helper.write_text('# Changed after render')
        with self.assertRaisesRegex(RuntimeError,'incomplete'):subject.main()
        self.assertEqual(self.events,['construct','run','close']);self.assertTrue(self.saved['errors'])

    def test_foreign_import_module_refuses_before_GDI_query(self):
        self.module.__file__=str(self.root/'foreign.py')
        with self.assertRaisesRegex(RuntimeError,'incomplete'):subject.main()
        self.assertEqual(self.events,['construct','run','close']);self.assertTrue(self.saved['errors'])


if __name__=='__main__':unittest.main()
