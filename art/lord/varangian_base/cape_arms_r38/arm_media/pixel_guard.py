"""Bounded finite/nonblack pixel refusal shared by native capture and packaging."""
import numpy as np

MAX_PIXELS = 640 * 720
POLICY = {'minimum_mean_rgb': .005, 'minimum_rgb_std': .01,
          'minimum_maximum_rgb': .1, 'maximum_pixels': MAX_PIXELS,
          'scope': 'Finite, nonblack and varied RGB pixels; no geometry/contact/appearance approval'}


class PixelRefusal(RuntimeError):
    def __init__(self, record):
        self.record = record
        super().__init__('Native/media pixel refusal: ' + str(record))


def inspect_rgb(values, backend):
    """Inspect normalized RGB floats, including Blender's loaded image values."""
    array = np.asarray(values, dtype=np.float32)
    if array.ndim != 3 or array.shape[2] != 3 or not 0 < array.shape[0] * array.shape[1] <= MAX_PIXELS:
        raise PixelRefusal({'backend': backend, 'shape': list(array.shape), 'reason': 'Unexpected/unbounded RGB dimensions'})
    finite = bool(np.isfinite(array).all())
    record = {'backend': backend, 'dimensions': [array.shape[1], array.shape[0]],
              'finite_rgb': finite, 'policy': POLICY}
    if finite:
        record.update(mean_rgb=float(array.mean(dtype=np.float64)),
                      rgb_std=float(array.std(dtype=np.float64)),
                      maximum_rgb=float(array.max()), minimum_rgb=float(array.min()))
        record['passed'] = (record['mean_rgb'] > POLICY['minimum_mean_rgb']
                            and record['rgb_std'] > POLICY['minimum_rgb_std']
                            and record['maximum_rgb'] > POLICY['minimum_maximum_rgb'])
    else:
        record['passed'] = False
    if not record['passed']:
        raise PixelRefusal(record)
    return record


def uint8_rgb(values):
    array = np.asarray(values)
    if array.dtype != np.uint8:
        raise PixelRefusal({'backend': 'decoded/Pillow RGB uint8', 'reason': 'Wrong decoded pixel type'})
    return inspect_rgb(array.astype(np.float32) / 255., 'decoded/Pillow RGB uint8 normalized')


def pillow_png(path, dimensions):
    from PIL import Image
    with Image.open(path) as image:
        if image.size != dimensions:
            raise PixelRefusal({'backend': 'Pillow PNG', 'reason': 'Wrong PNG dimensions'})
        return uint8_rgb(np.asarray(image.convert('RGB'), dtype=np.uint8))


def blender_png(path, dimensions):
    """One loaded PNG buffer at a time; remove only this private image datablock."""
    import bpy
    image = bpy.data.images.load(str(path), check_existing=False)
    try:
        if tuple(image.size) != dimensions:
            raise PixelRefusal({'backend': 'bpy image.pixels', 'reason': 'Wrong loaded PNG dimensions'})
        width, height = dimensions
        values = np.empty(width * height * 4, dtype=np.float32)
        image.pixels.foreach_get(values)
        return inspect_rgb(values.reshape(height, width, 4)[:, :, :3], 'bpy image.pixels loaded RGB floats')
    finally:
        bpy.data.images.remove(image)
