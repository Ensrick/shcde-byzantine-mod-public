"""Authorized image-only native-loader regression: no scene open/render/save/solve."""
from pathlib import Path
import sys
import hashlib
import json
import bpy
import numpy as np

OWN = Path(__file__).resolve().parent
sys.path.insert(0, str(OWN))
import media_common as mc
import pixel_guard as guard

OUT = mc.ROOT / 'pixel_guard_dense18_v1'
BLACK = mc.ROOT / 'media_gpu_v2/review__rear/rear_walk/057.png'
GOOD = mc.ROOT / 'repair_frame354_v2/057.png'
EXPECTED = {'black': '6ebb15a8261cfa2cab0ed6141401d47689772c9a21278d65add2fa6ae13c2a2e',
            'repaired': '115d68c4f582ae80fd4dec0d577b708c71bf4c4b985ace2fcf8f75f41b38fc9c'}

assert Path(bpy.app.binary_path).resolve() == mc.BLENDER.resolve()
mc.check_executables(blender=True)
assert not bpy.data.filepath, 'Image-only check must not open any native scene'
OUT.mkdir(exist_ok=False)
results = {}
before_images = tuple(bpy.data.images)
for name, path in (('black', BLACK), ('repaired', GOOD)):
    assert mc.sha(path) == EXPECTED[name]
    try:
        result = guard.blender_png(path, mc.SIZE)
        assert name == 'repaired', 'Black baseline unexpectedly accepted'
        results[name] = {'expected': 'GREEN', 'observed': 'ACCEPTED', 'pixels': result}
    except guard.PixelRefusal as failure:
        assert name == 'black', 'Repaired actual native frame unexpectedly refused'
        results[name] = {'expected': 'RED', 'observed': 'REFUSED', 'pixels': failure.record}
    assert tuple(bpy.data.images) == before_images, 'Private loaded image datablock leaked'
    assert mc.sha(path) == EXPECTED[name], 'Read-only regression source changed'

python_paths = {}
for path in (Path(sys.executable), Path(np.__file__)):
    if path.is_file():
        python_paths[str(path)] = mc.sha(path)
try:
    import PIL
    pillow = {'available': True, 'version': PIL.__version__, 'path': str(PIL.__file__), 'init_sha256': mc.sha(PIL.__file__)}
except ImportError:
    pillow = {'available': False, 'used_by_native_capture': False, 'native_backend': 'bpy image.pixels'}
receipt = {'schema': 'R36 dense18 actual native image-loader pixel regression v1',
           'status': 'PASS: actual preserved black RED and actual native354 replacement GREEN',
           'blender_binary': str(bpy.app.binary_path), 'blender_sha256': mc.sha(bpy.app.binary_path),
           'blender_version': bpy.app.version_string, 'python_version': sys.version,
           'python_profile_sha256': python_paths, 'numpy_version': np.__version__, 'pillow_profile': pillow,
           'regression_script_sha256': mc.sha(Path(__file__)), 'pixel_guard_sha256': mc.sha(OWN / 'pixel_guard.py'),
           'media_common_sha256': mc.sha(OWN / 'media_common.py'), 'policy': guard.POLICY,
           'inputs': {str(BLACK): EXPECTED['black'], str(GOOD): EXPECTED['repaired']}, 'results': results,
           'image_datablock_cleanup': 'Private images removed; initial image datablocks unchanged',
           'native_scene_opened': False, 'renders': 0, 'native_saves': 0, 'native_solves': 0,
           'limits': 'Original-resolution image-loader/refusal regression only. Future1554-vertex candidate capture/resume dispatch, cloth contacts, visual quality and loop remain separate.'}
mc.write_new_json(OUT / 'BLENDER_PIXEL_GUARD.json', receipt)
print('## R36 actual bpy pixel guard regression passed', json.dumps(results), flush=True)
