"""Actual action/phase/codec/Writer + existing action scope; fake native IO.

The manager, source/image reads, Blender snapshot and shadow service are explicit
substitutes. These controls establish production orchestration, not native
raw-float/final-pixel equality or resource/45-minute qualification.
"""
import ast
import copy
from pathlib import Path
import sys
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import action_export as subject
import action_export_readback as policy
import test_action_export as actions
import test_action_readback as scope_tests
from execution_inputs import ExecutionInputs, Input
from test_pool_readback import FakeManager


class Images:
    fail = False
    def __init__(self, *args, **kwargs): self.events = EVENTS
    def begin_bookend(self): self.events.append('images.begin'); return copy.deepcopy(ENTRY['image_bookend'])
    def finish_bookend(self): self.events.append('images.end'); return dict(preserved=not self.fail)


class Tests(unittest.TestCase):
    recipe = actions.Tests.recipe
    client = actions.Tests.client
    writer = actions.Tests.writer
    exporter = actions.Tests.exporter
    progress = actions.Tests.progress
    folder = actions.Tests.folder

    def setUp(self):
        actions.Tests.setUp(self)
        self.item = subject.catalog_action(self.catalog, 'lance_walk')
        self.events = []
        global EVENTS, ENTRY
        EVENTS = self.events
        Images.fail = False
        self.addCleanup(setattr,Images,'fail',False)
        _, ENTRY, self.main = scope_tests.fixture()
        ENTRY['source_guard']['native_canvas'] = dict(width=8, height=8)
        ENTRY['source_guard']['source'] = self.item
        self.scope_patches = [patch('pool_readback.CyclesReadback', FakeManager),
            patch('image_residency.ImageResidency', Images)]
        for value in self.scope_patches: value.start(); self.addCleanup(value.stop)
        FakeManager.instances = []

    def capture(self, item):
        inner, _, _ = scope_tests.fixture()
        native = actions.native.Capture()
        inner.__dict__.update(native.__dict__)
        inner.matrices = {}
        inner.images = NS(keys={})
        inner._events = self.events
        inner.render_backend = None
        def snapshot(frame):
            self.events.append(('snapshot', frame, inner.render_backend is not None))
            backend = inner.render_backend
            if backend is not None: backend.begin_pose(frame)
            inner.phase = frame; inner.snapshots.append(frame)
            if getattr(self, 'snapshot_fail', False) and len(inner.snapshots) == 2:
                raise RuntimeError('parked snapshot failure')
            if backend is not None: backend.end_pose(frame)
        inner.snapshot = snapshot
        def stream(consume, *, mode):
            backend = inner.render_backend
            self.assertIsNotNone(backend)
            backend.render(mode, (4,3))
            self.events.append(('stream', inner.phase))
            if getattr(self, 'stream_fail', False) and len(inner.snapshots) == 2:
                raise RuntimeError('phase two stream failure')
            return actions.native.Capture.stream_fields(inner, consume, mode=mode)
        inner.stream_fields = stream
        inner.verify = lambda: copy.deepcopy(ENTRY['source_guard'])
        def close():
            self.assertIsNone(inner.render_backend)
            self.events.append('capture.close'); inner.closed = True
        inner.close = close
        # Compile the actual production forwarding wrapper, including its
        # readback_capture property; no substitute __getattr__ adapter.
        main = next(n for n in ast.parse(Path(subject.__file__).read_bytes()).body
                    if isinstance(n, ast.FunctionDef) and n.name == 'main')
        node = next(n for n in main.body if isinstance(n, ast.ClassDef) and n.name == 'Capture')
        namespace = dict(need=subject.need,cleanup_progress=None,clear_owned_snapshot=lambda *a, **k: dict(complete=True),
            bpy=NS(data=NS(objects=[], meshes=[])), identity=lambda: self.main, nullcontext=subject.nullcontext)
        exec(compile(ast.Module(body=[node], type_ignores=[]), subject.__file__, 'exec'), namespace)
        wrapper = namespace['Capture'].__new__(namespace['Capture'])
        wrapper.capture, wrapper.boundary = inner, None
        self.captures.append(inner)
        self.bpy = NS(data=NS(filepath=self.main[0],scenes=[inner.s],images=[],materials=[]),
                      context=NS(scene=inner.s),events=self.events)
        return wrapper

    def readback(self, wrapper, guard):
        self.events.append('scope.construct')
        (self.outputs/'entry.json').write_bytes(b'pure test committed execution input')
        with patch('execution_inputs.INPUTS',(Input('entry.json'),)):
            execution = ExecutionInputs(self.outputs,'a'*40,'lance_walk',
                blob_reader=lambda *args:b'pure test committed execution input')
        # Keep the actual existing manager boundary a fake throughout scope
        # construction and render/close; no bpy/cycles API is invoked.
        with patch.dict(sys.modules, {'bpy':self.bpy, 'cycles':NS()}):
            scope = policy.action_scope(wrapper,guard,bpy=self.bpy,execution=execution,
                source_ref='a'*40,identity=lambda:self.main,verify_inputs=self.stages.append)
        scope.manager._check = lambda:None
        scope.manager._busy, scope.manager._job, scope.manager._fields = False, None, None
        self.scope = scope
        return scope

    def run_direct(self, count=2):
        exporter = self.exporter(phase_factory=actions.native.PhaseExporter)
        exporter.readback_factory = self.readback
        return exporter.run(count)

    def test_real_phase_queue_and_writer_reuse_one_inner_action_scope(self):
        result = self.run_direct()
        self.assertTrue(result['complete'])
        self.assertEqual(self.captures[0].snapshots, [0,1])
        self.assertEqual([e for e in self.events if isinstance(e,tuple) and e[0]=='snapshot'],
                         [('snapshot',0,False),('snapshot',1,True)])
        self.assertLess(self.events.index(('snapshot',0,False)),self.events.index('scope.construct'))
        self.assertEqual(len(FakeManager.instances),1)
        self.assertEqual(self.events.count('manager.enter'),1)
        self.assertEqual(self.events.count('manager.restore'),1)
        self.assertLess(self.events.index('manager.restore'),self.events.index('capture.close'))
        self.assertEqual(self.scope.record['pose_transitions'],1)
        self.assertEqual((self.scope.record['calls'],result['action_readback']['complete']),(2,True))
        self.assertEqual(self.events.count('images.begin'),1); self.assertEqual(self.events.count('images.end'),1)
        progress=self.progress()
        self.assertEqual(progress['phases_done'],2)
        self.assertTrue(all(row['slots']==16 for row in progress['prefixes'].values()))
        self.assertEqual(subject.pinned(progress['fast_policy'])['readback_scope'],'action-direct-v1')
        self.assertFalse(progress['quality_equivalence_verified'])

    def test_phase_two_failure_closes_scope_before_pool_and_never_checkpoints(self):
        self.stream_fail = True
        with self.assertRaisesRegex(RuntimeError,'phase two stream failure'): self.run_direct()
        self.assertTrue(self.scope.closed);self.assertTrue(self.captures[0].closed)
        self.assertFalse((self.folder/'progress.json').exists())
        self.assertLess(self.events.index('manager.restore'),self.events.index('capture.close'))

    def test_parked_snapshot_failure_closes_existing_scope_without_checkpoint(self):
        self.snapshot_fail = True
        with self.assertRaisesRegex(RuntimeError,'parked snapshot failure'): self.run_direct()
        self.assertTrue(self.scope.closed);self.assertTrue(self.captures[0].closed)
        self.assertFalse((self.folder/'progress.json').exists())

    def test_failed_enter_and_failed_close_preserve_pool_without_checkpoint(self):
        exporter=self.exporter(phase_factory=actions.native.PhaseExporter)
        class Failed:
            record={};closed=False
            def __enter__(self): raise RuntimeError('failed scope entry')
            def close(self): raise RuntimeError('failed scope close')
        exporter.readback_factory=lambda *args:Failed()
        with self.assertRaisesRegex(RuntimeError,'failed scope entry'):exporter.run(1)
        self.assertFalse(self.captures[0].closed)
        self.assertFalse((self.folder/'progress.json').exists())
        end=subject.read(exporter.attempt/'END.json')
        self.assertTrue(any('preserved' in error for error in end['cleanup_errors']))

    def test_changed_source_or_images_refuse_release_and_preserve_pool(self):
        for fault in ('source','images'):
            with self.subTest(fault=fault):
                original=self.readback
                def bad(*args):
                    scope=original(*args)
                    if fault=='source':
                        self.captures[-1].verify=lambda:dict(ENTRY['source_guard'],source={})
                    else: Images.fail=True
                    return scope
                exporter=self.exporter(phase_factory=actions.native.PhaseExporter);exporter.readback_factory=bad
                with self.assertRaisesRegex(RuntimeError,'source identity|image/node/payload bookend'):exporter.run(1)
                self.assertFalse(self.captures[-1].closed)
                self.assertFalse((self.folder/'progress.json').exists())
                # The fake native boundary owns no real handles; retain failed
                # diagnostics while selecting a fresh test-only destination.
                self.bank=self.root/('bank_after_'+fault)

    def test_resume_cannot_mix_stock_and_action_transport(self):
        self.run_direct(1)
        before=subject.pin(self.folder/'progress.json');calls=self.writer_calls
        with self.assertRaisesRegex(RuntimeError,'readback transport changed'):self.exporter().run(1)
        self.assertEqual(subject.pin(self.folder/'progress.json'),before)
        self.assertEqual(self.writer_calls,calls)

    def test_missing_phase_hook_refuses_claiming_a_direct_checkpoint(self):
        class MissingHook(actions.FinitePhase):
            def __init__(self,*args,after_snapshot):super().__init__(*args)
        exporter=self.exporter(phase_factory=MissingHook);exporter.readback_factory=self.readback
        with self.assertRaisesRegex(RuntimeError,'scope was not active'):exporter.run(1)
        self.assertFalse((self.folder/'progress.json').exists())
        self.assertEqual(self.events.count('scope.construct'),0)


if __name__=='__main__':unittest.main()
