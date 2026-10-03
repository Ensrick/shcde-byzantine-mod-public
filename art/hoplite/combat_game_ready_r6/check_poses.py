"""Check actual resampled export poses against the approved equipped scene."""
import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils import Quaternion,Vector
HERE=Path(__file__).resolve().parent;HOP=HERE.parent
sys.path.insert(0,str(HOP/'actions'));sys.dont_write_bytecode=True
import b1_common as b1,b2_common as b2
bpy.ops.wm.open_mainfile(filepath=str(HOP/'actions/overhand_pacing_r6/out/hoplite_overhand_pacing.blend'))
ctx=b1.Ctx();ctx.detach();ctx.turntable.animation_data_clear();ctx.turntable.rotation_euler.z=0
fingers={n:q.copy() for n,q in ctx.finger_pose.items()}
b2.attach_spear_to_palm(ctx,1.155);ctx.finger_pose=fingers
masks=b2.arm_masks(ctx);assert all(sum(v) for v in masks.values())
arms=bpy.data.objects[b2.ARMS_MESH];groups={g.index:g.name for g in arms.vertex_groups}
selected=np.array([bool(v.groups) and groups[max(v.groups,key=lambda g:g.weight).group] in {'lowerarm_r','hand_r',*b2.DIGITS} for v in arms.data.vertices]);assert selected.sum()>0
cuirass=bpy.data.objects['Byzantine_Quilted_Cuirass'];spear=ctx.props[b2.SPEAR]
results={};issues=[]
for path in sorted((HERE/'poses').glob('*.json')):
 doc=json.loads(path.read_text(encoding='utf-8'));a=next(iter(doc['actions'].values()));rows=[]
 for i in range(32):
  pose={n:(Quaternion(a['rotation_quaternion'][n][i]).normalized(),Vector(a['location'][n][i]) if n in a['location'] else Vector()) for n in b1.BODY}
  b1.apply_pose(ctx,pose)
  r={'phase':i,'right_wrist_swing_deg':b2.wrist_bend(ctx),'contacts':b2.prop_overlaps(ctx,pose,masks),'forearm_cuirass_pairs':b2.overlap_count(cuirass,arms,selected),'spear_ground_mm':1000*(min((spear.matrix_world@v.co).z for v in spear.data.vertices)-b1.GROUND_Z)}
  rows.append(r)
  if r['right_wrist_swing_deg']>8 or any(r['contacts'][k] for k in ('spear_body','spear_shield','shield_body')) or r['forearm_cuirass_pairs'] or r['spear_ground_mm']<-.5:issues.append([path.stem,i])
 results[path.stem]=rows;print('CHECKED EXPORT POSES',path.stem,flush=True)
report={'status':'sampled export poses pass' if not issues else 'needs correction','issues':issues,'samples':288,'selected_forearm_hand_vertices':int(selected.sum()),'coverage':'Actual 32 exported poses for all nine style/aim combinations against the approved equipped scene; right wrist, spear/body/shield, forearm/cuirass and actual spear-ground vertices. Source finger poses retained. Not continuous swept collision or live gameplay.','motions':results}
(HERE/'pose_checks.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
assert not issues,issues
