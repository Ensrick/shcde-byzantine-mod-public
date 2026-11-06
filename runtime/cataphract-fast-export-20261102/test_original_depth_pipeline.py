"""Authored encoder routing controls; native/capture/service boundaries are fakes.

The actual worker Capture constructor, phase-factory expression, PhaseExporter,
queue, codec, spool and frozen Writer execute. No render or process is launched.
"""
import ast
from functools import partial
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace as NS
import unittest
from unittest.mock import patch
import zlib

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'runtime/cataphract-fast-export-20261102').is_dir())
FAST = ROOT / 'runtime/cataphract-fast-export-20261102'
sys.path.insert(0, str(FAST))
import test_phase_export as fixture


def source(name):
    return HERE / name if HERE != FAST else FAST / name


def load(name, filename):
    module = ModuleType(name)
    module.__file__ = str(FAST / filename)
    exec(compile(source(filename).read_bytes(), module.__file__, 'exec'), module.__dict__)
    return module


packet = load('original_depth_pipeline_packet', 'native_packet.py')
with patch.dict(sys.modules, native_packet=packet):
    phase = load('original_depth_pipeline_phase', 'phase_export.py')
worker_tree = ast.parse(source('action_export.py').read_bytes())
main = next(n for n in worker_tree.body if isinstance(n, ast.FunctionDef) and n.name == 'main')
capture_node = next(n for n in main.body if isinstance(n, ast.ClassDef) and n.name == 'Capture')
selection = next(n for n in main.body if isinstance(n, ast.Assign)
                 and any(isinstance(t, ast.Name) and t.id == 'encode' for t in n.targets))
driver = next(n.value for n in main.body if isinstance(n, ast.Assign)
              and any(isinstance(t, ast.Name) and t.id == 'driver' for t in n.targets))
phase_factory = next(k.value for k in driver.keywords if k.arg == 'phase_factory')


class Tests(unittest.TestCase):
    packets = fixture.Tests.packets

    def setUp(self):
        self.extra_writers = []
        fixture.Tests.setUp(self)

    def tearDown(self):
        for writers in self.extra_writers:
            for writer in writers.values():
                if not writer.data.closed:
                    writer.close()
        fixture.Tests.tearDown(self)

    def test_worker_capture_and_real_phase_queue_share_explicit_selection(self):
        for on in (False, True):
            with self.subTest(original_facing_groups=on):
                calls = []
                raw_capture = fixture.Capture()
                namespace = dict(args=NS(original_facing_groups=on), encode=packet.encode,
                    partial=partial, PhaseExporter=phase.PhaseExporter, pressure_gate=None,
                    cleanup_progress=None, scratch=object(), prepared=object(),
                    bpy=NS(data=NS(objects=object(), meshes=object())), identity=lambda: None,
                    freeze_snapshot_boundary=lambda *a, **k: 'owned-boundary')
                def create(*args, **kwargs):
                    calls.append((args, kwargs))
                    return raw_capture
                namespace['create_capture'] = create
                exec(compile(ast.Module(body=[selection, capture_node], type_ignores=[]),
                             str(source('action_export.py')), 'exec'), namespace)
                selected = namespace['encode']
                if on:
                    self.assertIsInstance(selected, partial)
                    self.assertIs(selected.func, packet.encode)
                    self.assertEqual(selected.keywords, {'original_facing_groups': True})
                    namespace['Capture']._original_plan_policy = object()
                else:
                    self.assertIs(selected, packet.encode)
                capture = namespace['Capture'](object())
                self.assertIs(calls[0][1]['encoder'], selected)
                self.assertEqual(set(calls[0][1]), {'full_inventory', 'prepared', 'encoder'} |
                                 ({'max_contexts', 'max_pixels', 'plan_policy'} if on else set()))
                if on:
                    self.assertEqual(calls[0][1]['max_contexts'], 30)
                    self.assertEqual(calls[0][1]['max_pixels'], 2 * 2**20)
                constructor = eval(compile(ast.Expression(phase_factory), str(source('action_export.py')), 'eval'), namespace)
                if on:
                    self.assertIs(constructor.func, phase.PhaseExporter)
                    self.assertIs(constructor.keywords['encoder'], selected)
                else:
                    self.assertIs(constructor, phase.PhaseExporter)
                # Each arm has fresh Writers and its own spool, with unchanged640 domain.
                folder = self.root / ('on' if on else 'off')
                folder.mkdir()
                writers = {k: fixture.Writer(folder, k, 0) for k in (*fixture.KEYS, *fixture.SHADOWS)}
                self.extra_writers.append(writers)
                exporter = constructor(capture, writers, fixture.Client(), folder / 'spool')
                queues = []
                real_queue = phase.PacketEncodePipeline
                def queue(**kwargs):
                    self.assertIs(kwargs['encoder'], selected)
                    queues.append(kwargs['encoder'])
                    return real_queue(**kwargs)
                old_fields = fixture.raw_fields
                def fields(key, face):
                    rgba, depth, team, origin = old_fields(key, face)
                    depth[:] = np.float32(29.6825008392334)
                    return rgba, depth, team, origin
                with patch.object(phase, 'PacketEncodePipeline', side_effect=queue), patch.object(fixture, 'raw_fields', fields):
                    exporter.export_phase(0, 0)
                self.assertEqual(queues, [selected])
                self.assertTrue(all(w.count == 8 for w in writers.values()))
                values = self.packets(writers[fixture.KEYS[0]])
                raw = zlib.decompress(values[0][16:], -15)
                pixels = np.frombuffer(raw, dtype=np.dtype([('fields', '<f2', (5,)), ('depth', '<u2')]))
                np.testing.assert_array_equal(pixels['depth'], np.full(len(pixels), 29682 if on else 29683, np.uint16))

    def test_phase_default_encoder_is_lazy_and_invalid_explicit_encoder_refuses(self):
        with self.assertRaisesRegex(TypeError, 'encoder must be callable'):
            phase.PhaseExporter(self.capture, self.writers, self.client, self.root / 'bad', encoder=object())
        exporter = phase.PhaseExporter(self.capture, self.writers, self.client, self.root / 'lazy')
        sentinel = object()
        def stop_at_queue(**kwargs):
            self.assertIs(kwargs['encoder'], sentinel)
            raise RuntimeError('Stopped before any queue or encode')
        with patch.object(phase, 'encode', sentinel), patch.object(phase, 'PacketEncodePipeline', side_effect=stop_at_queue):
            with self.assertRaisesRegex(RuntimeError, 'Stopped before any queue'):
                exporter.export_phase(0, 0)
        self.assertTrue(all(w.count == 0 for w in self.writers.values()))


if __name__ == '__main__':
    unittest.main()
