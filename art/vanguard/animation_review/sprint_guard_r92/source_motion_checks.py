"""Verify scoped local edits against the exact saved R91 action, not the raw donor."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Matrix,Quaternion,Vector
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'));import common as h
m=json.loads((HERE/'manifest.json').read_text());d=json.loads((HERE/'source_capture.json').read_text());assert h.sha(bpy.data.filepath)==m['sha256'] and d['source_sha256']==m['source_sha256']
rig=bpy.data.objects[m['rig']];ps=rig.pose.bones;h.c.ac.play(rig,bpy.data.actions[m['action']]);scene=bpy.context.scene
allowed=set(m['allowed_changed_local_bones']);protected=set(ps.keys())-allowed
leg_names=['root','pelvis','thigh_l','thigh_r','calf_l','calf_r','foot_l','foot_r','ball_l','ball_r']
leg_names=[n for n in leg_names if n in ps]
error=0;local_error=0;shield_before=[];shield_after=[];rows=[]
for row in d['rows']:
 f=row['frame'];scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
 for n in protected:
  p=ps[n];r=row['pose'][n];q=Quaternion(r['q']);q.normalize();actual=p.rotation_quaternion.normalized()
  if actual.dot(q)<0:actual.negate()
  local_error=max(local_error,max(abs(a-b) for a,b in zip(actual,q)),max(abs(a-b) for a,b in zip(p.location,r['loc'])),max(abs(a-b) for a,b in zip(p.scale,r['scale'])))
 for n in leg_names:
  expected=Matrix(row['pose'][n]['matrix']);error=max(error,max(abs(a-b) for ra,rb in zip(expected,ps[n].matrix) for a,b in zip(ra,rb)))
 shield_before.append(Matrix(row['pose']['lowerarm_l']['matrix']).to_quaternion());shield_after.append(ps['lowerarm_l'].matrix.to_quaternion())
 v=ps['neck_01'].head-ps['spine_01'].head
 rows.append(dict(frame=f,trunk_forward_pitch_degrees=math.degrees(math.atan2(-v.y,v.z))))
def excursion(qs):
 return max(min(math.degrees(a.rotation_difference(b).angle),360-math.degrees(a.rotation_difference(b).angle)) for a in qs for b in qs)
r=dict(sha256=m['sha256'],source_sha256=m['source_sha256'],samples=len(d['rows']),maximum_matrix_error=error,protected_local_maximum_error=local_error,protected_local_bones=sorted(protected),protected_leg_world_bones=leg_names,allowed_local_edits=sorted(allowed),shield_rotation_excursion_before_deg=excursion(shield_before),shield_rotation_excursion_after_deg=excursion(shield_after),trunk_pitch_range_deg=[min(r['trunk_forward_pitch_degrees'] for r in rows),max(r['trunk_forward_pitch_degrees'] for r in rows)],rows=rows,scope='Exact saved R91 local transforms on every non-allowed bone, including the author-liked sword swing; exact pelvis/leg world matrices. Shield orientation measured on forearm attachment; numerical excursion is not pose-quality certification.')
(HERE/'source_motion_checks.json').write_text(json.dumps(r,indent=2)+'\n')
assert error<3e-5 and local_error<3e-5,r
assert r['shield_rotation_excursion_after_deg']<r['shield_rotation_excursion_before_deg']*.3
print('## R92 protected motion errors',error,local_error,'shield excursion before/after',r['shield_rotation_excursion_before_deg'],r['shield_rotation_excursion_after_deg'],flush=True)
