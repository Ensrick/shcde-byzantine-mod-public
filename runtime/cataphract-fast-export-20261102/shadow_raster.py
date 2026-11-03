"""Lossless binary shadow unions; native projection and encoding stay external.

Raster work is bounded in triangle blocks. Only exact ordered-coordinate
duplicates and polygons whose inclusive clipped bbox is already solid vanish.
Degenerate polygons retain Pillow semantics. Filtering must follow final union.
"""
import numpy as np
from PIL import Image, ImageChops, ImageDraw

MAX_VERTICES = 2_000_000
MAX_TRIANGLES = 4_000_000
MAX_MASK_BYTES = 128 * 1024 * 1024
BLOCK_TRIANGLES = 32_768
MAX_ROI_PIXELS = 2_000_000


def _geometry(points, triangles):
    points, triangles = np.asarray(points), np.asarray(triangles)
    if (points.dtype != np.dtype('<i4') or triangles.dtype != np.dtype('<i4')
            or points.ndim != 2 or points.shape[1] != 2
            or triangles.ndim != 2 or triangles.shape[1] != 3
            or len(points) > MAX_VERTICES or len(triangles) > MAX_TRIANGLES
            or (len(triangles) and (triangles.min() < 0 or triangles.max() >= len(points)))):
        raise ValueError('Invalid or unbounded quantized shadow geometry')
    return points, triangles


def _unique_polygons(points, triangles):
    # Preserve the frozen float64 decode, scale, half-pixel shift and int32
    # truncation. Integer quantized input cannot overflow this conversion.
    polygons = (points[triangles] / 32. * 3 - .5).astype(np.int32)
    low = polygons.min(axis=(0, 1)).astype(np.int64)
    span = polygons.max(axis=(0, 1)).astype(np.int64)-low
    xb, yb = (max(1, int(value).bit_length()) for value in span)
    if 3*(xb+yb) <= 64:
        codes = (polygons[:, :, 0].astype(np.int64)-low[0]).astype(np.uint64)
        codes |= (polygons[:, :, 1].astype(np.int64)-low[1]).astype(np.uint64) << xb
        keys = codes[:, 0] | codes[:, 1] << (xb+yb) | codes[:, 2] << (2*(xb+yb))
        _, indices = np.unique(keys, return_index=True)
    else:
        _, indices = np.unique(polygons.reshape(-1, 6), axis=0, return_index=True)
    return polygons[indices]


def rasterize(points32, triangles, size, seed=None):
    """Return a binary3x L mask and counters; size is the actual raster canvas.

    Seed pixels must already belong to every final case this mask will affect.
    This function copies the seed and never changes input arrays or images.
    """
    width, height = size
    if (type(width) is not int or type(height) is not int
            or not 1 <= width <= 6144 or not 1 <= height <= 6144
            or width*height*8 > MAX_MASK_BYTES):
        raise ValueError('Shadow raster exceeds bounded canvas budget')
    points, triangles = _geometry(points32, triangles)
    if seed is None:
        big = Image.new('L', size, 0)
    else:
        if (not isinstance(seed, Image.Image) or seed.mode != 'L' or seed.size != size
                or sum(seed.histogram()[1:255])):
            raise ValueError('Shadow seed must be a matching binary L mask')
        big = seed.copy()
    draw = ImageDraw.Draw(big)
    stats = dict(inputTriangles=len(triangles), uniqueTriangles=0, drawCalls=0,
                 coveredBboxes=0, outsideBboxes=0, blocks=0)
    for start in range(0, len(triangles), BLOCK_TRIANGLES):
        polygons = _unique_polygons(points, triangles[start:start+BLOCK_TRIANGLES])
        stats['blocks'] += 1
        stats['uniqueTriangles'] += len(polygons)
        low = polygons.min(axis=1).astype(np.int64)
        high = polygons.max(axis=1).astype(np.int64)
        left, top = np.maximum(low.min(axis=0), 0)
        right, bottom = np.minimum(high.max(axis=0)+1, size)
        rw, rh = int(right-left), int(bottom-top)
        if rw < 1 or rh < 1:
            stats['outsideBboxes'] += len(polygons)
            continue
        if rw*rh > MAX_ROI_PIXELS:
            for polygon in polygons.reshape(-1, 6).tolist():
                draw.polygon(polygon, fill=255)
            stats['drawCalls'] += len(polygons)
            continue
        low = np.maximum(low, [left, top])-[left, top]
        high = np.minimum(high, [right-1, bottom-1])-[left, top]
        valid = (low <= high).all(axis=1)
        stats['outsideBboxes'] += int((~valid).sum())
        areas = np.prod(high-low+1, axis=1)
        order = np.argsort(areas, kind='stable')[::-1]
        order = order[valid[order]]
        for offset in range(0, len(order), 4096):
            indices = order[offset:offset+4096]
            solid = np.asarray(big.crop((int(left), int(top), int(right), int(bottom)))) != 0
            integral = np.zeros((rh+1, rw+1), np.int32)
            integral[1:, 1:] = solid.cumsum(axis=0, dtype=np.int32).cumsum(axis=1, dtype=np.int32)
            lo, hi = low[indices], high[indices]
            sums = (integral[hi[:, 1]+1, hi[:, 0]+1]-integral[lo[:, 1], hi[:, 0]+1]
                - integral[hi[:, 1]+1, lo[:, 0]]+integral[lo[:, 1], lo[:, 0]])
            keep = indices[sums != areas[indices]]
            stats['coveredBboxes'] += len(indices)-len(keep)
            stats['drawCalls'] += len(keep)
            for polygon in polygons[keep].reshape(-1, 6).tolist():
                draw.polygon(polygon, fill=255)
    return big, stats


class BinaryUnion:
    """Six native membership masks; callers supply the unchanged CSH1 encoder."""
    def __init__(self, width, height):
        if (type(width) is not int or type(height) is not int
                or not 1 <= width <= 2048 or not 1 <= height <= 2048
                # Six outputs, intersection seed, raster copy and lighter RHS.
                or width*height*9*9 > MAX_MASK_BYTES):
            raise ValueError('Shadow union exceeds bounded canvas budget')
        self.width, self.height = width, height
        self.size = width*3, height*3
        self.cases = [Image.new('L', self.size, 0) for _ in range(6)]
        self.groups = set()
        self.vertices = self.triangles = 0
        self.rows = []

    def add(self, membership, points32, triangles):
        if type(membership) is not int or not 1 <= membership < 64 or membership in self.groups:
            raise ValueError('Invalid or duplicate shadow membership')
        points, triangles = _geometry(points32, triangles)
        if self.vertices+len(points) > MAX_VERTICES or self.triangles+len(triangles) > MAX_TRIANGLES:
            raise ValueError('Shadow union geometry exceeds request bounds')
        affected = [index for index in range(6) if membership & (1 << index)]
        seed = self.cases[affected[0]]
        for index in affected[1:]:
            seed = ImageChops.darker(seed, self.cases[index])
        big, stats = rasterize(points, triangles, self.size, seed)
        for index in affected:
            self.cases[index] = ImageChops.lighter(self.cases[index], big)
        self.groups.add(membership)
        self.vertices += len(points)
        self.triangles += len(triangles)
        self.rows.append(dict(membership=membership, **stats))

    def packets(self, encode):
        if not self.groups or any(not any(mask & (1 << index) for mask in self.groups) for index in range(6)):
            raise ValueError('All six native shadow cases require geometry')
        return [encode(mask, self.width, self.height) for mask in self.cases]
