"""Portable hand siphon, planted rest, and carrier-timed aim on the uniform body."""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

HERE=Path(__file__).resolve().parent
ART=HERE.parent
sys.path.insert(0,str(ART/'tools'))
sys.path.insert(0,str(ART/'hoplite'/'actions'))
sys.path.insert(0,str(ART/'outfits'))
import anim_cookbook as ac
import attachment_sockets as sockets
import b1_common as b1
import b2_common as arm
import gear_kit as gk
from outfit_common import backup,material

RIG=bpy.data.objects['Shared_Humanoid_CC0_Rig']
SCENE=bpy.context.scene
GRIP_FILE=HERE/'grip'/'power_grip_hand_local_b3.json'
GEAR_FILE=ART/'shared_humanoid'/'candidates'/'uniform_scale'/'gear_frames_uniform.json'
ANATOMY=json.loads((ART/'hoplite'/'shared_spearman'/'anatomy_map.json').read_text('utf8'))
GRIP=json.loads(GRIP_FILE.read_text('utf8'))

for name in ('Byzantine_Right_Hand_Spear','Byzantine_Left_Forearm_Shield',
             'Shield_Leather_Forearm_Band','Shield_Band_lower_Rivet','Shield_Band_upper_Rivet'):
    obj=bpy.data.objects[name]
    obj.hide_render=obj.hide_viewport=True
RIG.animation_data_create().action=None
for pb in RIG.pose.bones:
    pb.matrix_basis=Matrix.Identity(4)
for name,q in GRIP['digit_pose']['rotation_wxyz'].items():
    RIG.pose.bones[name].rotation_quaternion=Quaternion(q)
bpy.context.view_layer.update()

brass=material('Sol_Siphon_Brass',(0.67,0.46,0.13,1),0.78,0.34)
bright=material('Sol_Siphon_Bright_Brass',(0.82,0.65,0.25,1),0.79,0.28)
iron=material('Sol_Siphon_Iron',(0.23,0.25,0.27,1),0.65,0.42)
leather=material('Sol_Siphon_Leather',(0.25,0.12,0.055,1),0.02,0.82)


def tube(verts,faces,mids,z0,z1,r0,r1,mid,sides=12,xoff=0.0,yoff=0.0):
    a=len(verts)
    for z,r in ((z0,r0),(z1,r1)):
        for j in range(sides):
            t=2*math.pi*j/sides
            verts.append((xoff+r*math.cos(t),yoff+r*math.sin(t),z))
    faces.append(tuple(a+j for j in reversed(range(sides))));mids.append(mid)
    for j in range(sides):
        k=(j+1)%sides
        faces.append((a+j,a+k,a+sides+k,a+sides+j));mids.append(mid)
    faces.append(tuple(a+sides+j for j in range(sides)));mids.append(mid)


def box(verts,faces,mids,x0,x1,y0,y1,z0,z1,mid):
    a=len(verts)
    verts.extend(((x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1),
                  (x0,y1,z0),(x1,y1,z0),(x1,y1,z1),(x0,y1,z1)))
    for f in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(3,7,6,2),(0,4,7,3),(1,2,6,5)):
        faces.append(tuple(a+i for i in f));mids.append(mid)


v,f,m=[],[],[]
# A rear pressure chamber, narrow two-hand tube, and exaggerated flared nozzle.
tube(v,f,m,-0.40,-0.12,0.095,0.095,0)
tube(v,f,m,-0.42,-0.38,0.106,0.106,1)
tube(v,f,m,-0.14,-0.10,0.106,0.106,1)
tube(v,f,m,-0.10,0.79,0.029,0.029,2)
tube(v,f,m,-0.08,0.12,0.037,0.037,3)
tube(v,f,m,-0.05,0.16,0.033,0.033,3,xoff=0.18,yoff=0.12)
for z0,z1 in ((-0.05,-0.01),(0.12,0.16)):
    box(v,f,m,0.0,0.18,0.10,0.14,z0,z1,2)
    box(v,f,m,-0.02,0.02,0.0,0.12,z0,z1,2)
