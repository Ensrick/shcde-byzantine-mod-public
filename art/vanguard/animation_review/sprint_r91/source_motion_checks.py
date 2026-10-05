"""Check baked full-body sprint against captured transfer and original finger locals."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3];sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'));import common as h
m=json.loads((HERE/'manifest.json').read_text());d=json.loads((HERE/'donor_capture.json').read_text());assert h.sha(bpy.data.filepath)==m['sha256'];rig=bpy.data.objects[m['rig']];h.c.ac.play(rig,bpy.data.actions[m['action']]);scene=bpy.context.scene
exclude=set(m['fingers'])|set(d['rig_audit']['target_only'])|{'clavicle_r','upperarm_r','lowerarm_r','hand_r','clavicle_l','upperarm_l','lowerarm_l','hand_l'};checked=[];error=0;proxy_error=0;worst=None;rows=[];maxstep=0;previous=None
ordered=sorted(rig.data.bones,key=lambda b:len(b.parent_recursive));shift=m['constant_ground_shift_world']/(rig.matrix_world.to_3x3()@Vector((0,0,1))).z
for sample in d['rows']:
 f=sample['frame'];scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
 expected_matrices={}
 for b in ordered:
  n=b.name;raw=sample['pose'][n];loc=Vector(raw['loc'])
  if n=='root':loc.z+=shift
  q=Quaternion(raw['q']);q.normalize()
  basis=Matrix.LocRotScale(loc,q,Vector(d['carry'][n]['scale']))
  base=expected_matrices[b.parent.name]@b.parent.matrix_local.inverted()@b.matrix_local if b.parent else b.matrix_local
  expected_matrices[n]=base@basis
 for n,p in rig.pose.bones.items():
  if n in exclude:continue
  expected=expected_matrices[n]
  proxy=Matrix(sample['pose'][n]['matrix']);proxy.translation.z+=shift
  proxy_error=max(proxy_error,max(abs(a-b) for ra,rb in zip(proxy,p.matrix) for a,b in zip(ra,rb)))
  diff=max(abs(a-b) for ra,rb in zip(expected,p.matrix) for a,b in zip(ra,rb))
  if diff>error:error=diff;worst=[f,n,diff]
  if n not in checked:checked.append(n)
 pose={n:p.matrix.to_quaternion() for n,p in rig.pose.bones.items()}
 if previous:
  step=max((min(math.degrees(q.rotation_difference(previous[n]).angle),360-math.degrees(q.rotation_difference(previous[n]).angle)),n) for n,q in pose.items());maxstep=max(maxstep,step[0])
 previous=pose
 verts,_=h.c.ac.world_mesh(bpy.data.objects['Male_Peasant_Feet']);elbow=rig.pose.bones['lowerarm_l'].head;shoulder=rig.pose.bones['upperarm_l'].head
 rows.append(dict(frame=f,sole_min_world_z=float(verts[:,2].min()),elbow_world_below_shoulder=(rig.matrix_world@shoulder).z-(rig.matrix_world@elbow).z))
assert error<3e-5,('Full body donor changed beyond constant floor offset',worst)
r=dict(sha256=m['sha256'],source_sha256=d['sha256'],source_action=d['action'],samples=len(d['rows']),non_equipped_source_bones=checked,maximum_matrix_error=error,unscaled_proxy_matrix_error=proxy_error,inherited_walk_scale_max_deviation=max(abs(s-1) for n,p in d['carry'].items() for s in p['scale']),source_duration=20/30,candidate_duration=40/60,constant_floor_shift_world=m['constant_ground_shift_world'],sole_min=min(r['sole_min_world_z'] for r in rows),sole_max=max(r['sole_min_world_z'] for r in rows),max_joint_step_over_1_192_seconds=maxstep,rows=rows,scope='Saved whole core/leg donor rotations/translations reconstructed with inherited accepted-walk bone scales and a single constant root offset. Direct unscaled-proxy discrepancy reported separately. Ground clearance measured; foot no-slip/physically correct flight is visual review, not certified by this check.')
(HERE/'source_motion_checks.json').write_text(json.dumps(r,indent=2)+'\n');print('## Full-body sprint source preserved',len(checked),'bones, error',error,flush=True)
