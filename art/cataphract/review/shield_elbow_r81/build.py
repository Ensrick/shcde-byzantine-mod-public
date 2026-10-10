"""Separate static whole-chain correction. Source anatomy calibrates the hinge."""
from pathlib import Path
import bpy,sys,json,hashlib,math,numpy as np
from mathutils import Vector,Matrix
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';W.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/cataphract/candidates/right_arm_guard_r1')]
import gear_kit as gk,common as c,guard
ref=json.loads((H/'baseline_and_reference.json').read_text(encoding='utf-8'));p=Path(ref['source_scene']);assert c.sha(p)==ref['source_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];pb=rig.pose.bones;names=['upperarm_l','lowerarm_l','hand_l']
mesh_hashes={o.name:c.mesh_hash(o) for o in scene.objects if o.type=='MESH'}
materials={m.name:c.material_hash(m) for m in bpy.data.materials}
rest={b.name:c.matrix(b.matrix_local) for b in rig.data.bones}
bases={b.name:b.matrix_basis.copy() for b in pb}
oldlower=rig.matrix_world@pb['lowerarm_l'].matrix
carrier=bpy.data.objects['Cataphract_Shield'];oldcarrier=carrier.matrix_world.copy()
oldhand=pb['hand_l'].matrix.copy();oldhandbasis=pb['hand_l'].matrix_basis.copy()
def joint_points():return [rig.matrix_world@pb[n].head for n in names]
def frame(x,y):
 y=y.normalized();x=(x-y*x.dot(y)).normalized();return Matrix((x,y,x.cross(y))).transposed()
href=Vector(ref['reference']['hinge_upper_local']);lref=Vector(ref['reference']['hinge_lower_local'])
def joint_report():
 s,e,w=joint_points();u=(e-s).normalized();f=(w-e).normalized();n=u.cross(f).normalized()
 expected=(rig.matrix_world@pb['upperarm_l'].matrix).to_3x3()@href
 return {'flex_deg':math.degrees(u.angle(f)),'source_hinge_alignment':n.dot(expected.normalized()),'upper_length_m':(e-s).length,'lower_length_m':(w-e).length,'points':dict(zip(names,[list(x) for x in [s,e,w]]))}
baseline=joint_report();baseline['requested_rest_guard_pass']=35<=baseline['flex_deg']<=95 and baseline['source_hinge_alignment']>.995
assert not baseline['requested_rest_guard_pass'],'Expected source to reproduce rejected near-locked/wrong-hinge pose'
s,e0,w0=joint_points();l1=(e0-s).length;l2=(w0-e0).length
w=Vector((.35,-.57,1.72));a=w-s;d=a.length;a.normalize();assert abs(l1-l2)<d<l1+l2
q=(l1*l1-l2*l2+d*d)/(2*d);h=math.sqrt(l1*l1-q*q)
pole=Vector((0,1,-.3));pole=(pole-a*pole.dot(a)).normalized();e=s+a*q+pole*h
u=(e-s).normalized();f=(w-e).normalized();n=u.cross(f).normalized()
qu=frame(n,u)@frame(href,Vector((0,1,0))).transposed()
ql=frame(n,f)@frame(lref,Vector((0,1,0))).transposed()
# Preserve a neutral wrist and place the palm inward by forearm axial roll.
palm_local=Vector((.9887530207633972,0,.14955762028694153))
oldlo_rot=oldlower.to_3x3();oldha_rot=(rig.matrix_world@oldhand).to_3x3()
palm_lo=oldlo_rot.inverted()@oldha_rot@palm_local
current=ql@palm_lo;current=(current-f*current.dot(f)).normalized()
target=Vector((-1,0,0));target=(target-f*target.dot(f)).normalized()
twist=math.atan2(f.dot(current.cross(target)),current.dot(target));assert abs(math.degrees(twist))<=80,'Refuse excessive forearm roll'
ql=Matrix.Rotation(twist,3,f)@ql
# This is a static review: remove candidate animation assignment, not source action data.
original_action=rig.animation_data.action.name if rig.animation_data and rig.animation_data.action else None
rig.animation_data_clear()
for name,rotation,pos in [('upperarm_l',qu,s),('lowerarm_l',ql,e)]:
 pb[name].matrix=rig.matrix_world.inverted()@(Matrix.Translation(pos)@rotation.to_4x4());bpy.context.view_layer.update()
pb['hand_l'].matrix_basis=oldhandbasis;bpy.context.view_layer.update()
candidate=joint_report();assert 35<=candidate['flex_deg']<=95 and candidate['source_hinge_alignment']>.995,candidate
assert max(abs(candidate['upper_length_m']-l1),abs(candidate['lower_length_m']-l2))<2e-6
assert (joint_points()[2]-w).length<2e-5
assert all((pb[n].location-bases[n].to_translation()).length<2e-6 for n in names),'Joint translation changed'
assert all(max(abs(v-1) for v in pb[n].scale)<2e-6 for n in names),'Limb stretch'
assert all(max(abs(pb[n].matrix_basis[i][j]-m[i][j]) for i in range(4) for j in range(4))<2e-6 for n,m in bases.items() if n not in ['upperarm_l','lowerarm_l'])
assert all(c.matrix(rig.data.bones[n].matrix_local)==m for n,m in rest.items())
assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in mesh_hashes.items())
assert all(c.material_hash(bpy.data.materials[n])==v for n,v in materials.items())
newlower=rig.matrix_world@pb['lowerarm_l'].matrix
carrier.animation_data_clear();carrier.matrix_world=newlower@oldlower.inverted()@oldcarrier;bpy.context.view_layer.update()
# Positive original glove shape in the moving hand frame, not just bind hashes.
handobj=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']
ids=[v.index for v in handobj.data.vertices if sum(g.weight for g in v.groups if handobj.vertex_groups[g.group].name=='hand_l')>.999]
assert len(ids)>40
tree,planes,count=guard.envelope(rig)
ss,ee,ww=joint_points();distances=[guard.distance(ee.lerp(ww,i/20),tree,planes)-.045 for i in range(21)]
assert min(distances)>.003,('Forearm capsule crosses torso envelope',min(distances))
# Actual native negative: reversed upper-arm anatomical roll must fail, then rollback.
good=pb['upperarm_l'].matrix_basis.copy();goodlower=pb['lowerarm_l'].matrix_basis.copy();original=pb['upperarm_l'].matrix.copy();goodlowerworld=pb['lowerarm_l'].matrix.copy()
turn=Matrix.Translation(ss)@Matrix.Rotation(math.pi,4,u)@Matrix.Translation(-ss)
pb['upperarm_l'].matrix=rig.matrix_world.inverted()@turn@rig.matrix_world@original;bpy.context.view_layer.update()
pb['lowerarm_l'].matrix=goodlowerworld;bpy.context.view_layer.update()
negative=joint_report();assert negative['source_hinge_alignment']<0,'Reversed-hinge negative did not fail'
pb['upperarm_l'].matrix_basis=good;pb['lowerarm_l'].matrix_basis=goodlower;bpy.context.view_layer.update()
assert joint_report()['source_hinge_alignment']>.995
for item in json.loads((R/'art/cataphract/review/shared_shield_drop_r72/scene_receipt.json').read_text())['variants']:
 for name in item['all_objects']:
  ob=bpy.data.objects[name];on=item['key']=='sentinel_round/flower_border';ob.hide_render=not on;ob.hide_set(not on)