tube(v,f,m,0.67,0.78,0.043,0.043,0)
tube(v,f,m,0.78,0.98,0.045,0.075,1)
tube(v,f,m,0.975,1.005,0.076,0.076,2)
box(v,f,m,-0.12,0.12,-0.023,0.023,-0.19,-0.145,2)  # pump crossbar
box(v,f,m,-0.025,0.025,-0.082,-0.035,-0.045,0.12,0)  # trigger lever
mesh=bpy.data.meshes.new('Sol_Hand_Siphon_Mesh')
mesh.from_pydata(v,[],f);mesh.update()
siphon=bpy.data.objects.new('Sol_Hand_Siphon',mesh)
SCENE.collection.objects.link(siphon)
for mat in (brass,bright,iron,leather):mesh.materials.append(mat)
for face,mi in zip(mesh.polygons,m):face.material_index=mi

frames={'schema_version':1,'units':'meters','quaternion_order':'wxyz',
        'body_sockets':{
            'right_palm_siphon_grip':dict(GRIP['body_sockets']['right_palm_power_grip'],
                                          description='Local copy of the corrected shaft power grip.')},
        'prop_sockets':{
            'siphon_rear_grip':{'object':siphon.name,'description':'Right power grip on the wrapped rear tube.',
                                 'translation_m':[0,0,0],'rotation_wxyz':[1,0,0,0]},
            'siphon_foregrip':{'object':siphon.name,'description':'Left support grip on the forward wrap.',
                                 'translation_m':[0.18,0.12,0.06],'rotation_wxyz':[1,0,0,0]}}}
frame_file=HERE/'attachment_frames_fire_siphoner.json'
backup(frame_file);frame_file.write_text(json.dumps(frames,indent=2),encoding='utf8')
all_frames=gk.load_frames((GEAR_FILE,GRIP_FILE,frame_file),sockets)
sockets.align_by_names(RIG,siphon,all_frames,ANATOMY,
                       'right_palm_siphon_grip','siphon_rear_grip')
bpy.context.view_layer.update()

ctx=b1.Ctx()
ctx.grip_height=0.0
for name,q in GRIP['digit_pose']['rotation_wxyz'].items():
    ctx.finger_pose[name]=Quaternion(q)
posture=b1.capture(RIG)
posture_q={n:q.copy() for n,(q,_loc) in posture.items()}
posture_loc={n:posture[n][1].copy() for n in b1.MOVE}
arm.PALM=all_frames['body_sockets']['right_palm_siphon_grip']
arm.GRIP=all_frames['prop_sockets']['siphon_rear_grip']
arm.GRIP_HEIGHT=0.0
arm.SPEAR=siphon.name
arm.DIGITS={n:Quaternion(q) for n,q in GRIP['digit_pose']['rotation_wxyz'].items()}


def endpoint(direction,offset):
    b1.apply_pose(ctx,posture)
    shoulder=RIG.matrix_world @ RIG.pose.bones['upperarm_r'].head
    right,p_report=arm.place_spear_line(
        ctx,posture,shoulder+Vector(offset),Vector(direction),
        shoulder+Vector((-0.40,0.05,-0.15)),cone_deg=7.0,cone_step=3.5,
        rolls=np.arange(-180.0,180.0,20.0),
        swivels=np.arange(-180.0,180.0,10.0),limit=8.0)
    b1.apply_pose(ctx,right)
    RIG.pose.bones['hand_r'].rotation_quaternion=arm.WRIST_STRAIGHT.copy()
    bpy.context.view_layer.update()
    right=b1.capture(RIG)
    b1.apply_pose(ctx,right)
    support=siphon.matrix_world @ arm.L(all_frames['prop_sockets']['siphon_foregrip'])
    left_shoulder=RIG.matrix_world @ RIG.pose.bones['upperarm_l'].head
    both,l_report=arm.place_hand_on_shaft(
        ctx,right,'l',support,left_shoulder+Vector((0.40,0.0,-0.16)),
        limit=8.0)
    return both,{k:v for k,v in p_report.items() if k!='spear'},l_report


