"""Small Blender reproducer for lost source-key timing at dense sample joins."""
import bpy,json
from pathlib import Path
ROOT=Path('D:/CodexArtReviews/sentinel_axe_acceleration_r71')
def curve(times):
    action=bpy.data.actions.new('R71_dense_key_reproducer')
    f=action.fcurves.new('location',index=0);f.keyframe_points.add(len(times))
    for p,(t,value) in zip(f.keyframe_points,times):p.co=(t,value);p.interpolation='LINEAR'
    f.update();return f
failed=curve(((22.5,0),(22.5548298794755,1),(22.5625,1.3),(22.625,2)))
fixed=curve(((22.5,0),(22.5548298794755,1),(22.625,2)))
out={'near_key_before_count':4,'near_key_after_count':len(failed.keyframe_points),
     'source_value':1,'near_key_actual_value':float(failed.evaluate(22.5548298794755)),
     'semantic_priority_count':len(fixed.keyframe_points),'semantic_priority_value':float(fixed.evaluate(22.5548298794755)),
     'coverage':'Minimal Blender FCurve update/evaluate; actual rig regression is in retime and timing_audit reports.'}
assert len(failed.keyframe_points)==3 and abs(failed.evaluate(22.5548298794755)-1)>.2
assert len(fixed.keyframe_points)==3
assert abs(fixed.evaluate(22.5548298794755)-1)<1e-5
(ROOT/'near_key_reproducer.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out),flush=True)
