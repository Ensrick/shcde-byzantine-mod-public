"""Reuse proven transport decoder with this action's actual native clock."""
from pathlib import Path
base=Path(__file__).parent.parent/'rear_cloth_r9/verify_review_transport.py'
code=base.read_text();assert code.count('frame + 119')==1
code=code.replace('frame + 119',"receipt['source_frames'][0] + frame - 1")
assert code.count('decoded = []')==1
code=code.replace('decoded = []', 'bpy.context.window.scene = scene\nassert bpy.context.scene == scene\ndecoded = []')
exec(compile(code,str(base),'exec'),globals())
