"""Non-loading image API, active graph and cache-policy controls; no Blender."""
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("image_residency_candidate", HERE/"image_residency.py")
policy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(policy)


class Image:
    counter = 10
    def __init__(self, name, *, loaded=True, dirty=False, source="FILE", packed=True, multiple=False):
        Image.counter += 1
        self.pointer, self.name = Image.counter, name
        self._loaded, self.is_dirty, self.source = loaded, dirty, source
        self.type = "RENDER_RESULT" if source == "VIEWER" else "IMAGE"
        self.packed_file = NS(data=b"original-packed-bytes", size=21) if packed else None
        self.packed_files = [NS(packed_file=self.packed_file, filepath="//original.png", view=0, tile_number=1001)] if packed else []
        self.is_multiview, self.is_stereo_3d = multiple, False
        self.filepath, self.alpha_mode, self.use_view_as_render = "//original.png", "STRAIGHT", False
        self.colorspace_settings = NS(name="sRGB")
        self.events, self.freed = [], 0
    def as_pointer(self):
        return self.pointer
    @property
    def has_data(self):
        self.events.append("has_data")
        return self._loaded
    @property
    def size(self):
        raise AssertionError("Image.size acquires an image buffer")
    @property
    def channels(self):
        raise AssertionError("Image.channels acquires an image buffer")
    @property
    def is_float(self):
        raise AssertionError("Image.is_float acquires an image buffer")
    @property
    def pixels(self):
        raise AssertionError("Image.pixels acquires an image buffer")
    def buffers_free(self):
        self.freed += 1
        self._loaded = False


class Tree:
    counter = 100
    def __init__(self, nodes):
        Tree.counter += 1
        self.pointer, self.nodes = Tree.counter, nodes
    def as_pointer(self):
        return self.pointer


def texture(image, name="texture"):
    return NS(name=name, type="TEX_IMAGE", image=image)


def material(tree):
    return NS(use_nodes=True, node_tree=tree)


class Fixture:
    def __init__(self):
        self.active, self.unused = Image("active"), Image("unused")
        self.images = [self.active, self.unused]
        self.tree = Tree([texture(self.active)])
        self.mat = material(self.tree)
        self.scene = NS(world=None, objects=[NS(type="MESH", hide_render=False, visible_camera=False,
            material_slots=[NS(material=self.mat)])])
        self.materials = [self.mat]
        self.keys = {image.pointer: ("packed-sha", (16, 8), 4, False, "sRGB", "STRAIGHT", False)
                     for image in self.images}
        self.main = "same-main"
        self.policy = policy.ImageResidency(lambda: self.images, lambda: self.keys, lambda: self.scene,
            materials_getter=lambda: self.materials, main_identity=lambda: self.main)


class TreeBudgetFixture(Fixture):
    """Actual helper traversal of distinct fake material/node-tree identities."""
    def __init__(self, roots, *, max_trees=None):
        super().__init__()
        self.materials = [material(Tree([texture(self.active, "initial-"+str(i))]))
                          for i in range(roots)]
        self.tree = self.materials[0].node_tree
        self.sync_scene()
        options = dict(materials_getter=lambda: self.materials, main_identity=lambda: self.main)
        if max_trees is not None:
            options["max_trees"] = max_trees
        self.policy = policy.ImageResidency(lambda: self.images, lambda: self.keys,
                                            lambda: self.scene, **options)

    def sync_scene(self):
        self.scene.objects = [NS(type="MESH", hide_render=False,
                                 material_slots=[NS(material=mat) for mat in self.materials])]

    def add_roots(self, count, *, prepend=False):
        added = [material(Tree([texture(self.active, "added-"+str(i))])) for i in range(count)]
        if prepend:
            self.materials[:0] = added
        else:
            self.materials.extend(added)
        self.sync_scene()


