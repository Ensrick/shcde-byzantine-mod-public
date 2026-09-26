"""Vanguard props and three whole-body attacks on the uniform-scale outfit."""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
ART = HERE.parent
sys.path.insert(0, str(ART / 'tools'))
sys.path.insert(0, str(ART / 'hoplite' / 'actions'))
sys.path.insert(0, str(ART / 'outfits'))
import anim_cookbook as ac
import attachment_sockets as sockets
import b1_common as b1
import b2_common as weapon_solver
import gear_kit as gk
from outfit_common import backup, material

RIG = bpy.data.objects['Shared_Humanoid_CC0_Rig']
ROOT = bpy.data.objects['Shared_Humanoid_Height']
SCENE = bpy.context.scene
WORK = HERE / '_work'
WORK.mkdir(exist_ok=True)
GRIP_FILE = HERE / 'grip' / 'power_grip_hand_local_b3.json'
GEAR_FILE = ART / 'shared_humanoid' / 'candidates' / 'uniform_scale' / 'gear_frames_uniform.json'
ANATOMY = json.loads((ART / 'hoplite' / 'shared_spearman' / 'anatomy_map.json').read_text('utf8'))
GRIP = json.loads(GRIP_FILE.read_text('utf8'))


def mesh_obj(name, verts, faces, materials, mids):
    me = bpy.data.meshes.new(name + '_Mesh')
    me.from_pydata(verts, [], faces)
    me.update()
    obj = bpy.data.objects.new(name, me)
    SCENE.collection.objects.link(obj)
    for mat in materials:
        me.materials.append(mat)
    for poly, mid in zip(me.polygons, mids):
        poly.material_index = mid
    return obj


def ring(verts, faces, mids, z0, z1, radius0, radius1, mat, sides=10, xoff=0.0):
    a = len(verts)
    for z, r in ((z0, radius0), (z1, radius1)):
        for i in range(sides):
            ang = 2 * math.pi * i / sides
            verts.append((xoff + r * math.cos(ang), r * math.sin(ang), z))
    faces.append(tuple(a + i for i in reversed(range(sides))))
    mids.append(mat)
    for i in range(sides):
        j = (i+1) % sides
        faces.append((a+i, a+j, a+sides+j, a+sides+i))
        mids.append(mat)
    faces.append(tuple(a+sides+i for i in range(sides)))
    mids.append(mat)


def box(verts, faces, mids, x0, x1, y0, y1, z0, z1, mat):
    a = len(verts)
    verts.extend(((x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1),
                  (x0,y1,z0),(x1,y1,z0),(x1,y1,z1),(x0,y1,z1)))
    for f in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(3,7,6,2),(0,4,7,3),(1,2,6,5)):
        faces.append(tuple(a+i for i in f))
        mids.append(mat)


steel = material('Vanguard_Weapon_Steel', (0.64,0.69,0.73,1), 0.83, 0.28)
darksteel = material('Vanguard_Dark_Steel', (0.33,0.37,0.41,1), 0.75, 0.38)
wood = material('Vanguard_Javelin_Wood', (0.32,0.19,0.085,1), 0.0, 0.83)
leather = material('Vanguard_Shield_Leather', (0.29,0.16,0.085,1), 0.0, 0.8)


def javelin(name, xoff=0.0):
    v, f, m = [], [], []
    ring(v,f,m,-0.71,0.75,0.0165,0.0165,2,xoff=xoff)
    ring(v,f,m,0.75,0.95,0.035,0.0,0,xoff=xoff)
    ring(v,f,m,-0.76,-0.71,0.0,0.024,1,xoff=xoff)
    return mesh_obj(name,v,f,(steel,darksteel,wood),m)


def sword():
    v,f,m=[],[],[]
    ring(v,f,m,-0.145,0.12,0.018,0.018,2,sides=10)
    ring(v,f,m,-0.19,-0.145,0.034,0.034,1,sides=10)
    box(v,f,m,-0.13,0.13,-0.025,0.025,0.105,0.15,1)
    # Wide, readable blade taper with an axial ridge.
    a=len(v)
    v.extend(((-0.054,-0.010,0.15),(0.054,-0.010,0.15),
              (-0.040,-0.007,0.76),(0.040,-0.007,0.76),
              (0,0,0.15),(0,0,0.80)))
    f.extend(((a,a+2,a+5,a+4),(a+4,a+5,a+3,a+1),
              (a+1,a+3,a+5,a+2,a),(a,a+4,a+1)))
    m.extend((0,0,0,0))
    return mesh_obj('Vanguard_Sword',v,f,(steel,darksteel,leather),m)


