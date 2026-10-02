import sys,json,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import source_common as c
import bpy
from mathutils import Quaternion,Vector,Matrix
import grip_enclosure as ge
data=json.loads((c.HERE/'reference.json').read_text());assert (c.HERE/'selection.json').exists()
bpy.ops.wm.open_mainfile(filepath=str(c.CLEAN));rig=bpy.data.objects[c.h.base.RIG];ctx=c.h.carry.b1.Ctx();ctx.finger_pose={n:Quaternion(q) for n,q in data['fingers'].items()}
pose={n:(Quaternion(v['q']),Vector(v['loc'])) for n,v in data['neutral'].items()}
for n in ['clavicle_l','upperarm_l','lowerarm_l','hand_l','clavicle_r','upperarm_r','lowerarm_r','hand_r']:
    v=data['raw'][0][n];pose[n]=(Quaternion(v['q']),Vector(v['loc']))
c.h.carry.b1.apply_pose(ctx,pose)
# Translate the whole root only to the review floor. No pelvis/knee/leg solve.
offset=c.h.carry.b1.CONTACT_Z-min(c.h.carry.b1.sole_min(ctx,s) for s in 'lr')
root=rig.pose.bones['root'];world_delta=rig.matrix_world.to_3x3().inverted()@Vector((0,0,offset));base=c.h.carry.b1.parent_frame(rig,'root').to_3x3();root.location+=base.inverted()@world_delta
bpy.context.view_layer.update()
# Baked left-hand rest is reversed relative to the source. Correct only wrist
# orientation; shoulders, elbows, pelvis and knees remain source rotations.
donor=ctx.donor('UAL1');c.h.carry.b1.ac.play(donor,bpy.data.actions['Idle_Loop']);bpy.context.scene.frame_set(data['first'])
def axes(frame):
    forward=frame['forward'].normalized();row=(frame['row']-forward*frame['row'].dot(forward)).normalized();up=row.cross(forward).normalized();return Matrix((row,forward,up)).transposed()
for side in 'lr':
    src=ge.hand_world_frame(donor,side);sp=donor.matrix_world.to_3x3().inverted()@axes(src)
    target_rest=axes(ge.hand_rest_frame(rig,side));bone_rest=rig.data.bones['hand_'+side].matrix_local.to_3x3()
    delta=rig.pose.bones['lowerarm_'+side].matrix.to_3x3()@donor.pose.bones['lowerarm_'+side].matrix.to_3x3().inverted()
    desired=delta@sp@target_rest.inverted()@bone_rest
    p=c.h.carry.br.Pose(rig).fk({pb.name:pb.matrix_basis.copy() for pb in rig.pose.bones});p.set('hand_'+side,Matrix.Translation(p.head('hand_'+side))@desired.to_4x4())
    rig.pose.bones['hand_'+side].matrix_basis=p.basis(['hand_'+side])['hand_'+side]
    bpy.context.view_layer.update()
keys={}
for pb in rig.pose.bones:
    path=f'pose.bones["{pb.name}"]'
    for attr in ['rotation_quaternion','location','scale']:
        for j,v in enumerate(getattr(pb,attr)):keys[(path+'.'+attr,j)]=[1,float(v),2,float(v)]
action=c.h.carry.b1.ac.write_keys(c.ACTION,rig,keys);action.use_fake_user=True
library=c.HERE/'source_action.blend';bpy.data.libraries.write(str(library),{action},fake_user=True)
bpy.ops.wm.open_mainfile(filepath=str(c.CLEAN))
with bpy.data.libraries.load(str(library),link=False) as (src,dst):dst.actions=[c.ACTION]
rig=bpy.data.objects[c.h.base.RIG];c.h.carry.b1.ac.play(rig,dst.actions[0]);bpy.context.scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(c.CANDIDATE),compress=True)
(c.HERE/'manifest.json').write_text(json.dumps({'source':str(c.SOURCE),'source_sha256':c.h.base.sha(c.SOURCE),'clean_source':str(c.CLEAN),'clean_source_sha256':c.h.base.sha(c.CLEAN),'candidate':str(c.CANDIDATE),'candidate_sha256':c.h.base.sha(c.CANDIDATE),'action':c.ACTION,'source_body':'Original Quaternius A_TPose, complete neutral core/spine/head/legs','source_arms':'Original Quaternius Idle_Loop frame 0, complete clavicle/upperarm/lowerarm chains','technical_changes':['whole-root vertical floor translation','hand-only rest-anatomy orientation mapping; original fingers kept'],'root_world_vertical_offset_m':offset,'fit':json.loads((c.HERE/'fit.json').read_text()),'status':'Static stance reset pending author review; no new loop/game timing, sprites or installation'},indent=2));print('## neutral source stance saved',flush=True)
