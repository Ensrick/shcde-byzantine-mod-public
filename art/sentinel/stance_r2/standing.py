import sys,json,math
from pathlib import Path
import bpy
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'hoplite_body_candidate'),str(HERE.parent/'stance_r1')]
import common as c,review as r,carry
import grip_enclosure as ge
r.HERE=HERE
(HERE/'out').mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(c.CANDIDATE))
cfg,cam=r.setup();posing=r.unit.Posing();ctx=carry.b1.Ctx();rig=ctx.rig
ref,first,last=ctx.retarget('UAL1','Idle_Loop');carry.b1.ac.play(rig,ref);bpy.context.scene.frame_set(first)
t=carry.b2.torso_frame(ctx);src_frame=Matrix((t['lat'],t['dep'],t['axis'])).transposed();delta=src_frame.inverted()
CHAIN=['clavicle_l','upperarm_l','lowerarm_l','hand_l','clavicle_r','upperarm_r','lowerarm_r','hand_r']
reference={n:rig.pose.bones[n].matrix.to_3x3().copy() for n in CHAIN}
posing.pose('rest',12,False);base={p.name:p.matrix_basis.copy() for p in rig.pose.bones};fingers={n:rig.pose.bones[n].rotation_quaternion.copy() for n in carry.b1.FINGERS};ctx.detach()
for n,m in base.items():rig.pose.bones[n].matrix_basis=m
bpy.context.view_layer.update();dest=carry.b2.torso_frame(ctx);dest_frame=Matrix((dest['lat'],dest['dep'],dest['axis'])).transposed();delta=dest_frame@src_frame.inverted();p=carry.br.Pose(rig).fk({pb.name:pb.matrix_basis.copy() for pb in rig.pose.bones})
for n in CHAIN:p.set(n,Matrix.Translation(p.head(n))@(delta@reference[n]).to_4x4())
# Source-derived upper arm roll is retained; flex the left elbow toward the front.
upper=p.axis('upperarm_l',1);lower=p.axis('lowerarm_l',1);flex=math.degrees(upper.angle(lower));hinge=upper.cross(lower).normalized()
# Choose the donor bend branch that flexes toward the unit's front (-Y).
trial=Quaternion(hinge,math.radians(80-flex))@lower
if trial.dot(-dest['dep'])<lower.dot(-dest['dep']):hinge=-hinge
p.rotate('lowerarm_l',Quaternion(hinge,math.radians(80-flex)))
# Small source-relative shoulder abduction to keep the free hand outside the
# fixed hip quiver. Review the whole arm in addition to checking contacts.
fit=json.loads((HERE/'fit_parameters.json').read_text()) if (HERE/'fit_parameters.json').exists() else {'right_outward_deg':12,'right_forward_deg':0}
right_out=-dest['lat'];right_axis=-dest['dep'];right_tilt=math.radians(fit['right_outward_deg'])
if (Quaternion(right_axis,right_tilt)@p.axis('upperarm_r',1)).dot(right_out)<p.axis('upperarm_r',1).dot(right_out):right_tilt=-right_tilt
p.rotate('upperarm_r',Quaternion(right_axis,right_tilt))
forward_tilt=math.radians(abs(fit['right_forward_deg']));right_dir=p.axis('upperarm_r',1)
if (Quaternion(right_out,forward_tilt)@right_dir).dot(-dest['dep'])<right_dir.dot(-dest['dep']):forward_tilt=-forward_tilt
if fit['right_forward_deg']<0:forward_tilt=-forward_tilt
p.rotate('upperarm_r',Quaternion(right_out,forward_tilt))
for n,m in p.basis().items():rig.pose.bones[n].matrix_basis=m
for n,q in fingers.items():rig.pose.bones[n].rotation_quaternion=q
bpy.context.view_layer.update()
# Calibrate wrist direction from actual wrist/MCP landmarks, not the old socket's
# rest-relative quaternion. Carry hand and fingers together with the forearm roll.
anatomy={}
for side in 'lr':
    rest=ge.hand_rest_frame(rig,side);lo_rest=rig.data.bones['lowerarm_'+side].matrix_local.to_3x3().normalized();ha_rest=rig.data.bones['hand_'+side].matrix_local.to_3x3().normalized()
    calibration=rest['forward'].rotation_difference(lo_rest.col[1]);straight=calibration.to_matrix()@ha_rest
    p.set('hand_'+side,Matrix.Translation(p.head('hand_'+side))@(p.m['lowerarm_'+side].to_3x3()@lo_rest.inverted()@straight).to_4x4())
    for n,m in p.basis().items():rig.pose.bones[n].matrix_basis=m
    for n,q in fingers.items():rig.pose.bones[n].rotation_quaternion=q
    bpy.context.view_layer.update()
    frame=ge.hand_world_frame(rig,side);axis=(rig.matrix_world.to_3x3()@p.axis('lowerarm_'+side,1)).normalized()
    current=-frame['row'] if side=='l' else -frame['palm'];wanted=Vector((0,0,1)) if side=='l' else (rig.matrix_world.to_3x3()@(-dest['lat'])).normalized()
    a=(current-axis*current.dot(axis)).normalized();b=(wanted-axis*wanted.dot(axis)).normalized();roll=math.atan2(axis.dot(a.cross(b)),a.dot(b))
    p.rotate('lowerarm_'+side,Quaternion(p.axis('lowerarm_'+side,1),roll))
    for n,m in p.basis().items():rig.pose.bones[n].matrix_basis=m
    for n,q in fingers.items():rig.pose.bones[n].rotation_quaternion=q
    bpy.context.view_layer.update();frame=ge.hand_world_frame(rig,side)
    anatomy[side]={'rest_forward_to_forearm_deg':math.degrees(calibration.angle),'forearm_roll_deg':math.degrees(roll),'hand_forward_forearm_dot':frame['forward'].dot(axis),'facing_dot':(-frame['row'] if side=='l' else -frame['palm']).dot(wanted)}