def kite_shield():
    outline=((0.0,0.52),(0.15,0.49),(0.26,0.38),(0.315,0.19),
             (0.29,-0.04),(0.225,-0.29),(0.13,-0.51),(0,-0.65),
             (-0.13,-0.51),(-0.225,-0.29),(-0.29,-0.04),(-0.315,0.19),
             (-0.26,0.38),(-0.15,0.49))
    n=len(outline)
    v=[(0,0.115,-0.02)] + [(x,0.035,z) for x,z in outline]
    v.append((0,-0.025,-0.02))
    v.extend((x,-0.025,z) for x,z in outline)
    front=0; back=1+n
    f=[]; m=[]
    for i in range(n):
        j=(i+1)%n
        f.append((front,1+i,1+j));m.append(0)
        f.append((back,back+1+j,back+1+i));m.append(1)
        f.append((1+i,back+1+i,back+1+j,1+j));m.append(2)
    shield=mesh_obj('Vanguard_Kite_Shield',v,f,(steel,leather,darksteel),m)
    # Boss and strap are integrated into the item mesh and follow its socket.
    return shield


for obj in bpy.data.objects:
    if obj.name in ('Byzantine_Right_Hand_Spear','Byzantine_Left_Forearm_Shield',
                    'Shield_Leather_Forearm_Band','Shield_Band_lower_Rivet',
                    'Shield_Band_upper_Rivet'):
        obj.hide_render = obj.hide_viewport = True
RIG.animation_data_create().action = None
for pb in RIG.pose.bones:
    pb.matrix_basis = Matrix.Identity(4)
for n, q in GRIP['digit_pose']['rotation_wxyz'].items():
    RIG.pose.bones[n].rotation_quaternion = Quaternion(q)
bpy.context.view_layer.update()

shield=kite_shield()
sword_obj=sword()
throw_jav=javelin('Vanguard_Javelin_Throw')
left_a=javelin('Vanguard_Javelin_Left_A')
left_b=javelin('Vanguard_Javelin_Left_B',0.031)
left_c=javelin('Vanguard_Javelin_Left_C',-0.031)

# Calibrate two local sockets from the standing rig and copy all new frames to
# Sol's folder; the shared frame manifests are never modified.
gear=json.loads(GEAR_FILE.read_text('utf8'))
orig=sockets.body_socket_world(RIG,'lowerarm_l',gear['body_sockets']['left_forearm_shield_strap'])
shield_world=orig.copy()
shield_world.translation += Vector((0.055,-0.035,0.0))
bundle_world=Matrix.Translation(RIG.matrix_world @ RIG.pose.bones['hand_l'].head +
                                Vector((0.014,-0.017,0.020)))


def local_socket(bone, world, role, description):
    local=(RIG.matrix_world @ RIG.pose.bones[bone].matrix).inverted() @ world
    return {'bone_role':role, 'description':description,
            'translation_m':[float(x) for x in local.translation],
            'rotation_wxyz':[float(x) for x in local.to_quaternion()]}


frames={'schema_version':1,'units':'meters','quaternion_order':'wxyz',
        'body_sockets':{
            'left_forearm_kite_strap':local_socket('lowerarm_l',shield_world,'left_forearm',
                                                  'Kite shield shifted outward and forward to clear the face.'),
            'left_palm_javelin_bundle':local_socket('hand_l',bundle_world,'left_hand',
                                                   'Three vertical javelins grouped in the shield hand.')},
        'prop_sockets':{}}
for obj, socket in ((shield,'kite_shield_strap'),(sword_obj,'sword_main_grip'),
                    (throw_jav,'throw_javelin_grip'),(left_a,'left_a_grip'),
                    (left_b,'left_b_grip'),(left_c,'left_c_grip')):
    frames['prop_sockets'][socket]={'object':obj.name,'description':'Item grip or strap centre.',
                                    'translation_m':[0,0,0], 'rotation_wxyz':[1,0,0,0]}
frame_path=HERE/'attachment_frames_vanguard.json'
backup(frame_path)
frame_path.write_text(json.dumps(frames,indent=2),encoding='utf8')
all_frames=gk.load_frames((GEAR_FILE,GRIP_FILE,frame_path),sockets)

def attach(obj,body,prop):
    sockets.align_by_names(RIG,obj,all_frames,ANATOMY,body,prop)

