"""Explicit verified-DLL bridge; no automatic build, install or fallback."""
import ctypes
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np
import PIL
from PIL import Image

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
        if self.library.shadow_abi() != 0x00010001:
            raise ValueError('Native shadow ABI mismatch')
        self.call = self.library.RasterTriangles
        self.call.restype = ctypes.c_int
        self.call.argtypes = [ctypes.POINTER(ctypes.c_uint8), ctypes.c_uint64,
            ctypes.c_uint32, ctypes.c_uint32, ctypes.POINTER(ctypes.c_int32), ctypes.c_uint64,
            ctypes.POINTER(ctypes.c_int32), ctypes.c_uint64]
        self.or_call = self.library.MaskOr
        self.or_call.restype = ctypes.c_int
        self.or_call.argtypes = [ctypes.POINTER(ctypes.c_uint8), ctypes.POINTER(ctypes.c_uint8), ctypes.c_uint64]

    def draw_buffer(self, points32, triangles, size):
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
        return mask

    def draw(self, points32, triangles, size):
        return Image.fromarray(self.draw_buffer(points32, triangles, size))

    def or_into(self, destination, source):
        if not isinstance(destination, np.ndarray) or not isinstance(source, np.ndarray):
            raise ValueError('Owned NumPy byte masks required')
        destination, source = np.asarray(destination), np.asarray(source)
        if (destination.dtype != np.uint8 or source.dtype != np.uint8
                or destination.ndim != 2 or source.shape != destination.shape
                or not destination.flags.c_contiguous or not source.flags.c_contiguous
                or not destination.flags.writeable or destination.nbytes > 16*1024*1024):
            raise ValueError('Matching owned contiguous byte masks required')
        result = self.or_call(destination.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
            source.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)), destination.nbytes)
        if result:
            raise RuntimeError('Native mask OR refused: '+str(result))


class BinaryUnion(bounds.BinaryUnion):
    """Same six masks/encoder interface; one C call per membership group."""
    def __init__(self, width, height, rasterizer):
        if (type(width) is not int or type(height) is not int
                or not 1 <= width <= 2048 or not 1 <= height <= 2048
                or width*height*9*9 > bounds.MAX_MASK_BYTES):
            raise ValueError('Shadow union exceeds bounded canvas budget')
        self.width, self.height = width, height
        self.size = width*3, height*3
        self._buffers = [np.zeros((height*3, width*3), np.uint8) for _ in range(6)]
        # L-mode fromarray shares each contiguous byte buffer. These are read
        # views only; all future writes go through the owned buffers below.
        self.cases = [Image.fromarray(buffer) for buffer in self._buffers]
        self.groups = set()
        self.vertices = self.triangles = 0
        self.rows = []
        self.rasterizer = rasterizer

    def add(self, membership, points32, triangles):
        if type(membership) is not int or not 1 <= membership < 64 or membership in self.groups:
            raise ValueError('Invalid or duplicate shadow membership')
        points, triangles = bounds._geometry(points32, triangles)
        if self.vertices+len(points) > bounds.MAX_VERTICES or self.triangles+len(triangles) > bounds.MAX_TRIANGLES:
            raise ValueError('Shadow union geometry exceeds request bounds')
        big = self.rasterizer.draw_buffer(points, triangles, self.size)
        or_calls = 0
        for index in range(6):
            if membership & (1 << index):
                self.rasterizer.or_into(self._buffers[index], big)
                or_calls += 1
        self.vertices += len(points)
        self.triangles += len(triangles)
        self.groups.add(membership)
        self.rows.append(dict(membership=membership, inputTriangles=len(triangles), nativeCalls=1, orCalls=or_calls))