class ImagePolicyTests(unittest.TestCase):
    def test_observer_reads_no_buffer_getters_and_does_not_release_anything(self):
        fixture = Fixture()
        fixture.unused._loaded = False
        result = fixture.policy.capture("before_first_gpu")
        self.assertEqual(result["summary"]["loaded_count"], 1)
        self.assertEqual(result["summary"]["loaded_known_cached_bytes"], 16*8*4)
        self.assertEqual(result["protected_image_ids"], [fixture.active.pointer])
        self.assertEqual(fixture.active.freed + fixture.unused.freed, 0)
        self.assertEqual(fixture.active.events[0], "has_data")

    def test_only_inactive_clean_packed_static_file_buffer_is_freed(self):
        fixture = Fixture()
        ineligible = [Image("dirty", dirty=True), Image("generated", source="GENERATED"),
                      Image("external", packed=False), Image("multiple", multiple=True),
                      Image("movie", source="MOVIE"), Image("unloaded", loaded=False)]
        fixture.images += ineligible
        result = fixture.policy.capture("pre_render", evict=True)
        self.assertEqual(result["released_image_ids"], [fixture.unused.pointer])
        self.assertEqual(fixture.active.freed, 0)  # Camera-hidden secondary-ray surface remains protected.
        self.assertTrue(all(image.freed == 0 for image in ineligible))
        self.assertEqual(fixture.unused.packed_file.data, b"original-packed-bytes")
        self.assertEqual(fixture.unused.name, "unused")

    def test_recursive_groups_cycles_world_and_active_light_trees_are_protected(self):
        fixture = Fixture()
        group = Tree([texture(fixture.unused)])
        fixture.tree.nodes.append(NS(name="group", type="GROUP", node_tree=group))
        group.nodes.append(NS(name="cycle", type="GROUP", node_tree=fixture.tree))
        world_image, light_image, hidden_light_image = Image("world"), Image("light"), Image("hidden-light")
        fixture.images += [world_image, light_image, hidden_light_image]
        fixture.scene.world = NS(use_nodes=True, node_tree=Tree([texture(world_image)]))
        fixture.scene.objects += [NS(type="LIGHT", hide_render=False,
            data=NS(use_nodes=True, node_tree=Tree([texture(light_image)]))),
            NS(type="LIGHT", hide_render=True, data=NS(use_nodes=True, node_tree=Tree([texture(hidden_light_image)])))]
        result = fixture.policy.capture("pre_render", evict=True)
        self.assertEqual(set(result["protected_image_ids"]),
                         {fixture.active.pointer, fixture.unused.pointer, world_image.pointer, light_image.pointer})
        self.assertEqual(result["released_image_ids"], [hidden_light_image.pointer])

    def test_missing_or_script_subtree_disables_the_entire_sweep(self):
        for kind in ("GROUP", "SCRIPT"):
            fixture = Fixture()
            fixture.tree.nodes.append(NS(name="unknown", type=kind, node_tree=None))
            result = fixture.policy.capture("pre_render", evict=True)
            self.assertTrue(result["summary"]["skipped_unknown_graph"])
            self.assertEqual(result["released_image_ids"], [])
            self.assertEqual(fixture.unused.freed, 0)

    def test_metadata_missing_from_existing_cache_is_unknown_without_decoding(self):
        fixture = Fixture()
        fixture.keys.clear()
        result = fixture.policy.capture("pre_render", evict=True)
        self.assertEqual(result["summary"]["loaded_unknown_size_count"], 2)
        self.assertEqual(result["summary"]["loaded_known_cached_bytes"], 0)
        self.assertEqual(result["released_image_ids"], [fixture.unused.pointer])

    def test_active_node_binding_change_during_release_is_not_accepted(self):
        fixture = Fixture()
        def bad_free():
            fixture.unused._loaded = False
            fixture.tree.nodes[0].image = fixture.unused
        fixture.unused.buffers_free = bad_free
        with self.assertRaisesRegex(RuntimeError, "active shader image bindings"):
            fixture.policy.capture("pre_render", evict=True)

    def test_interpretation_change_during_release_is_not_accepted(self):
        fixture = Fixture()
        def bad_free():
            fixture.unused._loaded = False
            fixture.unused.colorspace_settings.name = "Non-Color"
        fixture.unused.buffers_free = bad_free
        with self.assertRaisesRegex(RuntimeError, "identity/interpretation"):
            fixture.policy.capture("pre_render", evict=True)

    def test_qa_bookend_preserves_packed_bytes_initial_nodes_and_allows_renderer_result(self):
        fixture = Fixture()
        before = fixture.policy.begin_bookend()
        self.assertEqual(before["packed_image_count"], 2)
        fixture.policy.capture("pre_render", evict=True)
        fixture.images.append(Image("Render Result", source="VIEWER", packed=False))
        after = fixture.policy.finish_bookend()
        self.assertTrue(after["preserved"], after)
        self.assertEqual(after["added_renderer_image_ids"], [fixture.images[-1].pointer])

    def test_qa_bookend_detects_packed_byte_binding_and_id_changes(self):
        for fault in ("bytes", "binding", "id"):
            fixture = Fixture()
            fixture.policy.begin_bookend()
            if fault == "bytes":
                fixture.unused.packed_file.data = b"changed-packed-bytes"
            elif fault == "binding":
                fixture.tree.nodes[0].image = fixture.unused
            else:
                fixture.images.remove(fixture.unused)
            with self.subTest(fault=fault):
                self.assertFalse(fixture.policy.finish_bookend()["preserved"])

    def test_new_external_texture_is_not_misclassified_as_renderer_result(self):
        fixture = Fixture()
        fixture.policy.begin_bookend()
        external = Image("new-external-texture", source="FILE", packed=False)
        fixture.images.append(external)
        result = fixture.policy.finish_bookend()
        self.assertFalse(result["preserved"])
        self.assertEqual(result["unexpected_new_image_ids"], [external.pointer])
        self.assertEqual(result["added_renderer_image_ids"], [])

    def test_capture_does_not_read_packed_payload_each_render(self):
        class Packed:
            size = 3
            def __init__(self):
                self.reads = 0
            @property
            def data(self):
                self.reads += 1
                return b"abc"
        fixture = Fixture()
        packed = Packed()
        fixture.unused.packed_file = packed
        fixture.unused.packed_files = [NS(packed_file=packed, filepath="//original.png", view=0, tile_number=1001)]
        fixture.policy.begin_bookend()
        self.assertEqual(packed.reads, 1)
        for _ in range(5):
            fixture.unused._loaded = True
            fixture.policy.capture("pre_render", evict=True)
        self.assertEqual(packed.reads, 1)
        fixture.policy.finish_bookend()
        self.assertEqual(packed.reads, 2)

    def test_main_replacement_and_image_count_bound_refuse_before_release(self):
        fixture = Fixture()
        fixture.main = "new-main"
        with self.assertRaisesRegex(RuntimeError, "replaced Blender Main"):
            fixture.policy.capture("pre_render", evict=True)
        self.assertEqual(fixture.unused.freed, 0)
        fixture = Fixture()
        with patch.object(policy, "MAX_IMAGES", 1):
            with self.assertRaisesRegex(RuntimeError, "Bounded image"):
                fixture.policy.capture("pre_render", evict=True)
        self.assertEqual(fixture.unused.freed, 0)

    def test_qa_hashes_all_payloads_in_nonfile_multipacked_images_without_eviction(self):
        fixture = Fixture()
        tiled = Image("tiled", source="TILED", multiple=True)
        second = NS(data=b"second-tile-bytes", size=17)
        tiled.packed_files.append(NS(packed_file=second, filepath="//tile2.png", view=1, tile_number=1002))
        fixture.images.append(tiled)
        fixture.policy.begin_bookend()
        fixture.policy.capture("pre_render", evict=True)
        self.assertEqual(tiled.freed, 0)
        self.assertTrue(fixture.policy.finish_bookend()["preserved"])
        second.data = b"changed-second-tile"
        self.assertFalse(fixture.policy.finish_bookend()["preserved"])

    def test_existing_scope_does_not_release_first_canonical_but_inactive_policy_does(self):
        spec = importlib.util.spec_from_file_location("original_image_cache_policy",
            HERE.parent/"cataphract-low-memory-pilot-20261029/policy.py")
        original = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(original)
        fixture = Fixture()
        class Cache:
            def image(self, image):
                image._loaded = True  # Controlled boundary: native Images.image size getter loads first canonical.
                return image
        native = NS(sha_image=lambda image: "unchanged-hash")
        with original.ScopedImageBuffers(native, Cache):
            self.assertIs(Cache().image(fixture.unused), fixture.unused)
        self.assertTrue(fixture.unused.has_data)
        self.assertEqual(fixture.unused.freed, 0)
        fixture.policy.capture("pre_render", evict=True)
        self.assertEqual(fixture.unused.freed, 1)