attach(shield,'left_forearm_kite_strap','kite_shield_strap')
attach(sword_obj,'right_palm_power_grip','sword_main_grip')
for obj, socket in ((left_a,'left_a_grip'),(left_b,'left_b_grip'),(left_c,'left_c_grip')):
    attach(obj,'left_palm_javelin_bundle',socket)
throw_jav.parent=ROOT
throw_jav.matrix_parent_inverse=Matrix.Identity(4)
throw_jav.rotation_mode='QUATERNION'
throw_jav.matrix_world=bundle_world
bpy.context.view_layer.update()

ctx=b1.Ctx()
for n,q in GRIP['digit_pose']['rotation_wxyz'].items():
    ctx.finger_pose[n]=Quaternion(q)
posture=b1.capture(RIG)
posture_q={n:q.copy() for n,(q,_l) in posture.items()}
posture_loc={n:posture[n][1].copy() for n in b1.MOVE}

KEEP={'core':0.68,'legs':0.62,'spine':0.70,'neck':0.42,'arm_r':0.60,'arm_l':0.30}
THROW_TIMES=(0,1,2,3,4,5,5.5,6,6.5,7,7.5,8,8.1,8.2,8.3,8.4,
             8.6,8.8,9,10,10.25,10.5,10.75,11,12,16,20,24,28,32,36,40)
THRUST_TIMES=(0,0.5,1,2,3,4,5,5.5,6,6.5,7,8,9,10,11,12)
SWING_TIMES=(0,0.7,1.4,2.1,2.8,3.6,4.4,5.2,6,6.5,7,8,8,9,10,11)


def blend_pose(a,b,t):
    return {n:(a[n][0].slerp(b[n][0],t),a[n][1].lerp(b[n][1],t)) for n in a}


def smooth_poses(poses, passes=2, amount=0.30):
    """Spread fast donor transitions across neighbouring carrier phases."""
    current=poses
    for _ in range(passes):
        out=[current[0]]
        for i in range(1,len(current)-1):
            row={}
            for n in current[i]:
                qa,la=current[i-1][n]
                qb,lb=current[i][n]
                qc,lc=current[i+1][n]
                avg=qa.slerp(qc,0.5)
                row[n]=(qb.slerp(avg,amount),lb.lerp(la.lerp(lc,0.5),amount))
            out.append(row)
        out.append(current[-1])
        current=out
    return current


def motion(lib,clip,times,keep=KEEP,close_from=None):
    raw,_first,_last=ctx.retarget(lib,clip)
    donor=b1.sample(ctx,raw,times)
    ref=donor[0]
    poses=[b1.layer(p,ref,posture_q,keep,posture_loc) for p in donor]
    if close_from is not None:
        start=poses[close_from-1]
        for i in range(close_from,len(poses)):
            t=(i-close_from+1)/(len(poses)-close_from)
            t=t*t*(3-2*t)
            poses[i]=blend_pose(start,poses[0],t)
    return smooth_poses(poses)


throw=motion('UAL2','OverhandThrow',THROW_TIMES)
thrust=motion('UAL1','Punch_Cross',THRUST_TIMES,close_from=12)
swing_hook=motion('UAL2','Melee_Hook',SWING_TIMES,
                  keep=dict(KEEP,core=0.0,legs=0.0,spine=0.34,neck=0.28,arm_l=0.0),
                  close_from=12)
# The hook donor supplies the chest turn. Punch_Cross supplies a planted step
# for both melee variants; the hook's acrobatic leg/root turn would spin the
# shield and expose the face at this carrier's very small sprite scale.
swing=[b1.mix({'core':thrust[i],'legs':thrust[i],'spine':swing_hook[i],
               'neck':swing_hook[i],'arm_r':swing_hook[i],'arm_l':posture,
               'rest':swing_hook[i]}) for i in range(16)]

# Configure the tested Hoplite weapon-first arm solve in memory for this
# 33 mm Vanguard handle. No shared file or approved action is changed.
weapon_solver.PALM=all_frames['body_sockets']['right_palm_power_grip']
weapon_solver.GRIP=all_frames['prop_sockets']['sword_main_grip']
weapon_solver.GRIP_HEIGHT=0.0
weapon_solver.SPEAR=sword_obj.name
weapon_solver.SHIELD=shield.name
weapon_solver.STRAP=all_frames['body_sockets']['left_forearm_kite_strap']
weapon_solver.STRAP_PROP=all_frames['prop_sockets']['kite_shield_strap']
weapon_solver.DIGITS={n:Quaternion(q) for n,q in GRIP['digit_pose']['rotation_wxyz'].items()}


