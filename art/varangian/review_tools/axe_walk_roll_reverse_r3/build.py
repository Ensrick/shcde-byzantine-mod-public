"""Exact quaternion-curve axial turn on the displayed rigid weapon only."""
import bpy,sys,math,json,numpy as np
from pathlib import Path
from mathutils import Quaternion,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
assert sha(SOURCE)==SOURCE_SHA
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False)
o=bpy.data.objects[WEAPON];assert not o.hide_render and o.rotation_mode=='QUATERNION'
original=o.animation_data.action;original.use_fake_user=True;action=original.copy();action.name='Axe walk R3 exact180degree reversal from R2'
channels=sorted([fc for fc in action.fcurves if fc.data_path=='rotation_quaternion'],key=lambda fc:fc.array_index)
assert len(channels)==4 and [f.array_index for f in channels]==list(range(4))
count=len(channels[0].keyframe_points);assert all(len(f.keyframe_points)==count for f in channels)
old={k:np.array([[getattr(p,k)[:] for p in f.keyframe_points] for f in channels]) for k in ['co','handle_left','handle_right']}
q=Quaternion((0,0,1),math.radians(180))
for k,a in old.items():
    assert np.max(np.abs(a[:,:,0]-a[0,:,0]))<1e-5,(k,'Quaternion spline X handles differ')
for i in range(count):
    assert len({fc.keyframe_points[i].interpolation for fc in channels})==1
    changed={k:Quaternion(a[:,i,1].tolist())@q for k,a in old.items()}
    for c,fc in enumerate(channels):
        p=fc.keyframe_points[i];p.handle_left_type=p.handle_right_type='FREE'
        for k,a in old.items():setattr(p,k,(float(a[c,i,0]),changed[k][c]))
for fc in channels:fc.update()
o.animation_data.action=action;bpy.context.scene.frame_set(0);bpy.context.view_layer.update()
candidate=S/'candidate_b.blend';assert not candidate.exists();bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
record('manifest.json',dict(source=str(SOURCE),source_sha256=SOURCE_SHA,candidate=str(candidate),candidate_sha256=sha(candidate),weapon=WEAPON,shaft_axis=[0,0,1],edge_axis=[0,-1,0],axial_turn_degrees=180,quaternion_delta=list(q),original_action=original.name,weapon_action=action.name,rotation_keys_per_component=count,method='Exact right multiplication of the original synchronized quaternion spline coefficients and Bezier handles. All other action channels preserved.',author_review='pending',deployment='none'))
print('AXE_HEAD_FORWARD_SAVED',sha(candidate),count,flush=True)
