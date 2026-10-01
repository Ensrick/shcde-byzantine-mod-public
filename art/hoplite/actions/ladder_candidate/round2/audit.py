"""Saved-input preservation, support events and sampled equipped contacts."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils.bvhtree import BVHTree
manifest=json.loads((HERE/'manifest.json').read_text(encoding='utf-8'));contract=json.loads((HERE/'edit_contract.json').read_text(encoding='utf-8'))
assert sha(bpy.data.filepath)==manifest['base_sha256'] and sha(HERE/'climb.json')==manifest['action_sha256']
source=json.loads(Path(manifest['motion']).read_text(encoding='utf-8'));local=json.loads((HERE/'climb.json').read_text(encoding='utf-8'))
a=source['actions'][ACTION];b=local['actions'][ACTION]
assert a['location']==b['location'] and a['frames']==b['frames']
assert all(a['rotation_quaternion'][n]==b['rotation_quaternion'][n] for n in a['rotation_quaternion'] if n not in contract['allowed_rotations'])
ctx=b1.Ctx();rig=ctx.rig;saved={n:q.copy() for n,q in ctx.finger_pose.items()};preserved=beard_variant.protected_digest(list(bpy.data.objects))
b2.attach_spear_to_palm(ctx);ctx.finger_pose=saved;stow(ctx);guide(ctx)
motion=poses();old=rs.load_block({'blocks':{'c':{'source':'ladder_candidate/round1/climb.json','action':ACTION}}},'c')[0]
mirror=Matrix.Diagonal((-1.,1.,1.,1.));palm=mirror @ b2.L(b2.PALM) @ mirror
source_targets={}
for k,p in old.items():
 b1.apply_pose(ctx,p);source_targets[k]=(rig.matrix_world @ rig.pose.bones['hand_l'].matrix @ palm).translation
report={'base_sha256':manifest['base_sha256'],'action_sha256':manifest['action_sha256'],'protected_channels_exact':True,'selection_vertices_per_bone':selection(ctx),'samples':[],'source_motion_sha256':manifest['motion_sha256']}
body=[o for o in ctx.meshes if o.name not in set(rs.SHIELD_PARTS)|{b2.SPEAR}]
def mesh(obj):
 co,tri=b1.gk.world_mesh(obj);return co,tri,BVHTree.FromPolygons(co.tolist(),tri.tolist(),all_triangles=True)
keys=sorted(motion)
for i,k in enumerate(keys):
 nxt={n:(q.copy(),l.copy()) for n,(q,l) in motion[keys[(i+1)%12]].items()}
 if i==11:nxt['root'][1].z+=.3
 for frac in (0,.25,.5,.75):
  p=motion[k] if frac==0 else b1.interp([motion[k],nxt],frac);b1.apply_pose(ctx,p)
  assert all(min((rig.pose.bones[n].rotation_quaternion-q).magnitude,(rig.pose.bones[n].rotation_quaternion+q).magnitude)<1e-7 for n,q in saved.items())
  length_delta=max(abs((pb.tail-pb.head).length-pb.bone.length) for pb in rig.pose.bones);assert length_delta<1e-6
  row={'phase':k+frac,'deform_length_delta_m':length_delta,'shield_contacts':{},'spear_contacts':{},'spear_allowed_grip_pairs':{},'hand_direction_deg':{}}
  _,_,shield=mesh(ctx.props[b2.SHIELD]);_,_,spear=mesh(ctx.props[b2.SPEAR]);grip=(rig.matrix_world @ rig.pose.bones['hand_r'].matrix @ b2.L(b2.PALM)).translation
  if spear.overlap(shield):row['spear_contacts']['Stowed_shield']=len(spear.overlap(shield))
  for obj in body+[bpy.data.objects['Hoplite_Review_Ladder']]:
   co,tri,tree=mesh(obj);hits=shield.overlap(tree)
   if hits:
    row['shield_contacts'][obj.name]=len(hits)
    if k==1 and frac==0:row.setdefault('contact_centres',{})['shield_'+obj.name]=[(co[tri[idx]].mean(axis=0)).tolist() for _,idx in hits[:8]]
   hits=spear.overlap(tree);allowed=0
   # Only triangles actually weighted to right hand, close to its grip, are allowed.
   ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());em=ev.to_mesh();groups={g.index:g.name for g in obj.vertex_groups}
   gripbones={'hand_r'}|{n for n in b1.FINGERS if n.endswith('_r')}
   handverts={v.index for v in em.vertices if sum(g.weight for g in v.groups if groups.get(g.group) in gripbones)>.4}
   for _,idx in hits:
    if any(int(v) in handverts for v in tri[idx]) and all((Vector(co[v])-grip).length<.12 for v in tri[idx]):allowed+=1
   ev.to_mesh_clear()
   if allowed:row['spear_allowed_grip_pairs'][obj.name]=allowed
   if len(hits)>allowed:
    row['spear_contacts'][obj.name]=len(hits)-allowed
    if k==1 and frac==0:row.setdefault('contact_centres',{})['spear_'+obj.name]=[(co[tri[idx]].mean(axis=0)).tolist() for _,idx in hits[:8]]
  for s in 'lr':
   pb=rig.pose.bones;ha,lo=pb[f'hand_{s}'],pb[f'lowerarm_{s}'];mcp=sum((pb[f'{f}_01_{s}'].head for f in ('index','middle','ring','pinky')),Vector())/4
   row['hand_direction_deg'][s]=math.degrees((ha.head-lo.head).angle(mcp-ha.head))
  if frac==0:
   row['left_source_palm_target_miss_mm']=((rig.matrix_world @ rig.pose.bones['hand_l'].matrix @ palm).translation-source_targets[k]).length*1000
   row['right_ball_world']=list(rig.matrix_world @ rig.pose.bones['ball_r'].head);row['left_ball_world']=list(rig.matrix_world @ rig.pose.bones['ball_l'].head)
  report['samples'].append(row)
keyrows=[r for r in report['samples'] if int(r['phase'])==r['phase']]
right_anchor=Vector(keyrows[0]['right_ball_world']);left_anchor=Vector(keyrows[3]['left_ball_world'])
report['both_feet_planted_during_left_reach_max_mm']=max(max((Vector(r['right_ball_world'])-right_anchor).length,(Vector(r['left_ball_world'])-left_anchor).length)*1000 for r in keyrows if 6<=r['phase']<=9)
report['left_palm_target_max_mm']=max(r.get('left_source_palm_target_miss_mm',0) for r in report['samples'])
report['shield_max_unintended_triangle_pairs']=max(sum(r['shield_contacts'].values()) for r in report['samples'])
report['spear_max_unintended_triangle_pairs']=max(sum(r['spear_contacts'].values()) for r in report['samples'])
report['direction_range_deg']={s:[min(r['hand_direction_deg'][s] for r in report['samples']),max(r['hand_direction_deg'][s] for r in report['samples'])] for s in 'lr'}
report['coverage']='48 sampled poses, including quarter/intermediate/seam. Spear and shield vs all body meshes and preview ladder. Right hand/finger-weighted grip triangles within 120mm allowed and reported. Triangle intersections do not prove absence of containment/continuous clearance. Original left palm target and boot-ball support are placement diagnostics; skin contact inspected visually. Wrist direction is not full anatomical certification. Native Hoplite runtime unimplemented/unproven.'
bpy.ops.wm.open_mainfile(filepath=manifest['base']);assert beard_variant.protected_digest(list(bpy.data.objects))==preserved
report['fresh_reopen_model_and_rig_exact']=True;report['fingers_saved_unchanged']=True
(HERE/'audit.json').write_bytes(json.dumps(report,indent=2).encode('utf-8'))
print('## R2 audit',json.dumps({k:v for k,v in report.items() if k not in ('samples','selection_vertices_per_bone')}),flush=True)
