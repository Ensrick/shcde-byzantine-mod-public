"""Child-local cache eviction and bounded group scheduling; no Blender import."""
from contextlib import AbstractContextManager


class TrackedMaterialCopies(AbstractContextManager):
    """Capture newly allocated materials even if the original builder raises."""

    def __init__(self, materials, protected, owned):
        self.materials, self.protected, self.owned = materials, protected, owned

    def __enter__(self):
        if len(self.materials) > 20000:
            raise RuntimeError('Unexpected material population')
        self.before = {material.as_pointer() for material in self.materials}
        return self

    def __exit__(self, kind, value, traceback):
        protected = {material.as_pointer() for material in self.protected()}
        owned = {material.as_pointer() for material in self.owned}
        for material in self.materials:
            identity = material.as_pointer()
            if identity not in self.before and identity not in protected and identity not in owned:
                self.owned.append(material)
        return False


class ScopedImageBuffers(AbstractContextManager):
    """Return original image hashes/dedup results, then evict clean packed caches.

    This is broader than the qualified unused-image-only policy. It may evict a
    clean image that a later render reloads. Fresh packet comparisons are required.
    Image datablocks, packed bytes and source shader graphs are never removed.
    """

    def __init__(self, native, image_cache_class):
        self.native = native
        self.image_cache_class = image_cache_class
        self.hashed = self.duplicates = self.released = self.dirty_skipped = 0
        self._entered = False

    def release(self, image):
        if image is None or image.source != 'FILE' or image.packed_file is None or not image.has_data:
            return
        if getattr(image, 'is_dirty', True):
            self.dirty_skipped += 1
            return
        image.buffers_free()
        self.released += 1

    def __enter__(self):
        if self._entered:
            raise RuntimeError('Image-buffer scope cannot be entered twice')
        self._entered = True
        self.old_hash = self.native.sha_image
        self.old_image = self.image_cache_class.image

        def hashed(image):
            value = self.old_hash(image)
            self.hashed += 1
            self.release(image)
            return value

        def canonical(cache, image):
            result = self.old_image(cache, image)
            if image is not None and result is not image:
                self.duplicates += 1
                self.release(image)
            return result

        self.native.sha_image = hashed
        self.image_cache_class.image = canonical
        return self

    def __exit__(self, kind, value, traceback):
        self.native.sha_image = self.old_hash
        self.image_cache_class.image = self.old_image
        self._entered = False
        return False

    def report(self):
        return dict(original_hash_calls=self.hashed, noncanonical_inputs=self.duplicates,
                    clean_buffer_evictions=self.released, dirty_buffer_skips=self.dirty_skipped,
                    changes_source_bytes=False, equivalent_rendering_proven=False)


class GroupResidency:
    """Own one ordered group; retain it across facings and release before replacement."""

    def __init__(self):
        self.active = ()
        self.builds = self.releases = self.maximum = 0

    def clear(self, release):
        try:
            release()
        finally:
            if self.active:
                self.releases += 1
            self.active = ()

    def prepare(self, keys, available, build, release):
        keys = tuple(keys)
        if not 1 <= len(keys) <= 32 or len(set(keys)) != len(keys) or not set(keys) <= set(available):
            raise ValueError('One ordered, unique group of at most 32 known cases is required')
        if keys == self.active:
            return False
        self.clear(release)
        try:
            build(keys)
        except BaseException:
            self.clear(release)
            raise
        self.active = keys
        self.builds += 1
        self.maximum = max(self.maximum, len(keys))
        return True

    def report(self):
        return dict(active=list(self.active), group_builds=self.builds,
                    group_releases=self.releases, maximum_resident_contexts=self.maximum)
