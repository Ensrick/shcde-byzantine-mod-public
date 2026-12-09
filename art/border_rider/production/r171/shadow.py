"""Faster exact union of the existing projected-shadow triangles at sprite scale."""
import numpy as np
from PIL import Image, ImageDraw


def coverage(points, triangles, size, supersample):
    """Draw each unique integer polygon once and preserve Pillow's filtering."""
    width, height = size
    if width * supersample > 2048 or height * supersample > 2048 or len(triangles) > 250_000:
        raise ValueError('Projected shadow exceeds the Border Rider raster budget')
    if not np.isfinite(points).all() or (np.abs(points) > 100_000).any():
        raise ValueError('Nonfinite projected shadow geometry')
    # The production finisher passes these floats through Pillow, which
    # truncates both coordinates toward zero before scanning polygons.
    coords = np.trunc(points * supersample - 0.5).astype(np.int32)
    polygons = coords[triangles]
    image = Image.new('L', (width * supersample, height * supersample))
    if not len(polygons):
        return image.resize(size, Image.Resampling.LANCZOS)

    # Border Rider's production exporter verifies a two-pixel canvas inset.
    # Use six unsigned ten/eleven-bit fields in one 64-bit deduplication key
    # where they fit. An out-of-range input keeps the exact vertex ordering.
    span = polygons.max(axis=(0, 1)).astype(np.int64) - polygons.min(axis=(0, 1)).astype(np.int64)
    bits_x, bits_y = [max(1, int(n).bit_length()) for n in span]
    if 3 * (bits_x + bits_y) <= 64:
        base = polygons.min(axis=(0, 1))
        encoded = (polygons.astype(np.int64) - base).astype(np.uint64)
        vertices = encoded[:, :, 0] | (encoded[:, :, 1] << bits_x)
        bits = bits_x + bits_y
        keys = vertices[:, 0] | (vertices[:, 1] << bits) | (vertices[:, 2] << (bits * 2))
        _, keep = np.unique(keys, return_index=True)
        polygons = polygons[keep]
    else:
        polygons = np.unique(polygons.reshape(-1, 6), axis=0).reshape(-1, 3, 2)
    draw = ImageDraw.Draw(image)
    low = polygons.min(axis=1)
    high = polygons.max(axis=1)
    if not ((low >= 0).all() and (high < image.size).all()):
        for polygon in polygons.reshape(-1, 6).tolist():
            draw.polygon(polygon, fill=255)
        return image.resize(size, Image.Resampling.LANCZOS)

    # Large triangles build the union first. A triangle whose inclusive box
    # is already painted cannot affect the silhouette. Query that box with
    # an integral image over only the area touched by the model.
    left, top = map(int, low.min(axis=0))
    right, bottom = map(int, high.max(axis=0) + 1)
    low -= (left, top)
    high -= (left, top)
    areas = np.prod(high - low + 1, axis=1)
    order = np.argsort(-areas, kind='stable')
    integral = np.zeros((bottom - top + 1, right - left + 1), dtype=np.int32)
    for offset in range(0, len(order), 8192):
        indices = order[offset:offset + 8192]
        if offset:
            occupied = np.asarray(image.crop((left, top, right, bottom))) != 0
            integral[1:, 1:] = occupied.cumsum(axis=0, dtype=np.int32).cumsum(axis=1, dtype=np.int32)
            x0, y0 = low[indices].T
            x1, y1 = (high[indices] + 1).T
            filled = integral[y1, x1] - integral[y0, x1] - integral[y1, x0] + integral[y0, x0]
            indices = indices[filled != areas[indices]]
        for polygon in polygons[indices].reshape(-1, 6).tolist():
            draw.polygon(polygon, fill=255)
    return image.resize(size, Image.Resampling.LANCZOS)
