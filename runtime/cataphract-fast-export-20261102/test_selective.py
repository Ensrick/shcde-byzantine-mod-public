"""Actual subset adapter with a controlled native constructor/scene boundary."""
import ast
from datetime import datetime, timezone
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest

HERE = Path(__file__).resolve().parent


class Object:
    def __init__(self, name):
        self.name, self.type, self.hide_render = name, 'MESH', False

    def as_pointer(self):
        return id(self)


class Native:
    def __init__(self, *_args, **_kwargs):
        self.received_options = _kwargs
        self.cases, self.clones, self.tiles = {}, {}, {}
        self.actual_selections = []
        self.objects = {'shared': Object('shared')}
        for index in range(74):
            key = 'case_' + str(index)
            self.objects['mesh_' + key] = Object('mesh_' + key)
            self.add(key)
        self.s = SimpleNamespace(objects=list(self.objects.values()))
        self.sources = {name: self.objects[name]
                        for case in self.cases.values() for name in case['objects']}
        assert len(self.cases) == 74

    def add(self, key):
        self.actual_selections.append(key)
        self.cases[key] = dict(objects={'shared', 'mesh_' + key},
                              slots={'shared': [1], 'mesh_' + key: [2]},
                              groups={'shared': 'core', 'mesh_' + key: 'horse'})

    def snapshot(self, _frame):
        self.objects['mesh_case_73'].hide_render = False  # Unselected donor callback.
        self.clones = {name: Object('clone_' + name) for name in self.sources}
        self.s.objects.extend(self.clones.values())

    def diagnostics(self):
        return dict(frozen_snapshot_and_batch=True)


def adapter():
    tree = ast.parse((HERE / 'selective.py').read_text(encoding='utf-8'))
    cls = next(node for node in tree.body if isinstance(node, ast.ClassDef))
    scope = dict(staged=SimpleNamespace(LowMemoryCapture=Native))
    exec(compile(ast.Module(body=[cls], type_ignores=[]), 'selective.py', 'exec'), scope)
    return scope['SelectiveCapture']


class SelectiveTests(unittest.TestCase):
    def test_selected_full_context_union_and_order(self):
        actor = adapter()({}, 'scratch', selected=['case_2', 'case_3', 'case_2'])
        self.assertEqual(list(actor.cases), ['case_2', 'case_3'])
        self.assertEqual(set(actor.sources), {'shared', 'mesh_case_2', 'mesh_case_3'})
        self.assertEqual(actor.cases['case_2']['slots']['mesh_case_2'], [2])
        self.assertEqual(actor.actual_selections, ['case_2', 'case_3'])

    def test_invalid_domain_refuses(self):
        for keys in ([], ['unknown'], [str(i) for i in range(11)]):
            with self.subTest(keys=keys), self.assertRaises(ValueError):
                adapter()({}, 'scratch', selected=keys)

    def test_prepared_references_are_forwarded_without_mutation_or_implicit_rebuild(self):
        prepared = dict(refs={'source': 1}, donors={'source': 2})
        actor = adapter()({}, 'scratch', selected=['case_2'], prepared=prepared)
        self.assertIs(actor.received_options['refs'], prepared['refs'])
        self.assertIs(actor.received_options['donors'], prepared['donors'])
        for bad in ({}, dict(refs={}, donors={}), dict(refs={'source': 1}),
                    dict(refs={'source': 1}, donors={'source': 2}, unexpected=1)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                adapter()({}, 'scratch', selected=['case_2'], prepared=bad)

    def test_construction_hides_unselected_donors(self):
        actor = adapter()({}, 'scratch', selected=['case_2'])
        self.assertTrue(all(ob.hide_render for ob in actor.s.objects))

    def test_snapshot_hides_callback_revealed_donor(self):
        actor = adapter()({}, 'scratch', selected=['case_2'])
        actor.snapshot(96)
        self.assertTrue(all(ob.hide_render for ob in actor.s.objects))
        actor.assert_render_isolation()

    def test_only_selected_derived_renderables_allowed(self):
        actor = adapter()({}, 'scratch', selected=['case_2'])
        actor.snapshot(96)
        next(iter(actor.clones.values())).hide_render = False
        actor.assert_render_isolation()
        actor.objects['mesh_case_73'].hide_render = False
        with self.assertRaisesRegex(RuntimeError, 'Unsnapshotted'):
            actor.assert_render_isolation()

    def test_honest_subset_and_snapshot_diagnostics(self):
        value = adapter()({}, 'scratch', selected=['case_2']).diagnostics()
        self.assertFalse(value['frozen_snapshot_and_batch'])
        self.assertFalse(value['complete_bank'])
        self.assertTrue(value['frozen_batch'])

    def test_worker_waits_for_token_before_asset_import(self):
        tree = ast.parse((HERE / 'material_probe.py').read_text(encoding='utf-8'))
        main = next(node for node in tree.body if isinstance(node, ast.FunctionDef)
                    and node.name == 'main')
        wait = next(i for i, node in enumerate(main.body) if isinstance(node, ast.Expr)
                    and isinstance(node.value, ast.Call)
                    and isinstance(node.value.func, ast.Name) and node.value.func.id == 'await_start')
        load = next(i for i, node in enumerate(main.body) if isinstance(node, ast.ImportFrom)
                    and node.module == 'selective')
        self.assertLess(wait, load)

    def test_worker_refuses_stale_or_missing_hard_job_budget(self):
        spec = importlib.util.spec_from_file_location('probe_under_test', HERE / 'material_probe.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        now = 1793664000.
        token = dict(schema='cat-fast-pilot-start/1', pid=123, supervisorPid=45,
                     jobCommitLimitBytes=6*2**30,
                     issuedUtc=datetime.fromtimestamp(now, timezone.utc).isoformat())
        job = dict(jobMemoryLimitEnabled=True, jobMemoryLimit=6*2**30)
        self.assertEqual(module.validate_start(token, 123, 45, job, now), 6*2**30)
        bad = [dict(token, pid=124), dict(token, supervisorPid=46),
               dict(token, jobCommitLimitBytes=7*2**30),
               dict(token, issuedUtc=datetime.fromtimestamp(now-601, timezone.utc).isoformat())]
        for row in bad:
            with self.subTest(row=row), self.assertRaises(RuntimeError):
                module.validate_start(row, 123, 45, job, now)
        with self.assertRaises(RuntimeError):
            module.validate_start(token, 123, 45, dict(job, jobMemoryLimitEnabled=False), now)


if __name__ == '__main__':
    unittest.main()
