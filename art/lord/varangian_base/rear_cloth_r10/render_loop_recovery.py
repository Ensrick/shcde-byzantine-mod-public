"""Five-angle EEVEE diagnostic of the only altered native interval, 804..840.

Author review uses the separate complete Cycles clips, not these renders.
"""
from pathlib import Path
import bpy, json, hashlib

base = Path(__file__).parent.parent / 'render_motion_checkpoint_r19.py'
original_scene = Path(bpy.data.filepath)
report = json.loads((original_scene.parent / 'report.json').read_text())
assert hashlib.sha256(original_scene.read_bytes()).hexdigest() == report['candidate_sha256']
assert report['loop_closure']['unchanged_native_prefix_through'] == 804
bpy.context.scene.frame_start = 804
bpy.context.scene.frame_end = 840
assert '--all5' in __import__('sys').argv
__file__ = str(base)
exec(compile(base.read_text(), str(base), 'exec'), globals())
(OUT / 'receipt.json').write_text(json.dumps(dict(
    candidate_sha256=report['candidate_sha256'], frames=[804,840],
    views=list(views), engine='BLENDER_EEVEE_NEXT',
    scope='Only changed recovery interval, five-angle agent diagnostic. Not author shader approval.'), indent=2))
