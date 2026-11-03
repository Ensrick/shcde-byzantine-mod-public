"""Non-loading image API, active graph and cache-policy controls; no Blender."""
import importlib.util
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


if __name__ == "__main__":
    unittest.main()
