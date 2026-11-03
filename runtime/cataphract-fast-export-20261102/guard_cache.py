"""Exact image-hash reuse within one synchronous, read-only source guard.

Only Session.verify is a permitted caller. Do not wrap construction, rendering,
scene loading or a callback which changes images. No result survives the scope.
The original hash still runs for every distinct live image identity. Existing
ScopedImageBuffers may be nested inside this scope, retaining its logical calls
and immediate eviction of clean decoded image buffers.
"""
from contextlib import AbstractContextManager
import threading


_active = {}
_lock = threading.RLock()


def _plain_identity(value):
    if value is None or type(value) in (str, bytes, int, bool):
        return value
    if type(value) is tuple:
        return tuple(_plain_identity(item) for item in value)
    raise TypeError("Scene identity must contain only immutable plain values")


class ReadOnlyImageHashScope(AbstractContextManager):
    """Memoize exact original hashes; never reuse them across mutable phases.

    The identity callback must freshly read the current Main/scene identity and
    return plain values, for example
    (bpy.data.filepath, bpy.context.scene.as_pointer()).
    Retained Image references live only until exit. This is not a change watcher:
    image mutation inside the callback is forbidden by the read-only contract.
    """

    def __init__(self, native, *, scene_identity, maximum_images=2048):
        if not callable(scene_identity):
            raise TypeError("A fresh scene-identity callback is required")
        if type(maximum_images) is not int or not 1 <= maximum_images <= 2048:
            raise ValueError("Source guard image population must be bounded by2048")
        self.native, self.scene_identity = native, scene_identity
        self.maximum_images = maximum_images
        self.logical_calls = self.original_calls = self.hits = self.maximum = 0
        self._entries = {}
        self._entered = self._used = False

    def _check_scope(self):
        if not self._entered or threading.get_ident() != self._thread:
            raise RuntimeError("Image hashes require their active synchronous guard thread")
        if _plain_identity(self.scene_identity()) != self._scene:
            raise RuntimeError("Main/scene identity changed inside the read-only guard")

    def _hash(self, image):
        self._check_scope()  # Check Main before touching a possibly stale Image RNA.
        pointer = image.as_pointer()
        if type(pointer) is not int or pointer <= 0:
            raise RuntimeError("A live Image identity is required")
        self.logical_calls += 1
        if pointer in self._entries:
            previous, value = self._entries[pointer]
            if image != previous:
                raise RuntimeError("An Image pointer was reused inside the read-only guard")
            self.hits += 1
            return value
        if len(self._entries) >= self.maximum_images:
            raise RuntimeError("Read-only guard image population exceeded its bound")
        self.original_calls += 1
        value = self._original(image)
        self._check_scope()
        if type(value) is not str or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
            raise RuntimeError("The original image guard must return its exact SHA256 string")
        self._entries[pointer] = (image, value)
        self.maximum = max(self.maximum, len(self._entries))
        return value

    def __enter__(self):
        with _lock:
            if self._used or id(self.native) in _active:
                raise RuntimeError("Read-only image guard scopes cannot be reused or nested")
            original = self.native.sha_image
            if not callable(original):
                raise TypeError("Original source image hash must be callable")
            scene = _plain_identity(self.scene_identity())
            self._original, self._scene = original, scene
            self._thread = threading.get_ident()
            self._wrapper = self._hash
            self._entered = self._used = True
            _active[id(self.native)] = self
            self.native.sha_image = self._wrapper
        return self

    def __exit__(self, kind, value, traceback):
        error = None
        try:
            self._check_scope()
            if self.native.sha_image is not self._wrapper:
                raise RuntimeError("Another image-hash wrapper outlived the read-only guard")
        except BaseException as caught:
            error = caught
        finally:
            with _lock:
                self.native.sha_image = self._original
                if _active.get(id(self.native)) is self:
                    del _active[id(self.native)]
                self._entries.clear()
                self._original = self._scene = self._wrapper = None
                self._entered = False
                self.native = self.scene_identity = None
        if error is not None:
            if kind is None:
                raise error
            if hasattr(value, "add_note"):
                value.add_note("Read-only image guard cleanup: " + str(error))
        return False

    def report(self):
        return dict(logical_hash_calls=self.logical_calls, original_hash_calls=self.original_calls,
                    reused_hash_calls=self.hits, maximum_cached_image_identities=self.maximum,
                    retained_image_references=len(self._entries),
                    scope="one synchronous read-only Session.verify",
                    cross_phase_cache=False, native_timing_verified=False)