class TreeBudgetTests(unittest.TestCase):
    """Capacity diagnostics only; no Blender/RNA evaluation or native decoding."""
    def assert_graph(self, graph, *, limit, roots, trees, complete, overflow):
        self.assertEqual(graph["max_trees"], limit)
        self.assertEqual(graph["max_nodes"], policy.MAX_NODES)
        self.assertEqual(graph["root_trees_collected"], roots)
        self.assertEqual(graph["trees_visited"], trees)
        self.assertIs(graph["inventory_complete"], complete)
        self.assertEqual(graph["overflow_kinds"], overflow)
        self.assertEqual(json.loads(json.dumps(graph, allow_nan=False)), graph)

    def test_explicit_4096_preserves_1961_initial_bindings_after_40_new_roots(self):
        fixture = TreeBudgetFixture(1961, max_trees=4096)
        before = fixture.policy.begin_bookend()
        fixture.add_roots(40)
        capture = fixture.policy.capture("2001-roots-observe")
        after = fixture.policy.finish_bookend()
        self.assertEqual(fixture.policy.max_trees, 4096)
        with self.assertRaises(AttributeError):
            fixture.policy.max_trees = 4097
        self.assertEqual(before["node_binding_trees"], 1961)
        self.assertEqual(after["node_binding_trees_before"], 1961)
        self.assertEqual(after["node_binding_trees_after"], 2001)
        self.assertIs(after["preserved"], True)
        self.assertIs(after["initial_node_image_bindings_equal"], True)
        self.assertIs(after["packed_images_and_bytes_equal"], True)
        self.assertEqual(after["initial_node_binding_missing_count"], 0)
        self.assertEqual(after["initial_node_binding_changed_count"], 0)
        self.assertEqual(after["unknown_graphs_before"], [])
        self.assertEqual(after["unknown_graphs_after"], [])
        self.assert_graph(before["graph_inventory"], limit=4096, roots=1961,
                          trees=1961, complete=True, overflow=[])
        self.assert_graph(capture["graph_inventory"], limit=4096, roots=2001,
                          trees=2001, complete=True, overflow=[])
        self.assert_graph(after["graph_inventory_after"], limit=4096, roots=2001,
                          trees=2001, complete=True, overflow=[])
        self.assertEqual(fixture.active.freed+fixture.unused.freed, 0)

    def test_default_2000_refuses_growth_with_actionable_root_limit_diagnostics(self):
        fixture = TreeBudgetFixture(1961)
        before = fixture.policy.begin_bookend()
        fixture.add_roots(40)
        after = fixture.policy.finish_bookend()
        self.assertEqual(fixture.policy.max_trees, 2000)
        self.assertIs(before["graph_inventory"]["inventory_complete"], True)
        self.assertIs(after["preserved"], False)
        self.assertIs(after["packed_images_and_bytes_equal"], True)
        self.assertIs(after["initial_node_image_bindings_equal"], True)
        self.assertIs(after["node_binding_inventory_complete"], False)
        self.assertEqual(after["unknown_graphs_before"], [])
        self.assertLessEqual(len(after["unknown_graphs_after"]), 100)
        self.assertIn("observed_at_least=2001", " ".join(after["unknown_graphs_after"]))
        self.assertIn("max_trees=2000", " ".join(after["unknown_graphs_after"]))
        graph = after["graph_inventory_after"]
        self.assert_graph(graph, limit=2000, roots=2000, trees=2000,
                          complete=False, overflow=["root_trees"])
        self.assertEqual(graph["root_trees_observed_at_least"], 2001)
        self.assertEqual(after["initial_node_binding_missing_count"], 0)
        self.assertEqual(after["initial_node_binding_changed_count"], 0)

    def test_default_partial_prefix_reports_missing_instead_of_changed_binding(self):
        fixture = TreeBudgetFixture(1961)
        initial_ids = {mat.node_tree.pointer for mat in fixture.materials}
        fixture.policy.begin_bookend()
        fixture.add_roots(40, prepend=True)
        after = fixture.policy.finish_bookend()
        self.assertIs(after["preserved"], False)
        self.assertEqual(after["initial_node_binding_missing_count"], 1)
        self.assertEqual(after["initial_node_binding_changed_count"], 0)
        self.assertEqual(after["initial_node_binding_changed_tree_ids"], [])
        self.assertTrue(set(after["initial_node_binding_missing_tree_ids"]) <= initial_ids)
        self.assertIs(after["packed_images_and_bytes_equal"], True)
        self.assertEqual(after["graph_inventory_after"]["overflow_kinds"], ["root_trees"])

    def test_recursive_2001_subtrees_use_the_configured_budget_separately(self):
        for maximum in (None, 4096):
            fixture = TreeBudgetFixture(1, max_trees=maximum)
            parent = fixture.tree
            for index in range(2000):
                child = Tree([texture(fixture.active, "nested-texture-"+str(index))])
                parent.nodes.append(NS(name="nested-"+str(index), type="GROUP", node_tree=child))
                parent = child
            with self.subTest(max_trees=maximum):
                before = fixture.policy.begin_bookend()
                after = fixture.policy.finish_bookend()
                graph = after["graph_inventory_after"]
                self.assertEqual(graph["root_trees_collected"], 1)
                self.assertEqual(graph["root_trees_observed_at_least"], 1)
                if maximum is None:
                    self.assertIs(after["preserved"], False)
                    self.assertEqual(graph["trees_visited"], 2000)
                    self.assertEqual(graph["overflow_kinds"], ["recursive_trees"])
                    self.assertIn("max_trees=2000", " ".join(after["unknown_graphs_after"]))
                else:
                    self.assertEqual(before["node_binding_trees"], 2001)
                    self.assertIs(after["preserved"], True)
                    self.assertEqual(graph["trees_visited"], 2001)
                    self.assertEqual(graph["overflow_kinds"], [])

    def test_4097_roots_remain_refused_at_the_4096_hard_limit_without_eviction(self):
        fixture = TreeBudgetFixture(4097, max_trees=4096)
        before = fixture.policy.begin_bookend()
        capture = fixture.policy.capture("hard-limit", evict=True)
        after = fixture.policy.finish_bookend()
        self.assertIs(after["preserved"], False)
        self.assertIs(capture["summary"]["skipped_unknown_graph"], True)
        self.assertEqual(capture["released_image_ids"], [])
        self.assertEqual(fixture.active.freed+fixture.unused.freed, 0)
        for graph in (before["graph_inventory"], capture["graph_inventory"], after["graph_inventory_after"]):
            self.assert_graph(graph, limit=4096, roots=4096, trees=4096,
                              complete=False, overflow=["root_trees"])
            self.assertEqual(graph["root_trees_observed_at_least"], 4097)
        self.assertIn("max_trees=4096", " ".join(after["unknown_graphs_after"]))

    def test_invalid_budget_values_are_rejected_before_resolver_calls(self):
        def forbidden():
            raise AssertionError("Invalid tree budget evaluated a resolver")
        for value in (True, False, 0, -1, 4097, 4096.0, "4096", None):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "Shader tree budget"):
                policy.ImageResidency(forbidden, forbidden, forbidden,
                                      main_identity=forbidden, max_trees=value)

    def test_binding_and_packed_mutations_still_fail_with_4096_budget(self):
        for fault in ("binding", "packed"):
            fixture = TreeBudgetFixture(1961, max_trees=4096)
            fixture.policy.begin_bookend()
            fixture.add_roots(40)
            if fault == "binding":
                fixture.tree.nodes[0].image = fixture.unused
            else:
                fixture.unused.packed_file.data = b"changed-packed-bytes"
            with self.subTest(fault=fault):
                after = fixture.policy.finish_bookend()
                self.assertIs(after["preserved"], False)
                self.assertIs(after["node_binding_inventory_complete"], True)
                self.assertEqual(after["graph_inventory_after"]["overflow_kinds"], [])
                self.assertEqual(after["initial_node_binding_missing_count"], 0)
                self.assertEqual(after["initial_node_binding_changed_count"], int(fault == "binding"))
                self.assertIs(after["packed_images_and_bytes_equal"], fault != "packed")

    def test_node_limit_is_unchanged_when_tree_budget_is_4096(self):
        self.assertEqual(policy.MAX_NODES, 100000)
        fixture = TreeBudgetFixture(1, max_trees=4096)
        fixture.tree.nodes = [texture(fixture.active, "node-"+str(i)) for i in range(9)]
        # Scale only the independent node limit for this asset-free fixture.
        with patch.object(policy, "MAX_NODES", 8):
            before = fixture.policy.begin_bookend()
            capture = fixture.policy.capture("node-limit", evict=True)
            after = fixture.policy.finish_bookend()
        self.assertIs(after["preserved"], False)
        self.assertEqual(capture["released_image_ids"], [])
        self.assertEqual(fixture.active.freed+fixture.unused.freed, 0)
        for graph in (before["graph_inventory"], capture["graph_inventory"], after["graph_inventory_after"]):
            self.assertEqual(graph["max_trees"], 4096)
            self.assertEqual(graph["max_nodes"], 8)
            self.assertEqual(graph["nodes_visited"], 9)
            self.assertEqual(graph["overflow_kinds"], ["nodes"])
            self.assertIs(graph["inventory_complete"], False)
        self.assertIn("max_nodes=8", " ".join(after["unknown_graphs_after"]))

    def test_missing_and_changed_binding_counts_have_separate_bounded_id_samples(self):
        fixture = TreeBudgetFixture(40, max_trees=4096)
        changed = sorted(mat.node_tree.pointer for mat in fixture.materials[:20])
        missing = sorted(mat.node_tree.pointer for mat in fixture.materials[20:])
        fixture.policy.begin_bookend()
        for mat in fixture.materials[:20]:
            mat.node_tree.nodes[0].image = fixture.unused
        del fixture.materials[20:]
        fixture.sync_scene()
        after = fixture.policy.finish_bookend()
        self.assertIs(after["preserved"], False)
        self.assertIs(after["node_binding_inventory_complete"], True)
        self.assertEqual(after["initial_node_binding_missing_count"], 20)
        self.assertEqual(after["initial_node_binding_changed_count"], 20)
        self.assertEqual(after["initial_node_binding_missing_tree_ids"], missing[:16])
        self.assertEqual(after["initial_node_binding_changed_tree_ids"], changed[:16])
        self.assertEqual(json.loads(json.dumps(after, allow_nan=False)), after)


if __name__ == "__main__":
    unittest.main()
