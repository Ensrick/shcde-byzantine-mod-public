"""Saved collision padding versus the fixed, previously inspected front supports.

This is a conservative constraint-feasibility diagnostic, not cloth acceptance.
The same entry must reproduce conflict on the first setup and clear on a fix.
"""
import bpy,json,hashlib,sys,numpy as np
from pathlib import Path
socket=Path('C:/CodexArtBackups/lord-varangian/death_cloak_r14/front_socket_preflight_v2.json');s=json.loads(socket.read_text())
assert s['pass_socket_margin'] and s['samples']==649 and len(s['front_pins'])==6
cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];cl=next(m for m in cloth.modifiers if m.type=='CLOTH')
colliders=list(cl.collision_settings.collection.objects);body=[o for o in colliders if o.name.startswith('R14 unified collision ')]
floor=bpy.data.objects['R14 unified floor at z0'];assert len(body)>0 and floor in colliders
padding=max(o.collision.thickness_outer for o in body);epsilon=cl.collision_settings.distance_min;shell_half=.001
witnesses=[dict(index=i,**s['per_candidate_minimum'][str(i)],required_conservative_gap=padding+epsilon+shell_half,
 gap=s['per_candidate_minimum'][str(i)]['distance']-(padding+epsilon+shell_half)) for i in s['front_pins']]
assert np.linalg.norm(np.array(cloth.matrix_world)-np.eye(4))<1e-7
minimum_z=min(cloth.data.shape_keys.key_blocks[f'Neckline target {f:03d}'].data[i].co.z for f in range(120,445) for i in s['front_pins'])
floor_required=floor.collision.thickness_outer+epsilon+shell_half
passed=all(w['gap']>=0 for w in witnesses) and minimum_z>=floor_required
result=dict(setup_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),socket_preflight_sha256=hashlib.sha256(socket.read_bytes()).hexdigest(),
 body_outer_max_m=padding,cloth_distance_m=epsilon,actual_display_half_shell_m=shell_half,front_witnesses=witnesses,
 minimum_front_target_z_m=minimum_z,floor_required_gap_m=floor_required,pass_attachment_envelope=passed,
 scope='Conservative original fixed-front-socket minimum distance versus saved body padding plus cloth distance and1mm display half-shell. Floor target minimum uses all325 actual integer target keys. Not full simulated faces, signed interior, continuous collision or author naturalness approval.')
(Path(bpy.data.filepath).parent/'pin_envelope_audit.json').write_text(json.dumps(result,indent=2))
print('## Fixed socket envelope',passed,'body gap',padding+epsilon+shell_half,'minimum target z',minimum_z,flush=True)
assert passed==(sys.argv[-1]=='expect-clear')
