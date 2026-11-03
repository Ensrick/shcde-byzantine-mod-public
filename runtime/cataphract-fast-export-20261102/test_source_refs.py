"""Actual dependency integration with owned tiny source files and module stubs.

No Blender, real donor, renderer, bank or installed game is touched.
"""
from contextlib import contextmanager
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = ROOT / '_work/cataphract-fast-export-20261102/source_refs/tests'
spec = importlib.util.spec_from_file_location('source_refs_subject', HERE / 'source_refs.py')
subject = importlib.util.module_from_spec(spec)
spec.loader.exec_module(subject)


class Matrix:
    def __init__(self, rows): self.rows = np.array(rows, dtype=np.float32)
    def __array__(self, dtype=None, copy=None): return np.array(self.rows, dtype=dtype, copy=True)


class DependencyTests(unittest.TestCase):
    def setUp(self):
        WORK.mkdir(parents=True, exist_ok=True)
        self.directory = tempfile.TemporaryDirectory(dir=WORK)
        self.root = Path(self.directory.name)
        self.p = self.root / 'art/cataphract/production/r115'
        self.h = self.root / 'art/cataphract/production/full_variants_20261028'
        self.cache = self.root / '_work/prepared.cpr'
        self.calls = self.enters = 0
        self.in_context = False
        self.sf = SimpleNamespace(R=self.root, P=self.p, Matrix=Matrix,
            __file__=str(self.root / 'art/source_fit.py'), references=self.references,
            bpy=SimpleNamespace(app=SimpleNamespace(version_string='test4.4', build_hash=b'abc')))
        self.loadout = SimpleNamespace(H=self.h, sf=self.sf, donor_references=self.donors,
            __file__=str(self.root / 'art/loadout.py'))
        for name in (self.sf.__file__, self.loadout.__file__): self.write(Path(name), b'# source helper\n')
        self.extra = self.root / 'art/tools/numeric.py'
        self.controller = self.root / 'runtime/controller.py'
        self.write(self.extra, b'# ART numeric helper\n'); self.write(self.controller, b'# controller\n')
        art_module, runtime_module = ModuleType('owned_art'), ModuleType('owned_controller')
        art_module.__file__, runtime_module.__file__ = str(self.extra), str(self.controller)
        self.modules = patch.dict(sys.modules, owned_art=art_module, owned_controller=runtime_module)
        self.modules.start()
        self.scenes = [self.scene('base'), self.scene('approved'), self.scene('rest'), self.scene('lance')]
        self.coats = [dict(key='coat' + str(i), **self.scene('coat' + str(i))) for i in range(6)]
        self.lamellar = self.scene('lamellar')
        self.write_json(self.p / 'inputs.json', dict(actions=[dict(action='rest', **self.scenes[2]),
                                                             dict(action='lance_walk', **self.scenes[3])]))
        self.write_json(self.p / 'downward_current/preflight.json', dict(forward_original=self.scenes[0]))
        self.write_json(self.p / 'clasp_seating/candidate_receipt.json',
                        dict(scene=self.scenes[1]['scene'], scene_sha256=self.scenes[1]['sha256']))
        for name in ('surface_fit.json', 'fit_probe.json'):
            self.write_json(self.p / 'clasp_seating' / name, {'value': 1})
        self.write_json(self.root / 'art/cataphract/review/variant_fit_finish_r114/fit_receipt.json', {})
        self.write_json(self.root / 'art/cataphract/review/wrist_connection_r111/_work/reference_patch.json', {})
        self.update_native()

    def tearDown(self):
        self.modules.stop()
        self.directory.cleanup()

    def write(self, path, data):
        path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(data)

    def write_json(self, path, data):
        self.write(path, json.dumps(data).encode('utf-8'))

    def scene(self, name):
        path = self.root / 'art/scenes' / (name + '.blend')
        data = ('tiny fake source ' + name).encode()
        self.write(path, data)
        return dict(scene=str(path.relative_to(self.root)), sha256=hashlib.sha256(data).hexdigest())

    def update_native(self):
        self.write_json(self.h / 'inputs.json', dict(coats=self.coats,
            lamellar_horse_material_donor=self.lamellar))

    @contextmanager
    def context(self):
        self.enters += 1; self.in_context = True
        try: yield
        finally: self.in_context = False

    def references(self):
        self.assertTrue(self.in_context); self.calls += 1
        return dict(array=np.array([[1., 2., 3.]], np.float32),
                    transform=Matrix(np.eye(4)), visibility={3: None})

    def donors(self):
        self.assertTrue(self.in_context)
        return dict(coat={'path': self.root / self.coats[0]['scene'], 'graph': 'verified'})

    def load(self):
        return subject.load_prepared(self.cache, self.root, self.loadout,
                                     discovery_context_factory=self.context)

    def test_cold_then_hit_verifies_manifest_and_discovers_only_once(self):
        cold, first = self.load(); hot, second = self.load()
        self.assertEqual((self.calls, self.enters), (1, 1))
        self.assertFalse(first['hit']); self.assertTrue(second['hit'])
        self.assertEqual(first['dependency_manifest'], second['dependency_manifest'])
        self.assertEqual(first['dependency_manifest_sha256'], first['dependency_sha256'])
        manifest = first['dependency_manifest']
        self.assertEqual(sum(x['kind'] == 'scene' for x in manifest['files']), 11)
        self.assertEqual(sum(x['kind'] == 'json' for x in manifest['files']), 8)
        self.assertEqual(sum(x['kind'] == 'helper' for x in manifest['files']), 3)
        self.assertIn('numpy_version', manifest['environment'])
        self.assertEqual(hot['refs']['array'].tobytes(), cold['refs']['array'].tobytes())
        self.assertIs(type(hot['refs']['transform']), Matrix)

    def test_json_and_loaded_art_helper_changes_invalidate_cache(self):
        self.load()
        self.write_json(self.p / 'clasp_seating/fit_probe.json', {'value': 2})
        _, changed_json = self.load()
        self.assertFalse(changed_json['hit'])
        self.write(self.extra, b'# changed relevant ART helper\n')
        _, changed_helper = self.load()
        self.assertFalse(changed_helper['hit']); self.assertEqual(self.calls, 3)

    def test_changed_donor_bytes_must_match_catalog_before_cache_hit(self):
        self.load(); original = self.cache.read_bytes()
        path = self.root / self.coats[0]['scene']
        self.write(path, b'changed donor')
        with self.assertRaisesRegex(ValueError, 'scene SHA differs'): self.load()
        self.assertEqual(self.calls, 1); self.assertEqual(self.cache.read_bytes(), original)
        self.coats[0]['sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
        self.update_native()
        _, changed = self.load()
        self.assertFalse(changed['hit']); self.assertEqual(self.calls, 2)

    def test_docs_and_runtime_controller_edits_are_not_dependencies(self):
        self.load()
        self.write(self.root / 'NOTES.md', b'new documentation\n')
        self.write(self.controller, b'# changed unrelated runtime controller\n')
        _, second = self.load()
        self.assertTrue(second['hit']); self.assertEqual(self.calls, 1)
        self.assertNotIn(str(self.controller), [x['path'] for x in second['dependency_manifest']['files']])

    def test_native_build_change_invalidates_without_changing_input_files(self):
        self.load(); self.sf.bpy.app.build_hash = b'different'
        _, second = self.load()
        self.assertFalse(second['hit']); self.assertEqual(self.calls, 2)

    def test_duplicate_scene_sources_produce_one_manifest_entry(self):
        self.coats.append(dict(self.coats[0])); self.update_native()
        _, receipt = self.load()
        rows = receipt['dependency_manifest']['files']
        self.assertEqual(sum(x['kind'] == 'scene' for x in rows), 11)
        self.assertEqual(len(rows), len({x['path'] for x in rows}))

    def test_dependency_change_during_discovery_refuses_publish(self):
        original = self.sf.references
        def changing():
            data = original()
            self.write_json(self.p / 'clasp_seating/fit_probe.json', {'value': 99})
            return data
        self.sf.references = changing
        with self.assertRaisesRegex(ValueError, 'changed during cold discovery'): self.load()
        self.assertFalse(self.cache.exists())

    def test_wrong_namespace_or_non_work_cache_refuses(self):
        with self.assertRaisesRegex(ValueError, 'owned project work'):
            subject.load_prepared(self.root / 'art/cache.cpr', self.root, self.loadout,
                                  discovery_context_factory=self.context)
        self.sf.R = self.root / 'wrong'
        with self.assertRaisesRegex(ValueError, 'namespace roots differ'): self.load()
        self.assertEqual(self.calls, 0)


if __name__ == '__main__': unittest.main()
