import sys,json,math
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE));import head_common as h
contract=json.loads((HERE/'edit_contract.json').read_text());assert h.base.sha(h.SOURCE)==contract['source_sha256']
rig=h.pose_source();before=h.measure(rig);ctx=h.carry.b1.Ctx();ref,first,last=ctx.retarget('UAL1','Idle_Loop');h.carry.b1.ac.play(rig,ref);bpy.context.scene.frame_set(first);reference=h.measure(rig)
ref_meta={'source':str(h.base.ART/'shared_humanoid/assets/UAL1_Standard.glb'),'sha256':h.base.sha(h.base.ART/'shared_humanoid/assets/UAL1_Standard.glb'),'author':'Quaternius','license':'CC0','clip':'Idle_Loop','retargeted_alignment':reference,'use':'Independent head/chest alignment reference; neutral level gaze is the requested static edit, not a new whole-body motion.'}
rig=h.pose_source();original=h.base.action_digest();basis={p.name:p.matrix_basis.copy() for p in rig.pose.bones};rig.animation_data.action=None
ctx=h.carry.b1.Ctx();tf=h.carry.b2.torso_frame(ctx);forward=-tf['dep'];forward.z=0;forward.normalize();up=Vector((0,0,1));lat=up.cross(forward).normalized();frame=Matrix((lat,-forward,up)).transposed();assert abs(frame.determinant()-1)<1e-5
p=h.carry.br.Pose(rig).fk({pb.name:pb.matrix_basis.copy() for pb in rig.pose.bones})
# Bone-local rotations retain joint locations/scales; both joints share the
# correction so the head does not just twist around an old bent neck.
for n in ['neck_01','Head']:
    target=frame@rig.data.bones[n].matrix_local.to_3x3().normalized()
    p.set(n,Matrix.Translation(p.head(n))@target.to_4x4())
for n,m in p.basis(['neck_01','Head']).items():rig.pose.bones[n].matrix_basis=m
bpy.context.view_layer.update();after=h.measure(rig)
assert abs(after['head_to_chest_yaw_deg'])<.01 and abs(after['gaze_pitch_deg'])<.01,after
assert all(max(abs(pb.matrix_basis[i][j]-basis[pb.name][i][j]) for i in range(4) for j in range(4))<2e-6 for pb in rig.pose.bones if pb.name not in ['neck_01','Head'])
new=bpy.data.actions[h.SOURCE_ACTION].copy();new.name=h.ACTION;new.use_fake_user=True;keys={}
for n in ['neck_01','Head']:
    for j,v in enumerate(rig.pose.bones[n].rotation_quaternion):keys[(f'pose.bones["{n}"].rotation_quaternion',j)]=[1,float(v),2,float(v)]
h.carry.b1.ac.replace_keys(new,keys);library=HERE/'head_action.blend';bpy.data.libraries.write(str(library),{new},fake_user=True)
# Fresh reopen keeps all reference rigs and render dressing outside the source.
rig=h.pose_source();assert h.base.action_digest()==original
with bpy.data.libraries.load(str(library),link=False) as (src,dst):dst.actions=[h.ACTION]
action=dst.actions[0];action.use_fake_user=True;h.carry.b1.ac.play(rig,action);bpy.context.scene.frame_set(1)
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(h.CANDIDATE),compress=True)
manifest={'source':str(h.SOURCE),'source_sha256':h.base.sha(h.SOURCE),'candidate':str(h.CANDIDATE),'candidate_sha256':h.base.sha(h.CANDIDATE),'source_action':h.SOURCE_ACTION,'action':h.ACTION,'changed_bones':['neck_01','Head'],'before':before,'after':after,'reference':ref_meta,'scope':'Static neck/head rotations only; all torso/arm/finger/leg pose, geometry and original actions preserved. No animation loop, sprites or install.','status':'pending author static review'}
(HERE/'manifest.json').write_text(json.dumps(manifest,indent=2));print('## corrected head/chest alignment',json.dumps({'before':before,'after':after}),flush=True)