rest_arm,rest_right,rest_left=endpoint((0,-0.72,0.69),(0.02,-0.08,-0.30))
# The calibrated world target holds the long tube nearly level once the
# standing-body layer and the braced stance have been applied.
angle=math.radians(-10)
aim_arm,aim_right,aim_left=endpoint((0,-math.cos(angle),math.sin(angle)),
                                    (0.02,-0.08,-0.22))


def donor(lib,clip,count,keep):
    action,first,last=ctx.retarget(lib,clip)
    samples=b1.sample(ctx,action,np.linspace(first,last,count))
    ref=samples[0]
    return [b1.layer(p,ref,posture_q,keep,posture_loc) for p in samples]


rest=donor('UAL2','Idle_Lantern_Loop',25,
           {'core':0.30,'legs':0.32,'spine':0.43,'neck':0.28,'arm_r':0.0,'arm_l':0.0})
aim=donor('UAL1','Idle_Loop',32,
          {'core':0.45,'legs':0.40,'spine':0.43,'neck':0.30,'arm_r':0.0,'arm_l':0.0})


def weight(phase):
    knots=((1,0.0),(2,0.02),(3,0.06),(8,0.37),(14,0.85),(18,1.0),
           (19,1.0),(21,1.0),(23,0.92),(25,0.72),(27,0.50),
           (29,0.24),(32,0.0))
    for a,b in zip(knots,knots[1:]):
        if a[0]<=phase<=b[0]:
            t=(phase-a[0])/(b[0]-a[0]);t=t*t*(3-2*t)
            return a[1]+(b[1]-a[1])*t
    return 0.0


def brace(body,w):
    """Open a planted stance and carry the weight forward as the nozzle levels."""
    b1.apply_pose(ctx,body)
    ankles={s:RIG.matrix_world @ RIG.pose.bones[f'foot_{s}'].head
            for s in 'lr'}
    feet={s:RIG.pose.bones[f'foot_{s}'].matrix.to_quaternion()
          for s in 'lr'}
    RIG.pose.bones['pelvis'].location+=Vector((0,-0.045*w,-0.020*w))
    bpy.context.view_layer.update()
    b1.solve_leg(ctx,'l',ankles['l']+Vector((0.090*w,-0.090*w,0)),feet['l'])
    b1.solve_leg(ctx,'r',ankles['r']+Vector((-0.090*w,0.050*w,0)),feet['r'])
    return b1.capture(RIG)


aim=[brace(p,weight(i)) for i,p in enumerate(aim,1)]


ARM_BONES=('upperarm_r','lowerarm_r','hand_r','upperarm_l','lowerarm_l','hand_l')
def with_arms(body,w):
    row=dict(body)
    for bone in ARM_BONES:
        q=rest_arm[bone][0].slerp(aim_arm[bone][0],w)
        row[bone]=(q,body[bone][1].copy())
    return row


rest=[with_arms(p,0.0) for p in rest]
aim=[with_arms(p,weight(i)) for i,p in enumerate(aim,1)]

# Keep the support glove seated on the side rail throughout the lift. Follow
# one elbow/hand branch, with each solve close to the preceding phase.
followed=[]
prev_roll,prev_swivel=rest_left['roll_deg'],rest_left['swivel_deg']
for pose in aim:
    b1.apply_pose(ctx,pose)
    support=siphon.matrix_world @ arm.L(all_frames['prop_sockets']['siphon_foregrip'])
    shoulder=RIG.matrix_world @ RIG.pose.bones['upperarm_l'].head
    out,rep=arm.place_hand_on_shaft(
        ctx,pose,'l',support,shoulder+Vector((0.40,0.0,-0.16)),
        rolls=np.arange(prev_roll-20.0,prev_roll+20.1,5.0),
        swivels=np.arange(prev_swivel-20.0,prev_swivel+20.1,5.0),limit=8.0)
    followed.append(out)
    prev_roll,prev_swivel=rep['roll_deg'],rep['swivel_deg']
aim=followed


def add_grip_keys(action,frames_key):
    keys={}
    for bone,q in GRIP['digit_pose']['rotation_wxyz'].items():
        path=f'pose.bones["{bone}"].rotation_quaternion'
        for i in range(4):
            keys[(path,i)]=[v for frame in frames_key for v in (frame,q[i])]
    ac.replace_keys(action,keys)