def target(phase, knots):
    for a,b in zip(knots,knots[1:]):
        if a[0]<=phase<=b[0]:
            t=(phase-a[0])/(b[0]-a[0])
            t=t*t*(3-2*t)
            offset=Vector(a[1]).lerp(Vector(b[1]),t)
            axis=Vector(a[2]).lerp(Vector(b[2]),t).normalized()
            return offset,axis
    return Vector(knots[-1][1]),Vector(knots[-1][2]).normalized()


THRUST_LINE=((1,(-0.11,-0.13,-0.30),(0,-0.65,0.76)),
             (5,(-0.14,0.03,-0.28),(0,-0.60,0.80)),
             (9,(-0.13,-0.23,-0.28),(0,-0.88,0.48)),
             (12,(-0.14,-0.40,-0.25),(0,-0.98,0.19)),
             (14,(-0.12,-0.19,-0.29),(0,-0.78,0.63)),
             (16,(-0.11,-0.13,-0.30),(0,-0.65,0.76)))
SWING_LINE=((17,(-0.11,-0.13,-0.30),(0,-0.65,0.76)),
            (21,(-0.16,0.01,-0.09),(-0.10,-0.22,0.97)),
            (25,(-0.13,-0.17,-0.10),(0.25,-0.72,0.65)),
            (28,(-0.04,-0.34,-0.22),(0.47,-0.84,-0.27)),
            (30,(0.05,-0.23,-0.31),(0.68,-0.55,-0.48)),
            (32,(-0.11,-0.13,-0.30),(0,-0.65,0.76)))


def solve_sword(poses,first,knots):
    solved=[];reports=[]
    if first==1:
        # Set one point-first hit, then ease the shoulder and elbow into it
        # over the donor's whole-body lunge. The hand stays straight below.
        hit_pose=poses[11]
        off,axis=target(12,knots)
        b1.apply_pose(ctx,hit_pose)
        shoulder=RIG.matrix_world @ RIG.pose.bones['upperarm_r'].head
        hit,hit_report=weapon_solver.place_spear_line(
            ctx,hit_pose,shoulder+off,axis,shoulder+Vector((-0.45,0.10,-0.20)),
            cone_deg=8.0,cone_step=4.0,rolls=np.arange(-180.0,180.0,20.0),
            swivels=np.arange(-180.0,180.0,10.0),limit=8.0)
        weight_knots=((1,0.0),(5,0.0),(9,0.72),(12,1.0),(14,0.46),(16,0.0))
        layered=[]
        for i,pose in enumerate(poses):
            w=target(1+i,[(p,(v,0,0),(0,0,1)) for p,v in weight_knots])[0].x
            row=dict(pose)
            for bone in ('upperarm_r','lowerarm_r'):
                q,loc=pose[bone]
                row[bone]=(q.slerp(hit[bone][0],w),loc.copy())
            layered.append(row)
        poses=layered
        print('VANGUARD_HIT_SOLVE',json.dumps({k:v for k,v in hit_report.items() if k!='spear'}))
    for i,pose in enumerate(poses):
        phase=first+i
        b1.apply_pose(ctx,pose)
        # The donor supplies a continuous shoulder and elbow motion. Keep the
        # hand at the calibrated straight-wrist channel; the sword's grip
        # socket then remains seated and its angle is carried by the elbow.
        RIG.pose.bones['hand_r'].rotation_quaternion=weapon_solver.WRIST_STRAIGHT.copy()
        bpy.context.view_layer.update()
        sword_frame=weapon_solver.spear_world(ctx)
        palm=RIG.matrix_world @ RIG.pose.bones['hand_r'].matrix @ weapon_solver.L(weapon_solver.PALM)
        out=b1.capture(RIG)
        solved.append(out)
        reports.append({'phase':phase,
                        'wrist_bend_deg':round(weapon_solver.wrist_bend(ctx,'r'),2),
                        'knuckle_deg':round(weapon_solver.knuckle_angle(ctx,sword_frame),2),
                        'axis_world':[round(float(x),3) for x in palm.to_3x3().col[2].normalized()]})
    return solved,reports


