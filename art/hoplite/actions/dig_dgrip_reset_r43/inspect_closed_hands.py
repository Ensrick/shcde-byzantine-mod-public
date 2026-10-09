"""Read actual closed-hand anatomy; no trial calibration or scene writes."""
import json,sys
from pathlib import Path
import bpy
from mathutils import Vector
H=Path(__file__).resolve().parent;A=H.parent;ROOT=H.parents[3]
sys.path.insert(0,str(A/'dig_arm_push_r26'))
from arm_solver import hand_axes
bpy.ops.wm.open_mainfile(filepath=str(A/'dig_r20/out/key/p14.blend'));bpy.context.scene.frame_set(16)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];W=rig.matrix_world;T=bpy.data.objects['B3_Shovel'].matrix_world
rows={}
for s in 'lr':
    hand=W@rig.pose.bones['hand_'+s].matrix;inv=hand.inverted();G=T.inverted()@hand
    rows[s]={'axes':[list(v) for v in hand_axes(rig,s)],'old_channel_local':list(G.to_3x3().inverted()@Vector((0,0,1))),'old_cavity_local':list(G.inverted()@Vector((0,0,G.translation.z))),'finger_joints':{b.name:{'head':list(inv@W@b.head),'tail':list(inv@W@b.tail)} for b in rig.pose.bones if b.name.startswith(('thumb','index','middle','ring','pinky')) and b.name.endswith('_'+s)}}
(H/'closed_hand_observations.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf-8');print(json.dumps(rows,indent=2))
