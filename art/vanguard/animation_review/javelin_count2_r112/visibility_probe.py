"""Bounded inventory of the failed spare visibility path."""
import bpy
import json
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / 'art/tools'))
import anim_cookbook as ac
o = bpy.data.objects['Vanguard_Javelin_Left_C']
ad = o.animation_data
curves = []
if ad and ad.action:
    for fc in ac.channelbag(ad.action).fcurves:
        curves.append({'path': fc.data_path, 'index': fc.array_index, 'point_count': len(fc.keyframe_points), 'first': list(fc.keyframe_points[0].co), 'last': list(fc.keyframe_points[-1].co)})
rows = []
for f in (1, 30, 58, 62, 76, 101):
    bpy.context.scene.frame_set(f)
    bpy.context.view_layer.update()
    rows.append({'frame': f, 'hide_render': o.hide_render})
result = {'scene': bpy.data.filepath, 'action': ad.action.name if ad and ad.action else None, 'curves': curves, 'drivers': [d.data_path for d in ad.drivers] if ad else [], 'nla_tracks': [t.name for t in ad.nla_tracks] if ad else [], 'sampled_visibility': rows}
(HERE / 'static_visibility_trial_probe.json').write_text(json.dumps(result, indent=2) + '\n')
print('## R112 visibility inventory', json.dumps(result), flush=True)
