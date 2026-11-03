"""Explicit verified-DLL bridge; no automatic build, install or fallback."""
import ctypes
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np
import PIL
from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
spec = importlib.util.spec_from_file_location('native_batch_shadow_bounds', HERE.parent/'shadow_raster.py')
bounds = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bounds)


class Rasterizer:
    def __init__(self, dll):
        dll = Path(dll).resolve()
        if not dll.is_relative_to((ROOT/'_work').resolve()) or dll.name != 'shadow_batch.dll':
            raise ValueError('Explicit owned _work/shadow_batch.dll required')
        receipt = json.loads((dll.parent/'BUILD.json').read_text(encoding='utf-8'))
        if (PIL.__version__ != '12.3.0' or receipt.get('success') is not True
                or receipt.get('environment_unchanged') is not True
                or receipt.get('owner') != HERE.relative_to(ROOT).as_posix()
                or hashlib.sha256(dll.read_bytes()).hexdigest() != receipt.get('binary_sha256')):
            raise ValueError('Pillow version or native build receipt mismatch')
        for name in ('batch.c', 'pillow_polygon.inc', 'LICENSE.Pillow', 'build.py'):
            if hashlib.sha256((HERE/name).read_bytes()).hexdigest() != receipt['source_sha256'].get(name):
                raise ValueError('Native build input changed: '+name)
        self.receipt = receipt
        self.library = ctypes.CDLL(str(dll))
        self.library.shadow_abi.argtypes = []
        self.library.shadow_abi.restype = ctypes.c_uint32
        if self.library.shadow_abi() != 0x00010000:
            raise ValueError('Native shadow ABI mismatch')
        self.call = self.library.RasterTriangles
        self.call.restype = ctypes.c_int
        self.call.argtypes = [ctypes.POINTER(ctypes.c_uint8), ctypes.c_uint64,
            ctypes.c_uint32, ctypes.c_uint32, ctypes.POINTER(ctypes.c_int32), ctypes.c_uint64,
            ctypes.POINTER(ctypes.c_int32), ctypes.c_uint64]

    def draw(self, points32, triangles, size):
        width, height = size
        if (type(width) is not int or type(height) is not int
                or not 1 <= width <= 6144 or not 1 <= height <= 6144
                or width*height > 16*1024*1024):
            raise ValueError('Unbounded native shadow canvas')
        points, triangles = bounds._geometry(points32, triangles)
        points, triangles = np.ascontiguousarray(points), np.ascontiguousarray(triangles)
        mask = np.zeros((height, width), dtype=np.uint8)
        result = self.call(mask.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)), mask.nbytes,
            width, height, points.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)), len(points),
            triangles.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)), len(triangles))
        if result:
            raise RuntimeError('Native shadow batch refused or failed: '+str(result))
        return Image.fromarray(mask)


class BinaryUnion(bounds.BinaryUnion):
    """Same six masks/encoder interface; one C call per membership group."""
    def __init__(self, width, height, rasterizer):
        super().__init__(width, height)
        self.rasterizer = rasterizer

    def add(self, membership, points32, triangles):
        if type(membership) is not int or not 1 <= membership < 64 or membership in self.groups:
            raise ValueError('Invalid or duplicate shadow membership')
        points, triangles = bounds._geometry(points32, triangles)
        if self.vertices+len(points) > bounds.MAX_VERTICES or self.triangles+len(triangles) > bounds.MAX_TRIANGLES:
            raise ValueError('Shadow union geometry exceeds request bounds')
        big = self.rasterizer.draw(points, triangles, self.size)
        for index in range(6):
            if membership & (1 << index):
                self.cases[index] = ImageChops.lighter(self.cases[index], big)
        self.vertices += len(points)
        self.triangles += len(triangles)
        self.groups.add(membership)
        self.rows.append(dict(membership=membership, inputTriangles=len(triangles), nativeCalls=1))
