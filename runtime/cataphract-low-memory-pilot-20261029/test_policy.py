"""Pure policy boundaries; no Blender import, source edit or native render."""
import importlib.util
from pathlib import Path
import types
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('cat_low_memory_test_policy', HERE / 'policy.py')
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


class Image:
    def __init__(self, *, source='FILE', packed=True, dirty=False, loaded=True):
        self.source = source
        self.packed_file = object() if packed else None
        self.is_dirty = dirty
        self.has_data = loaded
        self.freed = 0

    def buffers_free(self):
        self.freed += 1
        self.has_data = False


class ImagePolicyTests(unittest.TestCase):
    def setup_scope(self, result=None, error=None, canonical=None):
        def original(image):
            if error:
                raise error
            return result
        class Images:
            def image(self, image):
                return canonical if canonical is not None else image
        native = types.SimpleNamespace(sha_image=original)
        return native, Images, original, Images.image

    def test_original_hash_object_returned_exactly(self):
        result = object()
        native, images, old, dedup = self.setup_scope(result=result)
        image = Image()
        with p.ScopedImageBuffers(native, images) as scope:
            self.assertIs(native.sha_image(image), result)
            self.assertEqual(image.freed, 1)
        self.assertIs(native.sha_image, old)
        self.assertIs(images.image, dedup)
        self.assertEqual(scope.report()['clean_buffer_evictions'], 1)

    def test_excluded_images_are_not_evicted(self):
        native, images, _, _ = self.setup_scope()
        excluded = [Image(source='GENERATED'), Image(packed=False), Image(dirty=True), Image(loaded=False)]
        unknown = Image()
        del unknown.is_dirty
        excluded.append(unknown)
        with p.ScopedImageBuffers(native, images):
            for image in excluded:
                native.sha_image(image)
        self.assertEqual([i.freed for i in excluded], [0] * len(excluded))

    def test_hash_failure_propagates_and_restores_both_functions(self):
        error = ValueError('original source guard failure')
        native, images, old, dedup = self.setup_scope(error=error)
        image = Image()
        with self.assertRaises(ValueError) as caught:
            with p.ScopedImageBuffers(native, images):
                native.sha_image(image)
        self.assertIs(caught.exception, error)
        self.assertIs(native.sha_image, old)
        self.assertIs(images.image, dedup)
        self.assertEqual(image.freed, 0)

    def test_body_failure_restores_both_functions(self):
        native, images, old, dedup = self.setup_scope()
        with self.assertRaisesRegex(RuntimeError, 'body'):
            with p.ScopedImageBuffers(native, images):
                raise RuntimeError('body')
        self.assertIs(native.sha_image, old)
        self.assertIs(images.image, dedup)

    def test_eviction_failure_propagates_and_restores_both_functions(self):
        native, images, old, dedup = self.setup_scope()
        image = Image()
        def failed_free():
            raise RuntimeError('buffer release failed')
        image.buffers_free = failed_free
        with self.assertRaisesRegex(RuntimeError, 'buffer release failed'):
            with p.ScopedImageBuffers(native, images):
                native.sha_image(image)
        self.assertIs(native.sha_image, old)
        self.assertIs(images.image, dedup)

    def test_dedup_result_unchanged_only_noncanonical_input_evicted(self):
        canonical = Image()
        native, images, _, _ = self.setup_scope(canonical=canonical)
        duplicate = Image()
        with p.ScopedImageBuffers(native, images):
            self.assertIs(images().image(duplicate), canonical)
            self.assertIs(images().image(canonical), canonical)
        self.assertEqual(duplicate.freed, 1)
        self.assertEqual(canonical.freed, 0)

    def test_null_dedup_input_and_dirty_duplicate_are_safe(self):
        canonical = Image()
        native, images, _, _ = self.setup_scope(canonical=canonical)
        dirty = Image(dirty=True)
        with p.ScopedImageBuffers(native, images):
            self.assertIs(images().image(None), canonical)
            self.assertIs(images().image(dirty), canonical)
        self.assertEqual(dirty.freed, 0)

    def test_scope_cannot_double_enter(self):
        native, images, old, dedup = self.setup_scope()
        scope = p.ScopedImageBuffers(native, images)
        with scope:
            with self.assertRaises(RuntimeError):
                scope.__enter__()
        self.assertIs(native.sha_image, old)
        self.assertIs(images.image, dedup)


