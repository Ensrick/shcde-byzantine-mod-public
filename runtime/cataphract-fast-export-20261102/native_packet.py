"""CLY1 encoding with correctly rounded millimetres from float32 source depth.

The frozen producer's crop, validation, five half channels, uncovered sentinel,
header and DEFLATE transport are preserved. Only the intermediate multiplication
for depth quantization is promoted: float32 *1000 can introduce an artificial
half tie, whereas float64 exactly holds a finite float32 times integer1000.
This module does not qualify a whole render, change the loader, or install data.
Optional compression levels affect only lossless DEFLATE; level6 remains default.
The explicit original-facing-group option instead preserves the frozen float32
product and its historical codes; the default remains exact float64 scaling.
"""
import struct
import zlib

import numpy as np


def quantize_depth_mm(depth, *, original_facing_groups=False):
    """Nearest-even mm codes, with explicit frozen-product compatibility."""
    if type(original_facing_groups) is not bool:
        raise ValueError("Original-facing-group depth selection must be an exact bool")
    depth = np.asarray(depth, dtype=np.float32)
    assert np.isfinite(depth).all(), "Finite source depth is required"
    scaled = depth*1000 if original_facing_groups else depth.astype(np.float64)*1000
    return np.rint(scaled).clip(0, 65534).astype(np.uint16)


def encode(rgba, depth, team, origin=(0, 0), *, compression_level=6, original_facing_groups=False):
    if type(original_facing_groups) is not bool:
        raise ValueError("Original-facing-group depth selection must be an exact bool")
    if type(compression_level) is not int or compression_level not in (1, 3, 6):
        raise ValueError("compression_level must be a Python integer: 1, 3 or 6")
    rgba = np.asarray(rgba, dtype=np.float32)
    depth = np.asarray(depth, dtype=np.float32)
    team = np.asarray(team, dtype=np.float32)
    assert rgba.ndim == 3 and rgba.shape[2] == 4 and depth.shape == team.shape == rgba.shape[:2]
    assert np.isfinite(rgba).all() and np.isfinite(team).all() and (rgba >= 0).all() and rgba[:, :, :3].max() <= 64
    assert rgba[:, :, 3].max() <= 1.001 and team.min() >= 0 and np.max(team-rgba[:, :, 3]) <= .002

    active = rgba[:, :, 3] > 0
    # Only bounds are needed; retain row/column indices rather than one pair
    # of int64 coordinates for every covered pixel.
    rows = np.flatnonzero(active.any(axis=1))
    columns = np.flatnonzero(active.any(axis=0))
    assert len(columns), "Empty source component"
    x, y = int(columns[0]), int(rows[0])
    right, bottom = int(columns[-1]+1), int(rows[-1]+1)
    colours = rgba[y:bottom, x:right]
    cropped_depth = depth[y:bottom, x:right]
    cropped_team = team[y:bottom, x:right]
    covered = colours[:, :, 3] > 0
    assert (np.isfinite(cropped_depth[covered]).all() and cropped_depth[covered].min() > 0
            and cropped_depth[covered].max() < 65.534), "Actual finite camera depth required on every covered native pixel"

    height, width = colours.shape[:2]
    x, y = x+origin[0], y+origin[1]
    assert (width <= 2048 and height <= 2048 and width*height <= 1048576
            and 0 <= x and 0 <= y and x+width <= 4096 and y+height <= 4096)
    dtype = np.dtype([("fields", "<f2", (5,)), ("depth", "<u2")])
    pixels = np.zeros((height, width), dtype=dtype)
    pixels["fields"][:, :, :4] = colours
    pixels["fields"][:, :, 4] = np.minimum(cropped_team, colours[:, :, 3])
    pixels["depth"] = 65535
    pixels["depth"][covered] = quantize_depth_mm(cropped_depth[covered], original_facing_groups=original_facing_groups)

    compressor = zlib.compressobj(compression_level, zlib.DEFLATED, -15)
    # pixels is an owned C-contiguous array; zlib consumes this view synchronously.
    raw = memoryview(pixels).cast("B")
    packet = (struct.pack("<4s6H", b"CLY1", width, height, x, y, 2, 0)
              + compressor.compress(raw)+compressor.flush())
    return packet, dict(x=x, y=y, width=width, height=height, bytes=len(packet),
        source="Native scene-linear premultiplied RGB/alpha, authored3D team coverage, camera depth mm", scale=2)