bpy.data.objects['Cataphract_R70_Arrow_Horse_Front_Flank'].hide_render=True
# Retain source orphan shader datablocks on save as well as visible materials.
# Fake users affect storage lifetime only; shader values stay unchanged.
for material in bpy.data.materials:material.use_fake_user=True
for action in bpy.data.actions:action.use_fake_user=True
dest=W/'Cataphract_Shield_Elbow_R81_Static.blend';bpy.ops.wm.save_as_mainfile(filepath=str(dest))
out={'status':'PROPOSED static shield-arm correction; visual review pending','source':str(p),'source_sha256':ref['source_sha256'],'scene':str(dest.relative_to(R)),'scene_sha256':c.sha(dest),'baseline':baseline,'candidate':candidate,'forearm_roll_deg':math.degrees(twist),'hand_basis_unchanged':True,'original_finger_bases_unchanged':True,'meshes_weights_uv_materials_and_rest_unchanged':True,'protected_meshes':len(mesh_hashes),'protected_materials':len(materials),'rigid_hand_vertices':len(ids),'forearm_capsule_min_clearance_m':min(distances),'chest_reference_vertices':count,'reversed_upper_roll_negative':negative,'candidate_upper_basis':c.matrix(pb['upperarm_l'].matrix_basis),'candidate_lower_basis':c.matrix(pb['lowerarm_l'].matrix_basis),'candidate_hand_basis':c.matrix(pb['hand_l'].matrix_basis),'candidate_shield_world':c.matrix(carrier.matrix_world),'source_rig_action_retained_as_data':original_action,'limits':'Single static pose. Forearm capsule is a conservative torso proxy, not full equipped surface coverage. Rest-specific flex guard is not a clinical ROM claim. Source handle offset retained; no independent shield geometry/position fit. Source actions unchanged; rig/carrier assignment removed only in static candidate.'}
(H/'scene_receipt.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
print('## R81 saved',candidate,'forearm roll',out['forearm_roll_deg'],'capsule gap',min(distances),flush=True)