reports={}
for state,frames_key,poses,action_name in (
        ('rest',list(range(16,41)),rest,'Fire_Siphoner_Rest'),
        ('aim',list(range(1,33)),aim,'Fire_Siphoner_Aim')):
    action=b1.write_action(ctx,action_name,frames_key,poses)
    add_grip_keys(action,frames_key)
    moving=sum(max(math.degrees(q.rotation_difference(poses[0][n][0]).angle)
                   for q,_ in (p[n] for p in poses))>0.25 for n in b1.BODY)
    step,at=b1.max_step_deg(poses)
    grip=[]
    for phase,pose in zip(frames_key,poses):
        b1.apply_pose(ctx,pose)
        tube_frame=arm.spear_world(ctx)
        support=siphon.matrix_world @ arm.L(all_frames['prop_sockets']['siphon_foregrip'])
        left=RIG.matrix_world @ RIG.pose.bones['hand_l'].matrix @ arm.palm_socket('l')
        grip.append({'phase':phase,
                     'right_wrist_deg':round(arm.wrist_bend(ctx,'r'),2),
                     'left_wrist_deg':round(arm.wrist_bend(ctx,'l'),2),
                     'knuckle_deg':round(arm.knuckle_angle(ctx,tube_frame),2),
                     'support_miss_mm':round((left.translation-support.translation).length*1000,1),
                     'axis_world':[round(float(x),3) for x in tube_frame.to_3x3().col[2].normalized()]})
    reports[state]={'action':action_name,'phase_count':len(poses),
                    'active_body_bones':moving,'max_step_deg':step,
                    'max_step_after_phase':frames_key[at] if at is not None else None,
                    'loop_seam_deg':round(b1.pose_angle(poses[0],poses[-1]),2),
                    'grip_checks':grip}

ac.play(RIG,bpy.data.actions['Fire_Siphoner_Rest'])
SCENE.frame_set(16)
out=HERE/'Fire_Siphoner_Actions.blend'
backup(out);bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
report={'source_blend':'art/outfits/outfit_fire_siphoner.blend',
        'motion_sources':{'rest':'UAL2 Idle_Lantern_Loop','aim':'UAL1 Idle_Loop'},
        'carrier':{'rest_slots':'655-679','rest_phases':'16-40','rest_updates_per_entry':4,
                   'aim_slots':'384-639','aim_phases':'1-32','release_phase':19,
                   'aim_updates':'1-2: 7, 3-17: 2, 18-32: 3, phase 32 held 18 extra entries'},
        'endpoint_solves':{'rest_right':rest_right,'rest_left':rest_left,
                           'aim_right':aim_right,'aim_left':aim_left},
        'metrics':reports}
b1.apply_pose(ctx,aim[18])
axis=arm.spear_world(ctx).to_3x3().col[2].normalized()
tip=siphon.matrix_world @ Vector((0,0,1.005))
width_release=abs((RIG.matrix_world @ RIG.pose.bones['foot_l'].head).x-
                  (RIG.matrix_world @ RIG.pose.bones['foot_r'].head).x)
b1.apply_pose(ctx,aim[0])
width_start=abs((RIG.matrix_world @ RIG.pose.bones['foot_l'].head).x-
                (RIG.matrix_world @ RIG.pose.bones['foot_r'].head).x)
report['aim_release_geometry']={
    'phase':19,'nozzle_elevation_deg':round(math.degrees(math.asin(axis.z)),2),
    'nozzle_yaw_deg':round(math.degrees(math.atan2(axis.x,-axis.y)),2),
    'nozzle_tip_height_m':round(tip.z,3),
    'foot_spread_start_m':round(width_start,3),
    'foot_spread_release_m':round(width_release,3)}
report_file=HERE/'fire_siphoner_report.json'
backup(report_file);report_file.write_text(json.dumps(report,indent=2),encoding='utf8')
print('FIRE_SIPHONER',json.dumps({k:{a:v for a,v in value.items() if a!='grip_checks'}
                                   for k,value in reports.items()}))
print('FIRE_ENDPOINTS',json.dumps(report['endpoint_solves']))
