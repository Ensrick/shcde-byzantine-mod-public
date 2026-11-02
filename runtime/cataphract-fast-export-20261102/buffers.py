"""Compact, exact reads of already-rendered native float fields.

This module imports no Blender state. ``images_getter`` must resolve the current
``bpy.data.images`` when called, after any ``open_mainfile``. A reader retains no
RNA objects between reads. The caller supplies owned scratch paths and retains
the existing covered-pixel finiteness/coverage checks; values are not normalized,
clamped, recolored or otherwise changed here.

Native fields retain 28 NumPy bytes per pixel: RGBA16 + three scalars4 each.
During the last scalar copy, the previous24 + RGBA scratch16 + scalar result4
coexist, at most44 NumPy bytes/pixel. This excludes Blender's decoded image,
downstream crops/packets and allocator overhead. The old five expanded RGBA
fields retain80 bytes/pixel and briefly require96 while copying the last field.
"""
from operator import index
from pathlib import Path
from typing import NamedTuple

import numpy as np


MAX_TILE_PIXELS = 8 * 1024 * 1024
NATIVE_NAMES = ("rgba", "zaid", "weight", "team")


class NativeFields(NamedTuple):
    rgba: np.ndarray
    aid: np.ndarray
    weight: np.ndarray
    team: np.ndarray


def _positive_integer(value, label):
    try:
        result = index(value)
    except TypeError as error:
        raise ValueError(label + " must be a positive integer") from error
    if isinstance(value, (bool, np.bool_)) or result <= 0:
        raise ValueError(label + " must be a positive integer")
    return result


def _extent(value):
    try:
        width, height = value
    except (TypeError, ValueError) as error:
        raise ValueError("Image extent must contain width and height") from error
    return (_positive_integer(width, "width"),
            _positive_integer(height, "height"))


class NativeFieldReader:
    """Read one owned image at a time, returning independent top-down arrays.

    ``unlink=True`` matches the old transport's successful-read cleanup. A
    failed load/read/cleanup leaves that field's file for diagnosis. Blender
    image removal is always attempted after a successful load, including errors.
    Scene replacement must occur between calls, not during an image read.
    """
    def __init__(self, images_getter, *, max_pixels=MAX_TILE_PIXELS, unlink=True):
        if not callable(images_getter):
            raise TypeError("A resolver for the current images collection is required")
        if type(unlink) is not bool:
            raise ValueError("unlink must be a boolean")
        self._images_getter = images_getter
        self.max_pixels = _positive_integer(max_pixels, "max_pixels")
        self.unlink = unlink

    def _read(self, path, expected_size, *, scalar):
        expected = _extent(expected_size)
        if expected[0] * expected[1] > self.max_pixels:
            raise ValueError("Expected image exceeds the pixel budget")
        path = Path(path)
        images = self._images_getter()
        image = images.load(str(path), check_existing=False)
        try:
            width, height = _extent(image.size)
            if (width, height) != expected:
                raise ValueError("Image extent differs from the declared tile extent")
            # Blender's float pixel API exposes four channels even for a BW EXR.
            data = np.empty(width * height * 4, np.float32)
            image.pixels.foreach_get(data)
            top_down = data.reshape(height, width, 4)[::-1]
            result = (top_down[:, :, 0] if scalar else top_down).copy()
        finally:
            images.remove(image)
        if self.unlink:
            path.unlink()
        return result

    def read_rgba(self, path, expected_size):
        return self._read(path, expected_size, scalar=False)

    def read_scalar(self, path, expected_size):
        return self._read(path, expected_size, scalar=True)

    def read_native(self, paths, expected_size):
        """Read only RGBA/zaid/weight/team; raw Depth is deliberately excluded.

        The compositor should omit the unused Depth output, or its caller must
        separately remove that owned file. This helper never discovers/deletes
        extra files. The exact four-path mapping prevents an accidental raw-Z
        load or reuse of a path already removed by an earlier field read.
        """
        if set(paths) != set(NATIVE_NAMES):
            raise ValueError("Exactly rgba, zaid, weight and team paths are required")
        selected = {name: Path(paths[name]) for name in NATIVE_NAMES}
        if len({path.resolve() for path in selected.values()}) != len(NATIVE_NAMES):
            raise ValueError("Each native field needs its own image path")
        rgba = self.read_rgba(selected["rgba"], expected_size)
        aid = self.read_scalar(selected["zaid"], expected_size)
        weight = self.read_scalar(selected["weight"], expected_size)
        team = self.read_scalar(selected["team"], expected_size)
        return NativeFields(rgba, aid, weight, team)
