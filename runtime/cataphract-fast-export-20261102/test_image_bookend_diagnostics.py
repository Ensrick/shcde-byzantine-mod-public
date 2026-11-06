"""Retained failure details from actual bookend code with non-native images."""
import ast
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import test_image_residency as fixtures

policy = fixtures.policy
ROOT = next(parent for parent in Path(__file__).resolve().parents if (parent / '.git').exists())


class Diagnostics(unittest.TestCase):
    def events(self, result, kind):
        return [row for row in result['diagnostics']['changes'] if row['kind'] == kind]

    def test_all_image_getter_traversal_payload_and_eviction_bodies_are_unchanged(self):
        def bodies(path):
            tree = ast.parse(path.read_bytes())
            methods = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'ImageResidency')
            return {node.name:ast.dump(node) for node in methods.body if isinstance(node, ast.FunctionDef)}
        old = bodies(ROOT/'runtime/cataphract-fast-export-20261102/image_residency.py')
        new = bodies(Path(__file__).with_name('image_residency.py'))
        for name in ('_metadata', '_inventory', '_fingerprint', '_roots', '_protected', 'capture', 'begin_bookend'):
            with self.subTest(method=name): self.assertEqual(old[name], new[name])

    def test_colorspace_failure_retains_exact_fields_values_and_last_report(self):
        fixture = fixtures.Fixture(); fixture.policy.begin_bookend()
        fixture.active.colorspace_settings.name = 'Non-Color'
        result = fixture.policy.finish_bookend()
        self.assertIs(result['preserved'], False)
        self.assertIn('diagnostics', result)
        row = self.events(result, 'packed_metadata_changed')[0]
        self.assertEqual(row['image_id'], fixture.active.pointer)
        self.assertEqual(row['changed_fields'], ['colorspace'])
        self.assertEqual(row['expected']['colorspace'], 'sRGB')
        self.assertEqual(row['observed']['colorspace'], 'Non-Color')
        self.assertIs(fixture.policy.last_report, result)
        self.assertEqual(fixture.active.freed + fixture.unused.freed, 0)

    def test_payload_sha_details_have_no_extra_payload_or_buffer_getters(self):
        class Packed:
            size = 21
            def __init__(self): self.raw, self.reads = b'original-packed-bytes', 0
            @property
            def data(self): self.reads += 1; return self.raw
        fixture = fixtures.Fixture(); packed = Packed(); fixture.active.packed_file = packed
        fixture.active.packed_files[0].packed_file = packed
        fixture.policy.begin_bookend(); expected = policy.hashlib.sha256(packed.raw).hexdigest()
        packed.raw = b'changed-packed-bytes!'
        result = fixture.policy.finish_bookend()
        row = self.events(result, 'packed_payload_changed')[0]
        self.assertIs(result['preserved'], False)
        self.assertEqual(row['changed_fields'], ['sha256'])
        self.assertEqual(row['expected']['sha256'], expected)
        self.assertEqual(row['observed']['sha256'], policy.hashlib.sha256(packed.raw).hexdigest())
        self.assertEqual(packed.reads, 2)
        self.assertEqual(fixture.active.events, ['has_data', 'has_data'])
        self.assertEqual(fixture.active.freed, 0)

    def test_node_image_pointer_and_lost_tree_are_specific(self):
        fixture = fixtures.Fixture(); fixture.policy.begin_bookend()
        fixture.tree.nodes[0].image = fixture.unused
        result = fixture.policy.finish_bookend()
        row = self.events(result, 'node_binding_changed')[0]
        self.assertEqual(row['tree_id'], fixture.tree.pointer)
        self.assertEqual(row['node_name'], 'texture')
        self.assertEqual(row['changed_fields'], ['image_id'])
        self.assertEqual(row['expected']['image_id'], fixture.active.pointer)
        self.assertEqual(row['observed']['image_id'], fixture.unused.pointer)
        fixture.materials.clear()
        result = fixture.policy.finish_bookend()
        self.assertIs(result['preserved'], False)
        self.assertEqual(self.events(result, 'initial_node_tree_missing')[0]['tree_id'], fixture.tree.pointer)

    def test_unknown_graph_messages_do_not_invent_root_identity(self):
        fixture = fixtures.Fixture(); fixture.tree.nodes.append(NS(type='GROUP', name='unknown-root'))
        fixture.policy.begin_bookend(); result = fixture.policy.finish_bookend()
        self.assertIs(result['preserved'], False)
        rows = self.events(result, 'unknown_graph')
        self.assertEqual({row['phase'] for row in rows}, {'before', 'after'})
        self.assertTrue(all(row['tree_id'] is None and 'unknown-root' in row['reason'] for row in rows))
        self.assertIs(result['diagnostics']['unknown_graph_ids_available'], False)

    def test_missing_added_packed_images_include_identity_and_payload_sha(self):
        fixture = fixtures.Fixture(); fixture.policy.begin_bookend()
        old = fixture.unused; fixture.images.remove(old)
        new = fixtures.Image('new-unexpected'); fixture.images.append(new)
        result = fixture.policy.finish_bookend()
        self.assertIs(result['preserved'], False)
        self.assertEqual(self.events(result, 'initial_image_missing')[0]['image_id'], old.pointer)
        self.assertEqual(self.events(result, 'unexpected_image_added')[0]['image_id'], new.pointer)
        self.assertEqual({row['image_id'] for row in self.events(result, 'packed_payload_changed')}, {old.pointer, new.pointer})

    def test_32_change_limit_preserves_exact_count_and_bounded_serializable_report(self):
        fixture = fixtures.Fixture()
        extra = [fixtures.Image('extra-' + str(index)) for index in range(45)]
        fixture.images.extend(extra); fixture.policy.begin_bookend()
        for image in extra: image.colorspace_settings.name = 'Non-Color'
        result = fixture.policy.finish_bookend(); details = result['diagnostics']
        self.assertIs(result['preserved'], False)
        self.assertEqual(details['total_change_count'], 45)
        self.assertEqual(details['reported_change_count'], 32)
        self.assertIs(details['truncated'], True)
        self.assertLess(len(json.dumps(result, allow_nan=False).encode()), 256 * 1024)
        self.assertLessEqual(len(json.dumps(details, separators=(',', ':')).encode()), 65536)

    def test_long_metadata_is_bounded_with_exact_string_hash(self):
        fixture = fixtures.Fixture(); fixture.active.filepath = 'old-' + 'x' * 10000
        fixture.policy.begin_bookend(); old = fixture.active.filepath
        fixture.active.filepath = 'new-' + 'y' * 10000
        result = fixture.policy.finish_bookend(); row = self.events(result, 'packed_metadata_changed')[0]
        self.assertEqual(row['expected']['filepath']['sha256'], policy.hashlib.sha256(old.encode()).hexdigest())
        self.assertEqual(row['observed']['filepath']['sha256'], policy.hashlib.sha256(fixture.active.filepath.encode()).hexdigest())
        self.assertLess(len(json.dumps(result, allow_nan=False).encode()), 256 * 1024)

    def test_fingerprint_failure_retains_incomplete_proof_and_reraises_same_exception(self):
        fixture = fixtures.Fixture(); fixture.policy.begin_bookend(); failure = RuntimeError('packed getter failed')
        with patch.object(fixture.policy, '_fingerprint', side_effect=failure) as sample:
            with self.assertRaises(RuntimeError) as caught: fixture.policy.finish_bookend()
        self.assertIs(caught.exception, failure); self.assertEqual(sample.call_count, 1)
        self.assertIs(fixture.policy.last_report['preserved'], False)
        self.assertIs(fixture.policy.last_report['fingerprint_complete'], False)
        self.assertIn('packed getter failed', fixture.policy.last_report['diagnostics']['error'])

    def test_original_boolean_and_all_original_fields_match_for_real_fingerprint_diffs(self):
        path = ROOT/'runtime/cataphract-fast-export-20261102/image_residency.py'
        spec = importlib.util.spec_from_file_location('original_bookend', path)
        original = importlib.util.module_from_spec(spec); spec.loader.exec_module(original)
        def changed(kind):
            fixture = fixtures.Fixture(); before = fixture.policy._fingerprint()
            if kind == 'colorspace': fixture.active.colorspace_settings.name = 'Non-Color'
            if kind == 'payload': fixture.active.packed_file.data = b'changed-packed-bytes!'
            if kind == 'binding': fixture.tree.nodes[0].image = fixture.unused
            if kind == 'missing': fixture.images.remove(fixture.unused)
            if kind == 'renderer': fixture.images.append(fixtures.Image('render', source='VIEWER', packed=False))
            if kind == 'new-tree': fixture.materials.append(fixtures.material(fixtures.Tree([])))
            return before, fixture.policy._fingerprint()
        for kind in ('same', 'colorspace', 'payload', 'binding', 'missing', 'renderer', 'new-tree'):
            before, after = changed(kind)
            old = original.ImageResidency.finish_bookend(NS(_bookend=before, _fingerprint=lambda:after))
            new = policy.ImageResidency.finish_bookend(NS(_bookend=before, _fingerprint=lambda:after))
            with self.subTest(kind=kind):
                self.assertEqual({k:v for k,v in old.items() if k != 'seconds'},
                    {k:new[k] for k in old if k != 'seconds'})
                if kind in ('same', 'renderer', 'new-tree'):
                    self.assertIs(new['preserved'], True)
                    self.assertEqual(new['diagnostics']['total_change_count'], 0)


if __name__ == '__main__': unittest.main()
