"""Convert a rendered cloth-ID pass into the game's RGBA team mask.

The ID image is only a geometry label: Workbench leaves bright RGB behind
transparent pixels and a tiny dither value on black surfaces. We derive alpha
from the approved beauty frame, suppress that residue, and attenuate red so
owner colour remains subdued. The source beauty pixels are never modified.
"""

import numpy as np
from PIL import Image


STRENGTH = 0.76


def from_id(beauty, raw_id, strength=STRENGTH):
    assert beauty.size == raw_id.size
    assert 0.0 < strength <= 1.0
    colour = np.asarray(beauty.convert("RGBA"), dtype=np.uint8)
    source = np.asarray(raw_id.convert("RGBA"), dtype=np.uint8)
    assert np.array_equal(colour[:, :, 3], source[:, :, 3]), "mask/beauty silhouette changed"
    alpha = colour[:, :, 3]
    red = np.rint(source[:, :, 0].astype(np.float32) * alpha / 255.0)
    red[red < 16.0] = 0.0
    red = np.rint(red * strength).astype(np.uint8)
    result = np.zeros_like(colour)
    result[:, :, 0] = red
    result[:, :, 3] = alpha
    assert not np.any(result[alpha == 0, 0])
    return Image.fromarray(result, "RGBA")
