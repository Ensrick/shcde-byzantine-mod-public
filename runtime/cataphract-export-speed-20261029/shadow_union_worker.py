"""Binary 3x union before the frozen Lanczos/149-alpha CSH1 transport.

The new SHU1 request groups objects by six-case membership. Pixels in each
large mask are only zero or255, so lighter() is exactly the original polygon
union. Filtering is performed once per final case, never before the union.
"""
import struct
import sys
import zlib

import numpy as np
from PIL import Image, ImageChops, ImageDraw

CASES = 6
MAX_VERTICES = 2_000_000
MAX_TRIANGLES = 4_000_000
MAX_MASK_BYTES = 128 * 1024 * 1024


def encode(mask, width, height):
    alpha = np.asarray(mask.resize((width, height), Image.Resampling.LANCZOS), dtype=np.uint16)
    alpha = np.rint(alpha * (149 / 255.)).astype(np.uint8)
    compressor = zlib.compressobj(6, zlib.DEFLATED, -15)
    return struct.pack('<4s2H', b'CSH1', width, height) + compressor.compress(alpha.tobytes()) + compressor.flush()


class BinaryUnion:
    def __init__(self, width, height):
        if not (1 <= width <= 2048 and 1 <= height <= 2048 and width * height * 9 * 8 <= MAX_MASK_BYTES):
            raise ValueError('Shadow union canvas exceeds the bounded binary-mask budget')
        self.width, self.height = width, height
        self.size = (width * 3, height * 3)
        self.cases = [Image.new('L', self.size, 0) for _ in range(CASES)]
        self.groups = set()
        self.vertices = self.triangles = 0

    def add(self, membership, quantized_points, triangles):
        if not 1 <= membership < 1 << CASES or membership in self.groups:
            raise ValueError('Invalid or duplicate shadow membership')
        points = np.asarray(quantized_points)
        triangles = np.asarray(triangles)
        if (points.dtype != np.dtype('<i4') or triangles.dtype != np.dtype('<i4') or
            points.ndim != 2 or points.shape[1] != 2 or triangles.ndim != 2 or triangles.shape[1] != 3 or
            not len(points) or not len(triangles) or triangles.min() < 0 or triangles.max() >= len(points)):
            raise ValueError('Invalid shadow union geometry')
        self.vertices += len(points); self.triangles += len(triangles)
        if self.vertices > MAX_VERTICES or self.triangles > MAX_TRIANGLES:
            raise ValueError('Shadow union geometry exceeds request bounds')
        self.groups.add(membership)
        big = Image.new('L', self.size, 0)
        draw = ImageDraw.Draw(big)
        # Same float64 decode,3x multiplication,half-pixel shift and truncation
        # as frozen fast_shadow.shadow_coverage. Chunk only the Python lists.
        scaled = points / 32. * 3 - .5
        for start in range(0, len(triangles), 16_384):
            polygons = scaled[triangles[start:start+16_384]].astype(np.int32).reshape(-1, 6).tolist()
            for polygon in polygons:
                draw.polygon(polygon, fill=255)
        for index in range(CASES):
            if membership & (1 << index):
                self.cases[index] = ImageChops.lighter(self.cases[index], big)

    def packets(self):
        if not self.groups or any(not any(mask & (1 << index) for mask in self.groups) for index in range(CASES)):
            raise ValueError('All six native shadow cases require geometry')
        return [encode(mask, self.width, self.height) for mask in self.cases]


def read_exact(stream, count):
    result = bytearray()
    while len(result) < count:
        block = stream.read(count-len(result))
        if not block:
            raise EOFError('Truncated shadow union request')
        result.extend(block)
    return result


def main(inp, out):
    while True:
        magic = inp.read(4)
        if not magic:
            return
        if magic != b'SHU1':
            raise ValueError('Unknown shadow union request')
        width, height, count = struct.unpack('<3I', read_exact(inp, 12))
        if not 1 <= count <= 63:
            raise ValueError('Invalid shadow union group count')
        union = BinaryUnion(width, height)
        for _ in range(count):
            membership, vertices, triangles = struct.unpack('<3I', read_exact(inp, 12))
            if not 1 <= vertices <= MAX_VERTICES or not 1 <= triangles <= MAX_TRIANGLES:
                raise ValueError('Invalid shadow union input sizes')
            if union.vertices + vertices > MAX_VERTICES or union.triangles + triangles > MAX_TRIANGLES:
                raise ValueError('Shadow union total exceeds request bounds')
            points = np.frombuffer(read_exact(inp, vertices*8), dtype='<i4').reshape(vertices, 2)
            indices = np.frombuffer(read_exact(inp, triangles*12), dtype='<i4').reshape(triangles, 3)
            union.add(membership, points, indices)
        packets = union.packets()
        out.write(b'SHU1')
        for packet in packets:
            out.write(struct.pack('<I', len(packet))); out.write(packet)
        out.flush()
        # Release the last six canvases before the next BinaryUnion allocates
        # its six. Assignment alone would retain the old RHS until allocation.
        del union, points, indices, packets, packet


if __name__ == '__main__':
    main(sys.stdin.buffer, sys.stdout.buffer)
