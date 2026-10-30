"""Scoped no-op assignment suppression over the frozen native batch method.

This candidate does not evaluate or edit poses, copy a render method, intercept
native operators, or retain RNA between batches. Every changed assignment and
every matrix assignment is forwarded. Native output and speed need Root's pilot.
"""
from contextlib import contextmanager


_SCALARS = {'hide_render': bool, 'visible_camera': bool, 'pass_index': int}


def _count(counts, name):
    counts[name] = counts.get(name, 0) + 1


class ObjectWrites:
    """Forward to one live temporary object; suppress only typed scalar no-ops."""
    __slots__ = ('_target', '_counts')

    def __init__(self, target, counts):
        object.__setattr__(self, '_target', target)
        object.__setattr__(self, '_counts', counts)

    def __getattr__(self, name):
        return getattr(self._target, name)

    def __setattr__(self, name, value):
        expected = _SCALARS.get(name)
        if expected is not None and type(value) is expected:
            current = getattr(self._target, name)
            if type(current) is expected and current == value:
                _count(self._counts, 'skipped_' + name)
                return
        if name in _SCALARS or name == 'matrix_world':
            _count(self._counts, 'forwarded_' + name)
        setattr(self._target, name, value)


class MaterialWrites:
    """Skip only an in-range assignment of the same non-null live material ID."""
    __slots__ = ('_target', '_counts')

    def __init__(self, target, counts):
        self._target, self._counts = target, counts

    def __getattr__(self, name):
        return getattr(self._target, name)

    def __len__(self):
        return len(self._target)

    def __iter__(self):
        return iter(self._target)

    def __getitem__(self, index):
        return self._target[index]

    def __setitem__(self, index, value):
        if type(index) is int and 0 <= index < len(self._target):
            current = self._target[index]
            if current is not None and value is not None and type(current) is type(value):
                pointer = current.as_pointer()
                if pointer != 0 and pointer == value.as_pointer():
                    _count(self._counts, 'skipped_material')
                    return
        _count(self._counts, 'forwarded_material')
        self._target[index] = value


class MeshWrites:
    """The original batch touches this proxy only through its material array."""
    __slots__ = ('_target', 'materials')

    def __init__(self, target, counts):
        self._target = target
        self.materials = MaterialWrites(target.materials, counts)

    def __getattr__(self, name):
        return getattr(self._target, name)


@contextmanager
def unchanged_writes(capture, counts):
    """Restore the identical original mapping objects even if native batch fails.

    Construct all proxies after the source scenes are loaded, and keep their
    lifetime within this blocking batch. They are never passed to bpy APIs.
    Nested scopes are refused before changing any mapping.
    """
    names = ('clones', 'tiles', 'tile_lights', 'source_lights', 'tile_geometry')
    original = {name: getattr(capture, name) for name in names}

    def wrap(value):
        if isinstance(value, ObjectWrites):
            raise RuntimeError('Refuse nested temporary RNA write scope')
        return ObjectWrites(value, counts)

    meshes = {}
    for key, (mesh, color, masked) in original['tile_geometry'].items():
        if isinstance(mesh, MeshWrites):
            raise RuntimeError('Refuse nested temporary mesh write scope')
        meshes[key] = (MeshWrites(mesh, counts), color, masked)
    replacement = dict(
        clones={key: wrap(value) for key, value in original['clones'].items()},
        tiles={key: {name: wrap(value) for name, value in group.items()}
               for key, group in original['tiles'].items()},
        tile_lights={key: [wrap(value) for value in group]
                     for key, group in original['tile_lights'].items()},
        source_lights=[wrap(value) for value in original['source_lights']],
        tile_geometry=meshes)
    try:
        for name, value in replacement.items():
            setattr(capture, name, value)
        yield
    finally:
        for name, value in original.items():
            setattr(capture, name, value)


class UnchangedWritesMixin:
    """Compose before the qualified capture class; inherit all original math."""
    def batch(self, *args, **kwargs):
        counts = getattr(self, '_unchanged_write_counts', None)
        if counts is None:
            counts = {}
            self._unchanged_write_counts = counts
        with unchanged_writes(self, counts):
            return super().batch(*args, **kwargs)
