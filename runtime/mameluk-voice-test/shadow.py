"""Rasterize the native projected mesh using the same integer Pillow fill."""
import numpy as np
from PIL import Image, ImageDraw


def shadow_coverage(points, triangles, size, supersample):
    pixels = (np.asarray(points) * supersample - .5)[triangles].astype(np.int32).reshape(-1, 6)
    # Multiple tiny faces can project to the same ordered triangle after
    # integer truncation. An opaque union only needs to stamp each one once.
    keys = np.ascontiguousarray(pixels).view(np.dtype(('V', pixels.dtype.itemsize * 6))).ravel()
    _, unique = np.unique(keys, return_index=True)
    canvas = Image.new('L', tuple(n * supersample for n in size))
    draw = ImageDraw.Draw(canvas)
    for path in pixels[unique].tolist():
        draw.polygon(path, fill=255)
    return canvas.resize(size, Image.Resampling.LANCZOS)
