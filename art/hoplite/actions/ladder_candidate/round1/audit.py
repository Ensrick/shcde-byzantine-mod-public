"""Fresh saved-input audit and 24 discrete climbing contact/kit diagnostics."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils.bvhtree import BVHTree
import numpy as np
manifest=json.loads((HERE/'manifest.json').read_text(encoding='utf-8'))
assert sha(bpy.data.filepath)==manifest['base_sha256'] and sha(manifest['motion'])==manifest['motion_sha256']
assert sha(HERE/'climb.json')==manifest['action_sha256']
source=json.loads(Path(manifest['motion']).read_text(encoding='utf-8'))
local=json.loads((HERE/'climb.json').read_text(encoding='utf-8'))
assert source['actions']['Shared_Ladder_Climb']==local['actions'][ACTION]
ctx=b1.Ctx();rig=ctx.rig;saved_fingers={n:q.copy() for n,q in ctx.finger_pose.items()}
selected=selection(ctx)
base_objects=list(bpy.data.objects);preserved=beard_variant.protected_digest(base_objects)
stow(ctx);ladder=guide(ctx)
motion=poses();keys=sorted(motion);report={'base_sha256':manifest['base_sha256'],'source_motion_sha256':manifest['motion_sha256'],'derived_action_identical_to_source':True,'selection_vertices_per_bone':selected,'fingers_saved_unchanged':True,'samples':[]}
names=[o.name for o in ctx.meshes if o.name not in set(rs.SHIELD_PARTS)|{b2.SPEAR}]
for i,phase in enumerate(keys):
 next_pose=motion[keys[(i+1)%len(keys)]]
 if i==len(keys)-1:
  next_pose={n:(q.copy(),l.copy()) for n,(q,l) in next_pose.items()};next_pose['root'][1].z+=.30
 for fraction in (0,.5):
  pose=motion[phase] if fraction==0 else b1.interp([motion[phase],next_pose],fraction)
  b1.apply_pose(ctx,pose)
  assert all(min((rig.pose.bones[n].rotation_quaternion-q).magnitude,(rig.pose.bones[n].rotation_quaternion+q).magnitude)<1e-7 for n,q in saved_fingers.items())
  lengths=[abs((b.tail-b.head).length-b.bone.length) for b in rig.pose.bones]
  assert max(lengths)<1e-6,'A deform bone scaled or stretched'
  shield_co,shield_tri=b1.gk.world_mesh(ctx.props[b2.SHIELD]);tree=BVHTree.FromPolygons(shield_co.tolist(),shield_tri.tolist(),all_triangles=True)
  row={'phase':phase+fraction,'deform_bone_max_length_delta_m':max(lengths),'shield_body_triangle_pairs':{},'hands':{}}
  for name in names+['Hoplite_Review_Ladder']:
   co,tri=b1.gk.world_mesh(bpy.data.objects[name]);other=BVHTree.FromPolygons(co.tolist(),tri.tolist(),all_triangles=True);hits=len(tree.overlap(other))
   if hits:row['shield_body_triangle_pairs'][name]=hits
  for side in 'lr':
   hand=rig.pose.bones[f'hand_{side}'];fore=rig.pose.bones[f'lowerarm_{side}']
   mcp=sum((rig.pose.bones[f'{finger}_01_{side}'].head for finger in ('index','middle','ring','pinky')),Vector())/4
   row['hands'][side]={'forearm_to_palm_direction_deg':math.degrees((hand.head-fore.head).angle(mcp-hand.head))}
   if fraction==0:
    first,n0=source['meta']['limbs'][f'hand_{side}'];j=phase-first;shares=source['meta']['share']
    share=0 if j<0 else (1 if j>=len(shares) else shares[j]);arc=math.sin(math.pi*share) if 0<share<1 else 0
    target=Vector((-.15 if side=='r' else .15,-(.20-.06*arc),.25+.30*(n0+share)))
    # Original named palm socket measures placement; visual skin/rung contact is checked separately.
    mirror=Matrix.Diagonal((-1.,1.,1.,1.))
    palm=b2.L(b2.PALM) if side=='r' else mirror @ b2.L(b2.PALM) @ mirror
    socket=rig.matrix_world @ hand.matrix @ palm
    row['hands'][side].update({'source_socket_target_distance_mm':(socket.translation-target).length*1000,'on_rung':arc==0})
  report['samples'].append(row)
report['coverage']='24 discrete samples: all 12 source phases and halfway samples, including last-to-first one rung higher. Shield vs every equipped body mesh and guide; saved finger channels, deform lengths, palm direction and original mirrored power-socket target diagnostics. Current skin/rung and boot/rung contact judged visually, not numerically certified by inherited socket. No continuous clearance or calibrated human joint certificate. Native Hoplite ladder runtime remains unimplemented/unproven.'
report['shield_contact_max_triangle_pairs']=max((sum(r['shield_body_triangle_pairs'].values()) for r in report['samples']),default=0)
report['hand_direction_range_deg']={s:[min(r['hands'][s]['forearm_to_palm_direction_deg'] for r in report['samples']),max(r['hands'][s]['forearm_to_palm_direction_deg'] for r in report['samples'])] for s in 'lr'}
report['source_socket_target_max_mm']={s:max(r['hands'][s].get('source_socket_target_distance_mm',0) for r in report['samples']) for s in 'lr'}
# Fresh disk reopen proves the unsaved review did not alter the accepted model.
bpy.ops.wm.open_mainfile(filepath=manifest['base']);assert beard_variant.protected_digest(list(bpy.data.objects))==preserved
assert sha(manifest['base'])==manifest['base_sha256']
report['fresh_reopen_model_and_rig_exact']=True
(HERE/'audit.json').write_bytes(json.dumps(report,indent=2).encode('utf-8'))
print('## Ladder audit: 24 samples, shield max pairs',report['shield_contact_max_triangle_pairs'],'hands',report['hand_direction_range_deg'],'socket miss mm',report['source_socket_target_max_mm'],flush=True)
