"""Small actual LEFT elbow swivel; exact original hands/body/props protected."""
import json,math,sys
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;R35=H.parent/'dig_left_hinge_r35';R34=H.parent/'dig_reset_r34'
sys.path[:0]=[str(R35),str(R34/'reference'),str(H.parent/'dig_arm_push_r26')]
from guard_left_bind_hinge import LeftBindHingeGuard,historical as g
import inspect_initial as inspection
import validate_cycle as c
OUT=H/'out';OUT.mkdir(exist_ok=True)
native=R35/'out/DIAGNOSTIC_TRUE_REST_LEFT.blend'
expected=json.loads((R35.parent.parent/'review/dig_left_hinge_r35/manifest.json').read_bytes())['source_sha256']
assert g._sha(native)==expected
bpy.ops.wm.open_mainfile(filepath=str(g.SOURCE))
rig=bpy.data.objects[g.RIG_NAME];K=json.loads(g.KEY.read_bytes());guard=LeftBindHingeGuard(rig,K)
oldcase=json.loads((R34/'case.json').read_bytes());sourceContain=inspection.source_forearm_clearance(oldcase)
def crossed(a,b):
 return {tuple(a['faces'][i]) for i,j in a['tree'].overlap(b['tree']) if c.triangle_pair_kind([a['verts'][k] for k in a['faces'][i]],[b['verts'][k] for k in b['faces'][j]])=='crossing'}
sourceSkin=crossed(c.evaluated_triangles(['Male_Peasant_Arms'],rig,'l',distal=True),c.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig))
rest={n:(rig.matrix_world@rig.data.bones[n].matrix_local).copy() for n in ('upperarm_l','lowerarm_l','hand_l')}
Sr,Er,Pr=[M.translation for M in rest.values()];ur=(Er-Sr).normalized();ar=(Pr-Er).normalized();hr=(Sr-Er).cross(Pr-Er).normalized()
Fr=Matrix((ur,hr,ur.cross(hr))).transposed();La=(Er-Sr).length;Lb=(Pr-Er).length
bpy.ops.wm.open_mainfile(filepath=str(native));rig=bpy.data.objects[g.RIG_NAME];pb=rig.pose.bones;W=rig.matrix_world.copy()
BASE={n:p.matrix_basis.copy() for n,p in pb.items()};WORLD={n:(W@p.matrix).copy() for n,p in pb.items()}
PROPS={o.name:o.matrix_world.copy() for o in bpy.data.objects if o.type!='ARMATURE'};assets=c.capture_assets()
S,E0,Mh=WORLD['upperarm_l'].translation.copy(),WORLD['lowerarm_l'].translation.copy(),WORLD['hand_l'].copy()
axis=(Mh.translation-S).normalized();d=(Mh.translation-S).length
x=(La*La-Lb*Lb+d*d)/(2*d);C=S+axis*x;radius=math.sqrt(La*La-x*x)
v=(E0-C).normalized();w=axis.cross(v).normalized();left=Matrix(guard.measure(rig)['moving_torso_frame_columns_left_back_up']).col[0].to_3d()
sign=1 if w.dot(left)>0 else -1
def reset():
 for n,M in BASE.items():pb[n].matrix_basis=M
 bpy.context.view_layer.update()
def apply(E):
 u=(E-S).normalized();a=(Mh.translation-E).normalized();hinge=(S-E).cross(Mh.translation-E).normalized()
 D=Matrix((u,hinge,u.cross(hinge))).transposed()@Fr.inverted()
 delta=math.atan2(hinge.dot((D@ar).cross(a)),(D@ar).dot(a));B=Matrix.Rotation(delta,3,hinge)
 upper=D@rest['upperarm_l'].to_3x3();lower0=B@D@rest['lowerarm_l'].to_3x3();hand0=B@D@rest['hand_l'].to_3x3()
 q=(Mh.to_3x3()@hand0.inverted()).to_quaternion().normalized()
 twist=(2*math.atan2(Vector((q.x,q.y,q.z)).dot(a),q.w)+math.pi)%(2*math.pi)-math.pi
 lower=Matrix.Rotation(twist*.5,3,a)@lower0
 for n,R,T in (('upperarm_l',upper,S),('lowerarm_l',lower,E)):
  M=R.to_4x4();M.translation=T;pb[n].matrix=W.inverted()@M;bpy.context.view_layer.update()
 pb['hand_l'].matrix=W.inverted()@Mh;bpy.context.view_layer.update()