r.team(cfg,(.68,.055,.04));posing.show(r.unit.LOW)
report={'source_frame':first,'source_elbow_flex_deg':flex,'anatomy':anatomy,'source_reference':json.loads((HERE/'probe.json').read_text())['reference'],'joint_positions':{s:{n:list(rig.pose.bones[n+'_'+s].head) for n in ['upperarm','lowerarm','hand']} for s in 'lr'},'hand_frames':{s:{k:list(v) for k,v in ge.hand_world_frame(rig,s).items() if k not in ['knuckles']} for s in 'lr'},'hand_rest_frames':{s:{k:list(v) for k,v in ge.hand_rest_frame(rig,s).items() if k not in ['knuckles']} for s in 'lr'},'rig_world':list(map(list,rig.matrix_world))}
def views(label,bare=False):
    if bare:
        for o in bpy.data.objects:
            if o.type=='MESH' and o.name.startswith('Sentinel_'):o.hide_render=True
    cam.data.ortho_scale=2.12 if not bare else 1.15;target=Vector((0,0,.95 if not bare else 1.05));cam.location=(0,-8,3.9 if not bare else 1.3);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();bpy.context.scene.render.resolution_x=480 if not bare else 640;bpy.context.scene.render.resolution_y=560 if not bare else 640
    for suffix,a in [('front',0),('side',90),('threequarter',45),('back',180)]:r.render(label+'_'+suffix,a)
views('normal_standing');views('normal_standing_bare',True)
report['right_shoulder_adjustment']=fit
report['basis']={n:list(map(list,rig.pose.bones[n].matrix_basis)) for n in CHAIN}
report['protected_lower_body']={n:list(map(list,m)) for n,m in base.items() if n not in CHAIN}
(HERE/'standing.json').write_text(json.dumps(report,indent=2));print('## normal standing study',json.dumps({k:v for k,v in report.items() if k not in ['basis','protected_lower_body']}),flush=True)