class GroupTests(unittest.TestCase):
    def test_reuses_one_group_across_eight_faces_and_preserves_order(self):
        state = p.GroupResidency()
        events = []
        build = lambda keys: events.append(('build', keys))
        release = lambda: events.append(('release',))
        for _ in range(8):
            state.prepare(['b', 'a'], ['a', 'b', 'c'], build, release)
        self.assertEqual([e for e in events if e[0] == 'build'], [('build', ('b', 'a'))])
        state.prepare(['a', 'b'], ['a', 'b', 'c'], build, release)
        self.assertEqual(events[-2:], [('release',), ('build', ('a', 'b'))])
        self.assertEqual(state.report()['maximum_resident_contexts'], 2)

    def test_original_three_group_schedule_has_three_builds(self):
        state = p.GroupResidency()
        available = [str(i) for i in range(74)]
        resident = []
        maximum = 0
        def build(keys):
            nonlocal maximum
            self.assertEqual(resident, [])
            resident.extend(keys)
            maximum = max(maximum, len(resident))
        for group in [available[:14], available[14:44], available[44:]]:
            for _ in range(8):
                state.prepare(group, available, build, resident.clear)
        self.assertEqual(state.builds, 3)
        self.assertEqual(maximum, 30)
        state.clear(resident.clear)
        self.assertEqual(resident, [])
        self.assertEqual(state.active, ())

    def test_invalid_groups_refuse_before_releasing_live_group(self):
        state = p.GroupResidency()
        resident = ['a']
        state.active = ('a',)
        for keys in [[], ['a', 'a'], ['missing'], list(range(33))]:
            with self.assertRaises(ValueError):
                state.prepare(keys, ['a'], lambda keys: self.fail('build'), resident.clear)
            self.assertEqual(resident, ['a'])
            self.assertEqual(state.active, ('a',))

    def test_failed_build_cleans_partial_group_and_propagates(self):
        state = p.GroupResidency()
        resident = []
        def build(keys):
            resident.append(keys[0])
            raise ValueError('partial build')
        with self.assertRaisesRegex(ValueError, 'partial build'):
            state.prepare(['a'], ['a'], build, resident.clear)
        self.assertEqual(resident, [])
        self.assertEqual(state.active, ())

    def test_release_failure_does_not_mark_group_resident(self):
        state = p.GroupResidency()
        state.active = ('a',)
        def release():
            raise RuntimeError('release failure')
        with self.assertRaisesRegex(RuntimeError, 'release failure'):
            state.clear(release)
        self.assertEqual(state.active, ())


class MaterialOwnershipTests(unittest.TestCase):
    def test_success_and_failure_track_only_new_unprotected_materials(self):
        class Material:
            def __init__(self, identity):
                self.identity = identity
            def as_pointer(self):
                return self.identity
        for failed in (False, True):
            original, base_copy, tile_copy = [Material(i) for i in range(3)]
            materials, protected, owned = [original], [], []
            def builder():
                with p.TrackedMaterialCopies(materials, lambda: protected, owned):
                    materials.extend([base_copy, tile_copy])
                    protected.append(base_copy)
                    if failed:
                        raise ValueError('tile builder failure')
            if failed:
                with self.assertRaisesRegex(ValueError, 'tile builder failure'):
                    builder()
            else:
                builder()
            self.assertEqual(owned, [tile_copy])
            with p.TrackedMaterialCopies(materials, lambda: protected, owned):
                pass
            self.assertEqual(owned, [tile_copy])


if __name__ == '__main__':
    unittest.main(verbosity=2)
