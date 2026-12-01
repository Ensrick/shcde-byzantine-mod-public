"""Tiny authored constructor diagnostics controls; no model/native execution."""
import ast
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
from types import ModuleType, SimpleNamespace as NS
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'runtime/cataphract-fast-export-20261102').is_dir())
FAST = ROOT / 'runtime/cataphract-fast-export-20261102'
SOURCE = HERE / 'action_export.py' if HERE != FAST else FAST / 'action_export.py'
subject = ModuleType('capture_profile_under_test')
subject.__file__ = str(FAST / 'action_export.py')
exec(compile(SOURCE.read_bytes(), subject.__file__, 'exec'), subject.__dict__)


class Tests(unittest.TestCase):
    def setUp(self):
        folder = ROOT / '_work/cataphract-fast-export-20261102/constructor_capture_profile_source/tests'
        folder.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=folder)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.output = self.root / 'CONSTRUCTION_PROFILE.json'

    def test_optional_hold_flag_is_exact_bool_and_missing_is_off(self):
        self.assertIs(subject.construction_profile_option({}), False)
        self.assertIs(subject.construction_profile_option({'constructionProfile': False}), False)
        self.assertIs(subject.construction_profile_option({'constructionProfile': True}), True)
        for value in (None, 0, 1, 'true', [], {}):
            with self.subTest(value=value), self.assertRaisesRegex(RuntimeError, 'exact bool'):
                subject.construction_profile_option({'constructionProfile': value})

    def test_only_constructor_is_profiled_and_same_result_args_are_returned(self):
        value, argument, keyword = object(), object(), object()
        calls = []
        def constructor(*args, **kwargs):
            calls.append((args, kwargs))
            sum(range(50))
            return value
        result = subject.profile_capture_constructor(constructor, argument, flag=keyword, output=self.output)
        self.assertIs(result, value)
        self.assertEqual(calls, [((argument,), {'flag': keyword})])
        raw = self.output.read_bytes()
        report = json.loads(raw)
        self.assertTrue(report['constructor_returned'])
        self.assertFalse(report['profiling_overhead_isolated'])
        self.assertIsNone(report['error'])
        self.assertLessEqual(len(raw), 65536)
        for key in ('top30_self', 'top30_cumulative'):
            self.assertLessEqual(len(report[key]), 30)
            self.assertTrue(any(row['function'] == 'constructor' for row in report[key]))
            self.assertTrue(all(set(row) == {'filename', 'line', 'function', 'calls',
                'recursive_calls', 'self_seconds', 'cumulative_seconds'} for row in report[key]))
        self.assertEqual([p.name for p in self.root.iterdir()], ['CONSTRUCTION_PROFILE.json'])

    def test_constructor_primary_exception_is_same_and_failure_report_is_saved(self):
        error = RuntimeError('original constructor failure')
        def constructor():
            raise error
        with self.assertRaises(RuntimeError) as caught:
            subject.profile_capture_constructor(constructor, output=self.output)
        self.assertIs(caught.exception, error)
        report = json.loads(self.output.read_bytes())
        self.assertFalse(report['constructor_returned'])
        self.assertIn('original constructor failure', report['error'])

    def test_publication_and_stderr_failure_never_mask_result_or_primary(self):
        self.output.write_bytes(b'preserved prior evidence')
        value = object()
        class BrokenErrorStream:
            def write(self, text):
                raise OSError('injected stderr failure')
            def flush(self):
                raise OSError('injected stderr failure')
        with patch.object(sys, 'stderr', BrokenErrorStream()):
            self.assertIs(subject.profile_capture_constructor(lambda: value, output=self.output), value)
        error = RuntimeError('primary is retained')
        def fail():
            raise error
        with self.assertRaises(RuntimeError) as caught:
            subject.profile_capture_constructor(fail, output=self.output)
        self.assertIs(caught.exception, error)
        self.assertIn('diagnostic failed', error.__notes__[0])
        self.assertEqual(self.output.read_bytes(), b'preserved prior evidence')

    def test_actual_capture_constructor_routes_off_directly_and_on_through_profile(self):
        tree = ast.parse(SOURCE.read_bytes())
        main = next(n for n in tree.body if getattr(n, 'name', None) == 'main')
        capture = next(n for n in main.body if isinstance(n, ast.ClassDef) and n.name == 'Capture')
        # Select the actual profile activation block's immediate assignment;
        # an enclosing cooperative-memory block also contains unrelated setup.
        activation = next(n for n in ast.walk(main) if isinstance(n, ast.If) and
            any(isinstance(x, ast.Assign) and any(isinstance(t, ast.Attribute) and
                t.attr == '_construction_profile_path' for t in x.targets) for x in n.body))
        prerequisite = next(n for n in ast.walk(main) if isinstance(n, ast.ImportFrom)
            and n.module == 'resource_safety' and any(x.name == 'require_released_hold' for x in n.names))
        for on in (False, True):
            with self.subTest(on=on):
                events, calls = [], []
                result = NS()
                def create(*args, **kwargs):
                    events.append('create_capture')
                    calls.append((args, kwargs))
                    return result
                def freeze(*args, **kwargs):
                    events.append('freeze_boundary')
                    self.assertIs(args[0], result)
                    return 'boundary'
                output = self.root / ('on' if on else 'off')
                output.mkdir()
                namespace = dict(subject.__dict__, pressure_gate=None, cleanup_progress=None, raw_a0=None,
                    create_capture=create, scratch=object(), prepared=object(), encode=object(),
                    freeze_snapshot_boundary=freeze, identity=lambda: None,
                    bpy=NS(data=NS(objects=object(), meshes=object())),
                    args=NS(cooperative_memory=True, out=output))
                exec(compile(ast.Module(body=[capture], type_ignores=[]), str(SOURCE), 'exec'), namespace)
                def released(authority=None):
                    self.assertIsNone(authority, 'The ordinary constructor test must not supply RawA0 authority')
                    return {'constructionProfile': on}
                safety = NS(require_released_hold=released)
                with patch.dict(sys.modules, resource_safety=safety):
                    exec(compile(ast.Module(body=[prerequisite, activation], type_ignores=[]), str(SOURCE), 'exec'), namespace)
                with patch.object(subject, 'profile_capture_constructor', wraps=subject.profile_capture_constructor) as profile:
                    namespace['profile_capture_constructor'] = profile
                    wrapped = namespace['Capture']('action')
                self.assertIs(wrapped.capture, result)
                self.assertEqual(events, ['create_capture', 'freeze_boundary'])
                self.assertEqual(calls, [(('action', namespace['scratch']), dict(full_inventory=True,
                    prepared=namespace['prepared'], encoder=namespace['encode']))])
                self.assertEqual(profile.call_count, int(on))
                self.assertEqual((output / 'CONSTRUCTION_PROFILE.json').exists(), on)


if __name__ == '__main__':
    unittest.main()
