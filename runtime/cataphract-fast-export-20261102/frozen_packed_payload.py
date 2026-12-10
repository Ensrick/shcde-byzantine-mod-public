"""Read packed texture bytes once in one synchronous native verification."""
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
import hashlib

_witness = ContextVar("cataphract_packed_texture_witness", default=None)
_reuse_payloads = ContextVar("cataphract_reuse_packed_texture_payloads", default=True)
_UNCACHED = object()
FILM_PAYLOAD_MODES = ("uncached", "cached")


def _read_digest(packed, size):
    data = packed.data
    if size is not None and (not isinstance(data, (bytes, bytearray, memoryview)) or len(data) != size):
        raise RuntimeError("Packed payload length/type changed")
    return hashlib.sha256(data).hexdigest()


def packed_digest(image, packed, *, size=None):
    witness = _witness.get()
    if witness is None or witness is _UNCACHED:
        return _read_digest(packed, size)
    return witness(image, packed, size=size)


@contextmanager
def diagnostic_payload_mode(mode):
    """Select the read policy for one worker's matched film."""
    if mode not in FILM_PAYLOAD_MODES or _witness.get() is not None:
        raise ValueError("Select a diagnostic read policy before catalogue verification")
    token = _reuse_payloads.set(mode == "cached")
    try:
        yield
    finally:
        _reuse_payloads.reset(token)


@contextmanager
def catalogue_payload_witness():
    if _witness.get() is not None:
        raise ValueError("A packed-image verification is already active")
    witness = _PackedPayloadWitness() if _reuse_payloads.get() else _UNCACHED
    token = _witness.set(witness)
    try:
        yield None if witness is _UNCACHED else witness
    finally:
        _witness.reset(token)
        if witness is not _UNCACHED:
            witness.clear()


@dataclass(frozen=True)
class _PackedTexture:
    image: object
    packed_pointer: int
    size: int
    digest: str


class _PackedPayloadWitness:
    """Memo for a single read-only pass through immutable catalogue roots.

    The caller must create a new witness for each pass, and the pass must
    contain no rendering, native writes, file load, or external callbacks.
    Metadata and graph associations are still read at each reference.
    """

    def __init__(self, *, maximum_images=512):
        if type(maximum_images) is not int or not 0 < maximum_images <= 512:
            raise ValueError("Packed-image count must be bounded by 512")
        self.maximum_images = maximum_images
        self._textures = {}
        self.references = 0
        self.read_bytes = 0

    def __call__(self, image, packed, *, size):
        image_pointer, packed_pointer, observed_size = image.as_pointer(), packed.as_pointer(), packed.size
        if size is not None and size != observed_size:
            raise RuntimeError("Packed payload length/type changed")
        size = observed_size
        if (any(type(value) is not int or value <= 0 for value in (image_pointer, packed_pointer, size))
                or size > 256 * 2**20):
            raise ValueError("Live packed-image pointer and bounded payload required")
        self.references += 1
        cached = self._textures.get(image_pointer)
        if cached is not None:
            if (cached.image != image or cached.packed_pointer != packed_pointer or cached.size != size):
                raise ValueError("Packed image identity changed during synchronous verification")
            return cached.digest
        digest = _read_digest(packed, size)
        if (image.as_pointer(), packed.as_pointer(), packed.size) != (image_pointer, packed_pointer, size):
            raise ValueError("Packed image identity changed during payload read")
        if len(self._textures) < self.maximum_images:
            self._textures[image_pointer] = _PackedTexture(image, packed_pointer, size, digest)
        self.read_bytes += size
        return digest

    def clear(self):
        self._textures.clear()
