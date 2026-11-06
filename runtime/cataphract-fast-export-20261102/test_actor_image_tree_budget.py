"""Actor-capacity regression over existing fake RNA and unchanged guard code."""
import ast
import importlib.util
from pathlib import Path
from types import SimpleNamespace as NS
import unittest

ROOT = next(parent for parent in Path(__file__).resolve().parents if (parent / '.git').exists())
FAST = ROOT / 'runtime/cataphract-fast-export-20261102'
spec = importlib.util.spec_from_file_location('existing_image_fixture', FAST / 'test_image_residency.py')
fixtures = importlib.util.module_from_spec(spec); spec.loader.exec_module(fixtures)
ACTOR_TREE_BUDGET = 4096


class ActorTreeBudget(unittest.TestCase):
    def actor(self):
        fixture = fixtures.TreeBudgetFixture(1761, max_trees=ACTOR_TREE_BUDGET)
        initial = {material.node_tree.pointer for material in fixture.materials}
        fixture.policy.begin_bookend()
        # Reproduces the actual incomplete-census signature without deleting a
        # single original tree: prepend390new roots ahead of1761existing roots.
        fixture.add_roots(390, prepend=True)
        return fixture, initial

    def test_actor_1761_to_2151_complete_census_preserves_all_initial_bindings(self):
        fixture, initial = self.actor(); result = fixture.policy.finish_bookend()
        self.assertTrue(initial <= {material.node_tree.pointer for material in fixture.materials})
        self.assertIs(result['preserved'], True, result)
        self.assertEqual(result['node_binding_trees_after'], 2151)
        self.assertEqual(result['initial_node_binding_missing_count'], 0)
        self.assertEqual(result['initial_node_binding_changed_count'], 0)
        self.assertIs(result['node_binding_inventory_complete'], True)
        self.assertEqual(result['graph_inventory_after']['max_nodes'], 100000)
        self.assertEqual(result['graph_inventory_after']['overflow_kinds'], [])

    def test_old_default_fails_exact_151_unseen_prefix_signature_without_deletions(self):
        fixture = fixtures.TreeBudgetFixture(1761)
        initial = {material.node_tree.pointer for material in fixture.materials}
        fixture.policy.begin_bookend(); fixture.add_roots(390, prepend=True)
        result = fixture.policy.finish_bookend()
        self.assertTrue(initial <= {material.node_tree.pointer for material in fixture.materials})
        self.assertIs(result['preserved'], False)
        self.assertEqual(result['initial_node_binding_missing_count'], 151)
        self.assertEqual(result['initial_node_binding_changed_count'], 0)
        self.assertIs(result['packed_images_and_bytes_equal'], True)
        self.assertEqual(result['graph_inventory_after']['root_trees_observed_at_least'], 2001)
        self.assertEqual(result['graph_inventory_after']['overflow_kinds'], ['root_trees'])

    def test_conservative_8_and_32_context_bounds_fit_existing_hard_limit(self):
        for contexts in (8, 32):
            with self.subTest(contexts=contexts):
                upper = 1761 + 1761 + 2 * contexts
                fixture = fixtures.TreeBudgetFixture(1761, max_trees=4096)
                fixture.policy.begin_bookend(); fixture.add_roots(1761 + 2 * contexts, prepend=True)
                result = fixture.policy.finish_bookend()
                self.assertEqual(upper, 3538 if contexts == 8 else 3586)
                self.assertLess(upper, fixtures.policy.HARD_MAX_TREES)
                self.assertEqual(result['node_binding_trees_after'], upper)
                self.assertIs(result['preserved'], True)

    def test_complete_census_still_rejects_original_binding_payload_and_id_mutations(self):
        for mutation in ('binding', 'payload', 'tree'):
            fixture, _ = self.actor()
            if mutation == 'binding': fixture.tree.nodes[0].image = fixture.unused
            if mutation == 'payload': fixture.active.packed_file.data = b'changed-packed-bytes!'
            if mutation == 'tree':
                fixture.materials.remove(next(material for material in fixture.materials
                    if material.node_tree is fixture.tree))
            result = fixture.policy.finish_bookend()
            with self.subTest(mutation=mutation):
                self.assertIs(result['node_binding_inventory_complete'], True)
                self.assertIs(result['preserved'], False)
                if mutation == 'binding': self.assertEqual(result['initial_node_binding_changed_count'], 1)
                if mutation == 'payload': self.assertIs(result['packed_images_and_bytes_equal'], False)
                if mutation == 'tree': self.assertEqual(result['initial_node_binding_missing_count'], 1)

    def test_beyond4096_remains_incomplete_and_refused(self):
        fixture = fixtures.TreeBudgetFixture(1761, max_trees=4096)
        fixture.policy.begin_bookend(); fixture.add_roots(4097 - 1761, prepend=True)
        result = fixture.policy.finish_bookend()
        self.assertIs(result['preserved'], False)
        self.assertIs(result['node_binding_inventory_complete'], False)
        self.assertEqual(result['graph_inventory_after']['root_trees_observed_at_least'], 4097)
        self.assertEqual(result['graph_inventory_after']['max_trees'], 4096)
        self.assertEqual(result['graph_inventory_after']['max_nodes'], 100000)

    def test_actual_tile_material_cache_key_is_source_only_across_context_face_phase(self):
        path = ROOT / 'art/cataphract/production/full_variants_20261028/tiled_capture.py'
        tree = ast.parse(path.read_bytes())
        cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'TiledCapture')
        method = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == 'tile_material')
        scope = {}; exec(compile(ast.Module([method], type_ignores=[]), str(path), 'exec'), scope)
        copies = []
        class Material:
            def __init__(self, pointer): self.pointer = pointer
            def as_pointer(self): return self.pointer
            def copy(self):
                copies.append(self.pointer)
                return NS(node_tree=NS(nodes=[]))
        sources = [Material(index) for index in range(1, 5)]
        cap = NS(tile_mats={}, material=lambda source: source, mask_mode='native')
        for phase in range(3):
            for face in range(8):
                for context in range(32):
                    for source in sources:
                        scope['tile_material'](cap, (phase, face, context), source)
        self.assertEqual(copies, [1, 2, 3, 4])
        self.assertEqual(len(cap.tile_mats), len(sources))


if __name__ == '__main__': unittest.main()
