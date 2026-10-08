"""Reopen source/candidate; measure the actual native step, yaw, foot skin and scope."""
import bpy,hashlib,json,math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_body_drive_r7'
r=json.loads((OUT/'manifest.json').read_text());source=ROOT/r['source_body_r6'];candidate=OUT/r['candidate']
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(source)==r['source_body_r6_sha256'] and sha(candidate)==r['candidate_sha256']
allowed={'pelvis','spine_01','spine_02','spine_03'}|{prefix+s for prefix in ('thigh_','calf_','foot_','ball_','ball_leaf_') for s in ('r','l')}
times=[25+i*.25 for i in range(4*(r['frames'][1]-25)+1)]
def load(p):
 bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False)
 bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
 for o in bpy.context.scene.objects:
  if o.type=='MESH':o.hide_viewport=o.name!='Varangian_Armour_BG'
 return bpy.data.objects['Shared_Humanoid_CC0_Rig']
def verts():
 o=bpy.data.objects['Varangian_Armour_BG'];assert not o.hide_render
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();v=[e.matrix_world@x.co for x in m.vertices];e.to_mesh_clear();assert len(v)>1000
 return v
def pose(rig,t,skin=False):
 bpy.context.scene.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update();w=rig.matrix_world
 h={b.name:w@b.head for b in rig.pose.bones};l=h['upperarm_l']-h['upperarm_r']
 return {'basis':{b.name:b.matrix_basis.copy() for b in rig.pose.bones},'positions':h,'shoulder_yaw_deg':math.degrees(math.atan2(l.y,l.x)),
         'lengths':{s:[(h['calf_'+s]-h['thigh_'+s]).length,(h['foot_'+s]-h['calf_'+s]).length] for s in ('r','l')},'skin':verts() if skin else None}
rig=load(source);old={t:pose(rig,t,t==25) for t in times}
rest={b.name:(b.parent.name if b.parent else None,tuple(x for row in b.matrix_local for x in row)) for b in rig.data.bones}
guard=old[25];v=guard['skin'];sole={}
for side in ('r','l'):
 a=guard['positions']['foot_'+side];other=guard['positions']['foot_'+('l' if side=='r' else 'r')]
 ids=[i for i,p in enumerate(v) if Vector((p.x-a.x,p.y-a.y,0)).length<Vector((p.x-other.x,p.y-other.y,0)).length]
 assert ids
 low=min(v[i].z for i in ids);sole[side]=[i for i in ids if v[i].z<low+.008]
rig=load(candidate)
assert rest=={b.name:(b.parent.name if b.parent else None,tuple(x for row in b.matrix_local for x in row)) for b in rig.data.bones},'Native rest rig changed'
rows=[];basis_error=0.;length_error=0.;left_slide=0.;sole_error={'l':0.,'r':0.}
for t in times:
 integer=t%1==0;new=pose(rig,t,integer)
 basis_error=max(basis_error,max(abs(x-y) for n,m in old[t]['basis'].items() if n not in allowed for aa,bb in zip(m,new['basis'][n]) for x,y in zip(aa,bb)))
 length_error=max(length_error,max(abs(a-b) for side in ('r','l') for a,b in zip(old[t]['lengths'][side],new['lengths'][side])))
 left_slide=max(left_slide,(new['positions']['foot_l']-guard['positions']['foot_l']).length)
 delta=new['positions']['foot_r']-guard['positions']['foot_r']
 if integer:
  for side in ('r','l'):
   if side=='r' and 37<t<45.2 or side=='r' and 49<t<60.5:continue
   sole_error[side]=max(sole_error[side],max(abs(new['skin'][i].z-v[i].z) for i in sole[side]))
 rows.append({'frame':t,'shoulder_yaw_deg':new['shoulder_yaw_deg'],'right_ankle_forward_m':-delta.y,'right_ankle_lift_m':delta.z,'pelvis_world':list(new['positions']['pelvis']),'right_ankle_world':list(new['positions']['foot_r'])})
def measurements(rs):
 cut=[x for x in rs if r['delivery_frames'][0]<=x['frame']<=r['delivery_frames'][1]]
 return {'right_ankle_forward_m':max(x['right_ankle_forward_m'] for x in rs),'right_ankle_lift_m':max(x['right_ankle_lift_m'] for x in rs),'delivery_shoulder_yaw_span_deg':max(x['shoulder_yaw_deg'] for x in cut)-min(x['shoulder_yaw_deg'] for x in cut)}
baseline=[]
for t,x in old.items():
 d=x['positions']['foot_r']-guard['positions']['foot_r'];baseline.append({'frame':t,'right_ankle_forward_m':-d.y,'right_ankle_lift_m':d.z,'shoulder_yaw_deg':x['shoulder_yaw_deg']})
source_metrics=measurements(baseline);candidate_metrics=measurements(rows)
report={'source_sha256':sha(source),'candidate_sha256':sha(candidate),'source':source_metrics,'candidate':candidate_metrics,'sample_count':len(rows),'allowed_bones':sorted(allowed),'protected_basis_max_error':basis_error,'native_leg_length_max_error_m':length_error,'left_ankle_max_guard_displacement_m':left_slide,'planted_sampled_sole_z_difference_m':sole_error,'sole_vertex_sample_counts':{s:len(ids) for s,ids in sole.items()},'rows':rows,'limits':'Actual sampled native pose and selected original boot sole vertices; not continuous collisions, clinical ROM, physical force, or author acceptance.'}
(OUT/'drive_checks.json').write_text(json.dumps(report,indent=2));print('DRIVE_CHECKS',json.dumps({k:v for k,v in report.items() if k!='rows'}),flush=True)
assert basis_error<1e-5 and length_error<1e-4 and left_slide<.001
assert max(sole_error.values())<.015, 'Planted boot sole changed height'
assert candidate_metrics['right_ankle_forward_m']>source_metrics['right_ankle_forward_m']+.15
assert candidate_metrics['delivery_shoulder_yaw_span_deg']>source_metrics['delivery_shoulder_yaw_span_deg']+25