rows=[];options=[]
for degrees in (6,9,12,15,18):
 reset();angle=math.radians(degrees*sign);E=C+radius*(v*math.cos(angle)+w*math.sin(angle))
 apply(E);audit=guard.audit(rig)
 row={'swivel_deg':degrees*sign,'elbow_world':list(E),'elbow_delta_m':list(E-E0),'outward_m':(E-E0).dot(left),'physical_guard':audit}
 if not audit['passed']:rows.append(row);continue
 assert max(c.matrix_error(W@pb[n].matrix,M)[2] for n,M in WORLD.items() if n not in ('upperarm_l','lowerarm_l'))<2e-5
 assert max(c.matrix_error(pb[n].matrix_basis,M)[2] for n,M in BASE.items() if n not in ('upperarm_l','lowerarm_l','hand_l'))<2e-5
 assert all(c.matrix_error(bpy.data.objects[n].matrix_world,M)[2]<2e-5 for n,M in PROPS.items())
 assert c.capture_assets()==assets
 coat=c.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig);shield=c.evaluated_triangles(['Byzantine_Left_Forearm_Shield'],rig)
 skin=c.evaluated_triangles(['Male_Peasant_Arms'],rig,'l',distal=True);arm=c.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_L'],rig,'l',distal=True)
 row['new_skin_faces']=[list(f) for f in sorted(crossed(skin,coat)-sourceSkin)]
 row['coat']=c.overlap_report(arm,coat)['narrow_phase'];row['shield']=c.overlap_report(arm,shield)['narrow_phase'];row['containment']=inspection.candidate_forearm_clearance(oldcase,sourceContain)
 row['geometry_pass']=not row['new_skin_faces'] and row['containment']['passed'] and not any(row['shield'][k] for k in ('crossing','coplanar_overlap','touching','degenerate'))
 row['basis']={n:[list(r) for r in pb[n].matrix_basis] for n in ('upperarm_l','lowerarm_l','hand_l')}
 rows.append(row)
 if row['outward_m']>=.005 and row['containment']['passed'] and row['shield']['crossing']==0:options.append(row)
assert options,'No small safe outward correction; preserve exact stance'
# Favor clear geometry, then no-regression contact count; avoid excessive swivel.
selected=min(options,key=lambda r:(not r['geometry_pass'],len(r['new_skin_faces']),abs(r['outward_m']-.012)))
reset()
for n,M in selected['basis'].items():pb[n].matrix_basis=Matrix(M)
bpy.context.view_layer.update();assert guard.audit(rig)['passed']
scene=OUT/'initial_elbow_outward.blend';assert not scene.exists();bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(scene),compress=True)
report={'scope':'Small LEFT elbow direction correction only; exact source full hand/shoulder/body/head/right arm/feet/shovel/shield/fingers/assets protected. Source-only native hinge and identical physical caps. No motion or author acceptance.',
 'source':g._receipt(native),'source_guard':g._receipt(R35/'guard_left_bind_hinge.py'),'script':g._receipt(Path(__file__)),
 'case':g._receipt(H/'case.json'),'elbow_before':list(E0),'selected':selected,'rows':rows,'scene':g._receipt(scene),'author_approved':False,'installed':False}
target=OUT/'initial_elbow_outward.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print('R36_OUTWARD',json.dumps({'scene':g._receipt(scene),'outward_m':selected['outward_m'],'delta_m':selected['elbow_delta_m'],'geometry_pass':selected['geometry_pass'],'new_skin_faces':len(selected['new_skin_faces']),'coat':selected['coat']}),flush=True)
