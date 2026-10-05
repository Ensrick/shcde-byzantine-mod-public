"""Read-only source shoulder/elbow anatomy in ladder rig space."""
import bpy,json,sys,math
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'));import common as h
m=json.loads((HERE.parent/'ladder_r93/manifest.json').read_text());assert h.sha(bpy.data.filepath)==m['sha256']
rig=bpy.data.objects[m['rig']];h.c.ac.play(rig,bpy.data.actions[m['action']]);rows=[]
for f in range(1,145,12):
 bpy.context.scene.frame_set(f);bpy.context.view_layer.update();ps=rig.pose.bones
 row=dict(frame=f,points={n:list(ps[n].head) for n in ('clavicle_l','upperarm_l','lowerarm_l','hand_l')},rotations={n:list(ps[n].rotation_quaternion) for n in ('clavicle_l','upperarm_l','lowerarm_l','hand_l')})
 rows.append(row);print('## SOURCE',row,flush=True)
(HERE/'source_anatomy.json').write_text(json.dumps(dict(sha256=m['sha256'],rows=rows),indent=2)+'\n')
