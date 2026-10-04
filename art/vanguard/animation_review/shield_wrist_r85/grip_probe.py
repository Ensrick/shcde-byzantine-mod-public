import bpy,json,sys
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'));import common as h
m=json.loads((HERE/'manifest.json').read_text());rig=bpy.data.objects[m['rig']];h.c.ac.play(rig,bpy.data.actions[m['action']]);bpy.context.scene.frame_set(58);bpy.context.view_layer.update()
hand=rig.matrix_world@rig.pose.bones['hand_l'].matrix;center=hand@Vector(m['left_fist_center_hand_local']);rows={}
for n in ('Vanguard_Javelin_Left_B','Vanguard_Javelin_Left_C'):
 o=bpy.data.objects[n];axis=o.matrix_world.to_3x3().col[2].normalized();v=center-o.matrix_world.translation;nearest=o.matrix_world.translation+axis*v.dot(axis)
 rows[n]={'origin':list(o.matrix_world.translation),'fist':list(center),'nearest_axis':list(nearest),'distance_to_fist':(center-nearest).length,'origin_distance':v.length,'mesh_z_range':[min(v.co.z for v in o.data.vertices),max(v.co.z for v in o.data.vertices)]}
(HERE/'grip_probe.json').write_text(json.dumps(rows,indent=2)+'\n');print('## R85 actual shaft vs actual fist',rows,flush=True)
