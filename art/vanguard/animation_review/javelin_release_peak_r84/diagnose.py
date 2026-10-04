"""Separate arm-relative, world and screen speed around actual release."""
import bpy,sys,json,math,hashlib
from pathlib import Path
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'));import common as h
m=json.loads((HERE.parent/'javelin_acceleration_r83/manifest.json').read_text());assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==m['sha256']
rig=bpy.data.objects[m['rig']];h.c.ac.play(rig,bpy.data.actions[m['action']]);socket=Matrix(m['overhand_socket_hand_local']);rows=[];last=None
for i in range(145):
 t=36+i*.25;bpy.context.scene.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update();ps=rig.pose.bones
 palm=rig.matrix_world@ps['hand_r'].matrix@socket;ch=rig.matrix_world@ps['spine_03'].matrix;rel=ch.inverted()@palm
 up=(ps['spine_03'].matrix.to_3x3().inverted()@ps['upperarm_r'].matrix.to_3x3()).to_quaternion();el=ps['upperarm_r'].matrix.to_3x3().col[1].angle(ps['lowerarm_r'].matrix.to_3x3().col[1])
 r={'frame':t,'palm_world':list(palm.translation),'palm_chest':list(rel.translation),'elbow_flex_deg':math.degrees(el)}
 if last is not None:
  r.update(world_m_s=(palm.translation-last['world']).length*160,chest_relative_m_s=(rel.translation-last['rel']).length*160,upperarm_chest_deg_s=min(math.degrees(up.rotation_difference(last['up']).angle),360-math.degrees(up.rotation_difference(last['up']).angle))*160,elbow_deg_s=abs(math.degrees(el-last['el']))*160)
 rows.append(r);last={'world':palm.translation.copy(),'rel':rel.translation.copy(),'up':up.copy(),'el':el}
report={'scene':m['scene'],'sha256':m['sha256'],'release_frame':58,'rows':rows};(HERE/'source_diagnosis.json').write_text(json.dumps(report,indent=2)+'\n')
for r in rows:
 if r['frame']%1==0:print('##',r,flush=True)