thrust,thrust_grip=solve_sword(thrust,1,THRUST_LINE)
swing,swing_grip=solve_sword(swing,17,SWING_LINE)
actions={
    'throw':(list(range(1,33)),throw,'Vanguard_Throw'),
    'sword_thrust':(list(range(1,17)),thrust,'Vanguard_Sword_Thrust'),
    'sword_swing':(list(range(17,33)),swing,'Vanguard_Sword_Swing'),
}

def add_grip_keys(action,frames):
    keys={}
    for n,raw in GRIP['digit_pose']['rotation_wxyz'].items():
        path=f'pose.bones["{n}"].rotation_quaternion'
        for i in range(4):
            keys[(path,i)]=[v for f in frames for v in (f,raw[i])]
    ac.replace_keys(action,keys)


metrics={}
for state,(frames_key,poses,name) in actions.items():
    action=b1.write_action(ctx,name,frames_key,poses)
    add_grip_keys(action,frames_key)
    moving=sum(max(math.degrees(q.rotation_difference(poses[0][n][0]).angle)
                   for q,_ in (p[n] for p in poses))>0.5 for n in b1.BODY)
    step,at=b1.max_step_deg(poses)
    metrics[state]={'phase_count':len(poses),'active_body_bones':moving,
                    'max_step_deg':step,'max_step_after_phase':at+1 if at is not None else None,
                    'loop_seam_deg':round(b1.pose_angle(poses[0],poses[-1]),2),
                    'action':name}

# One of the three shield-hand javelins crosses to the throwing hand over
# phases 2-12, leaves it at phase 20, then flies. The other two stay in the
# shield hand. All positions are sampled from named body sockets.
left_entry=all_frames['body_sockets']['left_palm_javelin_bundle']
right_entry=all_frames['body_sockets']['right_palm_power_grip']
obj_keys={}
previous=None
release=None
for phase,pose in enumerate(throw,1):
    b1.apply_pose(ctx,pose)
    left=sockets.body_socket_world(RIG,'hand_l',left_entry)
    right=sockets.body_socket_world(RIG,'hand_r',right_entry)
    if phase<=12:
        u=max(0.0,min(1.0,(phase-1)/11))
        u=u*u*(3-2*u)
        pos=left.translation.lerp(right.translation,u)
        rot=left.to_quaternion().slerp(right.to_quaternion(),u)
    elif phase<20:
        pos=right.translation.copy();rot=right.to_quaternion()
    else:
        if phase==20:
            release=right.translation.copy()
            release_q=right.to_quaternion()
        u=(phase-20)/4
        direction=Vector((0,-0.98,-0.18)).normalized()
        pos=release+direction*(0.10+0.50*max(0,u)*4)
        flight_q=Vector((0,0,1)).rotation_difference(direction)
        rot=release_q.slerp(flight_q,min(1,max(0,u)))
    if previous and previous.dot(rot)<0:
        rot.negate()
    previous=rot.copy()
    local=ROOT.matrix_world.inverted() @ (Matrix.Translation(pos) @ rot.to_matrix().to_4x4())
    q=local.to_quaternion()
    for i in range(3):
        obj_keys.setdefault(('location',i),[]).extend((phase,local.translation[i]))
    for i in range(4):
        obj_keys.setdefault(('rotation_quaternion',i),[]).extend((phase,q[i]))
throw_prop_action=ac.write_keys('Vanguard_Throw_Javelin_Path',throw_jav,obj_keys)
throw_prop_action.use_fake_user=True

ac.play(RIG,bpy.data.actions['Vanguard_Throw'])
SCENE.frame_set(1)
left_a.hide_render=True
sword_obj.hide_render=True
throw_jav.hide_render=False
report={'source_blend':'art/outfits/outfit_vanguard.blend',
        'motion_sources':{'throw':'UAL2 OverhandThrow','sword_thrust':'UAL1 Punch_Cross',
                          'sword_swing':'UAL2 Melee_Hook'},
        'carrier':{'throw_slots':'1496-1751','throw_release_phase':20,'throw_updates_per_phase':3,
                   'melee_slots':'512-767','thrust_phases':'1-16','swing_phases':'17-32',
                   'melee_updates_per_phase':4},
        'metrics':metrics,'grip_source':'art/hoplite/actions/grip/power_grip_hand_local_b3.json',
        'sword_grip_checks':{'thrust':thrust_grip,'swing':swing_grip}}
report_path=HERE/'vanguard_report.json'
backup(report_path)
report_path.write_text(json.dumps(report,indent=2),encoding='utf8')
blend=HERE/'Vanguard_Actions.blend'
backup(blend)
bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True)
print('VANGUARD',json.dumps(report))
