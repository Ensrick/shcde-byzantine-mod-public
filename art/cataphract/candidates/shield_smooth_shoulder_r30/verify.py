"""Saved source-position attributes and material team eligibility proof."""
import bpy,sys,json,numpy as np
from pathlib import Path
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_smooth_shoulder_r30'
sys.path.insert(0,str(R/'art/cataphract/candidates/rear_trim_r7'));import common as c
rec=json.loads((OUT/'manifest.json').read_text());outline=json.loads((OUT/'outline_probe.json').read_text());checks=[]
for v in rec['variants']:
 source=R/v['source_library'];assert c.sha(source)==v['source_library_sha256'];bpy.ops.wm.open_mainfile(filepath=str(source))
 old={role:np.array([p.co[:] for p in bpy.data.objects[v['objects'][role]].data.vertices]) for role in ['board','paint']}
 flags={role:[s.material.get('team_colour') for s in bpy.data.objects[v['objects'][role]].material_slots] for role in ['board','paint']}
 previous=next(x for x in json.loads((R/'art/cataphract/review/shield_straight_tip_r29/manifest.json').read_text())['variants'] if x['key']==v['key']);assert c.sha(R/previous['library'])==previous['library_sha256'];bpy.ops.wm.open_mainfile(filepath=str(R/previous['library']));old29=np.array([p.co[:] for p in bpy.data.objects[v['objects']['board']].data.vertices])
 candidate=R/v['library'];assert c.sha(candidate)==v['library_sha256'];bpy.ops.wm.open_mainfile(filepath=str(candidate))
 for role in ['board','paint']:
  obj=bpy.data.objects[v['objects'][role]];a=obj.data.attributes['R30_Source_Local_Position'];assert a.domain=='POINT' and a.data_type=='FLOAT_VECTOR'
  assert np.array_equal(np.array([p.vector[:] for p in a.data]),old[role]);assert [s.material.get('team_colour') for s in obj.material_slots]==flags[role]
 board=bpy.data.objects[v['objects']['board']];saved=np.array([p.co[:] for p in board.data.vertices]);errors={'left':[],'right':[]};center=rec['anchor'][0];low=min(z for x,z in outline['hull_xz']);join,width=outline['widest'];band=rec['shoulder_blend_source_m'];slope=width/(join-low-band/2)
 for x,z in outline['hull_xz']:
  if z>=join:continue
  distances=np.linalg.norm(old['board'][:,[0,2]]-np.array([x,z]),axis=1);i=int(np.argmin(distances));assert distances[i]<1e-6
  side='left' if x<center else 'right';z=old['board'][i,2];d=join-z;expected_half=rec['face_scale']*(width-slope*d*d/(2*band) if d<band else slope*(z-low))
  errors[side].append(abs(abs(saved[i,0]-center)-expected_half))
 residual={side:max(values) for side,values in errors.items()};assert all(x<.0003 for x in residual.values()),residual
 right=sorted([(z,x) for x,z in outline['hull_xz'] if x>center]);j=max(range(len(right)),key=lambda i:right[i][1]);triplet=right[j-1:j+2];indices=[int(np.argmin(np.linalg.norm(old['board'][:,[0,2]]-np.array([x,z]),axis=1))) for z,x in triplet]
 def corner_angle(co):
  a,b,c=co[indices][:,[0,2]];u=(b-a)/np.linalg.norm(b-a);w=(c-b)/np.linalg.norm(c-b);return float(np.degrees(np.arccos(np.clip(u@w,-1,1))))
 old_angle,new_angle=corner_angle(old29),corner_angle(saved);assert new_angle<old_angle*.45,(old_angle,new_angle)
 checks.append({'key':v['key'],'shoulder_sampled_turn_before_after_degrees':[old_angle,new_angle],'saved_pre_edit_position_attribute_exact':True,'material_team_flags_exact':True,'saved_lower_edge_profile_residual_m':residual,'profile_checked_vertices':{side:len(values) for side,values in errors.items()}});print('## smooth shoulder saved proof',v['key'],residual,flush=True)
(OUT/'attribute_checks.json').write_text(json.dumps({'variants':checks,'scope':'Saved source-coordinate shader mapping and material team flags; not native masks or animation clearance.'},indent=2))
