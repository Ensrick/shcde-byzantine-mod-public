"""Sentinel bow, shield and hand axe on the uniform-scale Hoplite appearance.

UAL motion is retargeted in world space; only the held-gear arm targets are
authored. The Archer's level shot and its two melee beats are the scope here.
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
ART = HERE.parent
sys.path[:0] = [str(ART/'tools'), str(ART/'hoplite'/'actions'), str(ART/'outfits')]
import anim_cookbook as ac
import attachment_sockets as sockets
import b1_common as b1
import b2_common as arm
import gear_kit as gk
from outfit_common import backup, material

RIG = bpy.data.objects['Shared_Humanoid_CC0_Rig']
ROOT = bpy.data.objects['Shared_Humanoid_Height']
SCENE = bpy.context.scene
GRIP_FILE = HERE/'grip'/'power_grip_hand_local_b3.json'
GEAR_FILE = ART/'shared_humanoid'/'candidates'/'uniform_scale'/'gear_frames_uniform.json'
ANATOMY = json.loads((ART/'hoplite'/'shared_spearman'/'anatomy_map.json').read_text('utf8'))
GRIP = json.loads(GRIP_FILE.read_text('utf8'))


def mesh_obj(name, verts, faces, materials, mids):
    me=bpy.data.meshes.new(name+'_Mesh')
    me.from_pydata(verts, [], faces); me.update()
    obj=bpy.data.objects.new(name,me); SCENE.collection.objects.link(obj)
    for mat in materials: me.materials.append(mat)
    for poly,mid in zip(me.polygons,mids): poly.material_index=mid
    return obj


def tube(v,f,m,start,end,radius,mid,sides=8):
    start,end=Vector(start),Vector(end)
    axis=(end-start).normalized()
    u=axis.cross(Vector((0,1,0)))
    if u.length<0.01: u=axis.cross(Vector((1,0,0)))
    u.normalize();w=axis.cross(u).normalized()
    a=len(v)
    for p in (start,end):
        for i in range(sides):
            t=2*math.pi*i/sides
            v.append(tuple(p+radius*(u*math.cos(t)+w*math.sin(t))))
    f.append(tuple(a+i for i in reversed(range(sides))));m.append(mid)
    for i in range(sides):
        j=(i+1)%sides
        f.append((a+i,a+j,a+sides+j,a+sides+i));m.append(mid)
    f.append(tuple(a+sides+i for i in range(sides)));m.append(mid)


def box(v,f,m,x0,x1,y0,y1,z0,z1,mid):
    a=len(v)
    v.extend(((x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1),
              (x0,y1,z0),(x1,y1,z0),(x1,y1,z1),(x0,y1,z1)))
    for face in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(3,7,6,2),(0,4,7,3),(1,2,6,5)):
        f.append(tuple(a+i for i in face));m.append(mid)


wood=material('Sentinel_Bow_Wood',(0.42,0.23,0.10,1),0.0,0.72)
darkwood=material('Sentinel_Dark_Wood',(0.23,0.12,0.06,1),0.0,0.8)
steel=material('Sentinel_Steel',(0.59,0.65,0.69,1),0.75,0.34)
leather=material('Sentinel_Leather',(0.31,0.17,0.09,1),0.0,0.77)
linen=material('Sentinel_Bowstring',(0.78,0.72,0.57,1),0.0,0.85)


def bow_mesh():
    v,f,m=[],[],[]
    path=[(0,0.11,-0.48),(0,0.00,-0.37),(0,-0.075,-0.20),
          (0,-0.095,0),(0,-0.075,0.20),(0,0.00,0.37),(0,0.11,0.48)]
    for p,q in zip(path,path[1:]): tube(v,f,m,p,q,0.020 if abs(p[2])<0.3 else 0.015,0)
    tube(v,f,m,(0,-0.10,-0.09),(0,-0.10,0.09),0.026,1)
    return mesh_obj('Sentinel_Bow',v,f,(wood,darkwood),m)


def bowstring():
    v,f,m=[],[],[]
    tube(v,f,m,(0,0.11,-0.48),(0,0.12,0),0.004,0,sides=6)
    tube(v,f,m,(0,0.12,0),(0,0.11,0.48),0.004,0,sides=6)
    return mesh_obj('Sentinel_Bowstring',v,f,(linen,),m)


def round_shield(name):
    sides=20;v=[(0,-0.07,0),(0,0.04,0)];f=[];m=[]
    for y in (-0.035,0.035):
        for i in range(sides):
            t=2*math.pi*i/sides
            v.append((0.275*math.sin(t),y,0.275*math.cos(t)))
    for i in range(sides):
        j=(i+1)%sides
        f.extend(((0,2+i,2+j),(1,2+sides+j,2+sides+i),
                  (2+i,2+sides+i,2+sides+j,2+j)))
        m.extend((0,1,2))
    for i in range(sides):
        j=(i+1)%sides;t=2*math.pi*i/sides;u=2*math.pi*j/sides
        a=len(v)
        for rad,y,angle in ((.248,-.048,t),(.276,-.048,t),(.248,-.048,u),(.276,-.048,u)):
            v.append((rad*math.sin(angle),y,rad*math.cos(angle)))
        f.append((a,a+1,a+3,a+2));m.append(2)
    tube(v,f,m,(0,-0.105,0),(0,-0.07,0),.070,2)
    return mesh_obj(name,v,f,(leather,darkwood,steel),m)


def hand_axe():
    v,f,m=[],[],[]
    tube(v,f,m,(0,0,-0.12),(0,0,0.45),.016,0)
    tube(v,f,m,(0,0,-0.14),(0,0,-0.12),.033,1)
    # Broad cutting edge on one side and a top beak for the point-first stab.
    a=len(v)
    v.extend(((0,-.022,.33),(.13,-.017,.39),(.21,-.011,.48),
              (.13,-.017,.55),(0,-.022,.51),
              (0,.022,.33),(.13,.017,.39),(.21,.011,.48),
              (.13,.017,.55),(0,.022,.51),
              (-.025,0,.51),(0,0,.66)))
    f.extend(((a,a+1,a+2,a+3,a+4),(a+5,a+9,a+8,a+7,a+6),
              (a,a+5,a+6,a+1),(a+1,a+6,a+7,a+2),
              (a+2,a+7,a+8,a+3),(a+3,a+8,a+9,a+4),
              (a+4,a+9,a+5,a), (a+10,a+4,a+9,a+11)))
    m.extend((2,2,2,2,2,2,2,2))
    return mesh_obj('Sentinel_Hand_Axe',v,f,(wood,darkwood,steel),m)


def quiver():
    v,f,m=[],[],[]
    tube(v,f,m,(0,0,-.21),(0,0,.21),.09,0,sides=12)
    tube(v,f,m,(0,0,.18),(0,0,.23),.10,1,sides=12)
    for x,y in ((-.045,-.02),(0,.035),(.05,-.01)):
        tube(v,f,m,(x,y,.17),(x,y,.34),.012,2,sides=6)
    return mesh_obj('Sentinel_Hip_Quiver',v,f,(leather,steel,wood),m)


def arrow():
    v,f,m=[],[],[]
    tube(v,f,m,(0,0,-.09),(0,0,.68),.017,0,sides=8)
    tube(v,f,m,(0,0,.68),(0,0,.78),.034,2,sides=8)
    for ang in (0,2*math.pi/3,4*math.pi/3):
        x,y=.050*math.cos(ang),.050*math.sin(ang)
        a=len(v)
        v.extend(((0,0,-.075),(x,y,-.045),(x*.78,y*.78,.08),(0,0,.07)))
        f.append((a,a+1,a+2,a+3));m.append(1)
    return mesh_obj('Sentinel_Arrow',v,f,(wood,linen,steel),m)


for name in ('Byzantine_Right_Hand_Spear','Byzantine_Left_Forearm_Shield',
             'Shield_Leather_Forearm_Band','Shield_Band_lower_Rivet','Shield_Band_upper_Rivet'):
    bpy.data.objects[name].hide_render=bpy.data.objects[name].hide_viewport=True
RIG.animation_data_create().action=None
for pb in RIG.pose.bones: pb.matrix_basis=Matrix.Identity(4)
for name,q in GRIP['digit_pose']['rotation_wxyz'].items():
    RIG.pose.bones[name].rotation_quaternion=Quaternion(q)
    left=name[:-1]+'l'
    RIG.pose.bones[left].rotation_quaternion=Quaternion((q[0],q[1],-q[2],-q[3]))
bpy.context.view_layer.update()

bow=bow_mesh();string=bowstring();back=round_shield('Sentinel_Shield_Back')
held=round_shield('Sentinel_Shield_Held');axe=hand_axe();case=quiver();shaft=arrow()
# The string moves from the bow plane to the drawing hand, then snaps home
# on the Archer carrier's release phase 6 (global review phase 15).
string.shape_key_add(name='Basis')
drawn=string.shape_key_add(name='Drawn')
for i in list(range(6,12))+list(range(12,18)):
    drawn.data[i].co.y+=.24
for phase,value in ((1,0.0),(3,.16),(6,.65),(8,1.0),(9,1.0),
                    (13,1.0),(14,.90),(15,0.0),(16,0.0),(17,0.0)):
    drawn.value=value
    drawn.keyframe_insert(data_path='value',frame=phase)


def local_socket(bone,world,role,description):
    local=(RIG.matrix_world @ RIG.pose.bones[bone].matrix).inverted() @ world
    return {'bone_role':role,'description':description,
            'translation_m':[float(x) for x in local.translation],
            'rotation_wxyz':[float(x) for x in local.to_quaternion()]}


gear=json.loads(GEAR_FILE.read_text('utf8'))
fore=sockets.body_socket_world(RIG,'lowerarm_l',gear['body_sockets']['left_forearm_shield_strap'])
fore.translation+=Vector((.09,-.06,-.035))
hip=Matrix.Translation(Vector((-.25,.08,.93))) @ Quaternion((0,1,0),math.radians(-17)).to_matrix().to_4x4()
frames={'schema_version':1,'units':'meters','quaternion_order':'wxyz',
        'body_sockets':{
          'left_palm_bow_grip':dict(gear['body_sockets']['left_forearm_shield_strap']),
          'left_forearm_round_strap':local_socket('lowerarm_l',fore,'left_forearm','Shield clear of face.'),
          'right_hip_quiver':local_socket('pelvis',hip,'pelvis','Quiver at right hip.')},
        'prop_sockets':{}}
# The bow frame matches the left palm's mirrored power-grip frame used by the solver.
left_palm=arm.palm_socket('l')
frames['body_sockets']['left_palm_bow_grip']={'bone_role':'left_hand','description':'Mirrored shaft grip on bow handle.',
    'translation_m':[float(x) for x in left_palm.translation],
    'rotation_wxyz':[float(x) for x in left_palm.to_quaternion()]}
for obj,name in ((bow,'bow_handle'),(string,'bowstring_handle'),(back,'back_shield_center'),
                 (held,'held_shield_center'),(axe,'axe_haft'),(case,'quiver_center'),
                 (shaft,'arrow_nock')):
    frames['prop_sockets'][name]={'object':obj.name,'description':'Local item attachment frame.',
                                 'translation_m':[0,0,0],'rotation_wxyz':[1,0,0,0]}
path=HERE/'attachment_frames_sentinel.json';backup(path)
path.write_text(json.dumps(frames,indent=2),encoding='utf8')
all_frames=gk.load_frames((GEAR_FILE,GRIP_FILE,path),sockets)


def attach(obj,body,prop): sockets.align_by_names(RIG,obj,all_frames,ANATOMY,body,prop)
attach(bow,'left_palm_bow_grip','bow_handle')
attach(string,'left_palm_bow_grip','bowstring_handle')
attach(back,'upper_back_shield_sling','back_shield_center')
attach(held,'left_forearm_round_strap','held_shield_center')
attach(axe,'right_palm_power_grip','axe_haft')
attach(case,'right_hip_quiver','quiver_center')
attach(shaft,'right_palm_power_grip','arrow_nock')

ctx=b1.Ctx()
arm.PALM=all_frames['body_sockets']['right_palm_power_grip']
for name,q in GRIP['digit_pose']['rotation_wxyz'].items():
    ctx.finger_pose[name]=Quaternion(q)
    ctx.finger_pose[name[:-1]+'l']=Quaternion((q[0],q[1],-q[2],-q[3]))
posture=b1.capture(RIG)
posture_q={n:q.copy() for n,(q,_l) in posture.items()}
posture_loc={n:posture[n][1].copy() for n in b1.MOVE}


def donor(lib,clip,times,keep):
    raw,_first,_last=ctx.retarget(lib,clip)
    samples=b1.sample(ctx,raw,times)
    ref=samples[0]
    return [b1.layer(p,ref,posture_q,keep,posture_loc) for p in samples]


def blend(a,b,t):
    return {n:(a[n][0].slerp(b[n][0],t),a[n][1].lerp(b[n][1],t)) for n in a}


def smooth(poses,passes=1,amount=.20):
    for _ in range(passes):
        old=poses;poses=[old[0]]
        for i in range(1,len(old)-1):
            mid=blend(old[i-1],old[i+1],.5)
            poses.append(blend(old[i],mid,amount))
        poses.append(old[-1])
    return poses


RANGED_KEEP={'core':.67,'legs':.58,'spine':.65,'neck':.32,'arm_r':0,'arm_l':0}
shoot_body=donor('UAL2','Idle_Shield_Loop',np.linspace(0,38,17),RANGED_KEEP)
for i,pose in enumerate(shoot_body,1):
    # A real CC0 weight shift remains in the legs and pelvis. The chest opens
    # during the pull and recoils with the released string.
    if i<=8:t=(i-1)/7
    elif i<=14:t=1.0
    else:t=max(0.0,1.0-(i-14)/3)
    shoot_body[i-1]=b1.set_twist(ctx,pose,-11.0*t)


def grip_target(point,axis):
    axis=Vector(axis).normalized()
    return Matrix.Translation(Vector(point)) @ Vector((0,0,1)).rotation_difference(axis).to_matrix().to_4x4()


def shoot_arm_pose(body,right_y,left_z=1.33):
    b1.apply_pose(ctx,body)
    left_target=grip_target((.33,-.31,left_z),(0,0,1))
    left,lrep=arm.place_hand_on_shaft(ctx,body,'l',left_target,
                                      Vector((.55,.06,1.25)),
                                      rolls=np.arange(-180,180,20),
                                      swivels=np.arange(-180,180,15),limit=8.0)
    b1.apply_pose(ctx,left)
    right_target=grip_target((.27,right_y,left_z+.025),(0,-1,.02))
    right,rrep=arm.place_hand_on_shaft(ctx,left,'r',right_target,
                                       Vector((-.43,.17,1.25)),
                                       rolls=np.arange(-180,180,20),
                                       swivels=np.arange(-180,180,15),limit=8.0)
    return right,{'left':lrep,'right':rrep}


shoot_keys={}
shoot_reps={}
for phase,right_y in ((1,-.26),(3,-.31),(6,-.13),(8,.04)):
    shoot_keys[phase],shoot_reps[phase]=shoot_arm_pose(shoot_body[phase-1],right_y)


def arm_interp(keys,phase,bone):
    ps=sorted(keys)
    for a,b in zip(ps,ps[1:]):
        if a<=phase<=b:
            t=(phase-a)/(b-a);t=t*t*(3-2*t)
            return keys[a][bone][0].slerp(keys[b][bone][0],t)
    return keys[ps[-1]][bone][0].copy()


shoot=[]
for phase,body in enumerate(shoot_body,1):
    row=dict(body)
    for bone in ('upperarm_l','lowerarm_l','hand_l','upperarm_r','lowerarm_r','hand_r'):
        if phase<=8:q=arm_interp(shoot_keys,phase,bone)
        else:
            recover={13:.10,14:.23,15:.48,16:.75,17:1.0}.get(phase,0.0)
            q=shoot_keys[8][bone][0].slerp(shoot_keys[1][bone][0],recover)
        row[bone]=(q,body[bone][1].copy())
    row['hand_r']=(arm.WRIST_STRAIGHT.copy(),body['hand_r'][1].copy())
    shoot.append(row)

MELEE_KEEP={'core':.63,'legs':.60,'spine':.66,'neck':.36,'arm_r':.40,'arm_l':.32}
primary=donor('UAL1','Punch_Cross',(0,2,4,6,9,10),MELEE_KEEP)
plant=donor('UAL1','Punch_Cross',(0,2,7,10),MELEE_KEEP)
hook=donor('UAL2','Melee_Hook',(0,2,5,7),
           dict(MELEE_KEEP,core=0.0,legs=0.0,spine=.55,neck=.30,arm_l=0.0))
alt=[b1.mix({'core':plant[i],'legs':plant[i],'spine':hook[i],
             'neck':hook[i],'arm_r':hook[i],'arm_l':plant[i],
             'rest':hook[i]}) for i in range(4)]
alt[0]=primary[0]
arm.PALM=all_frames['body_sockets']['right_palm_power_grip']
arm.GRIP=all_frames['prop_sockets']['axe_haft']
arm.GRIP_HEIGHT=0.0
arm.SPEAR=axe.name
arm.DIGITS={n:Quaternion(q) for n,q in GRIP['digit_pose']['rotation_wxyz'].items()}


def axe_hit(body,axis,offset):
    b1.apply_pose(ctx,body)
    shoulder=RIG.matrix_world @ RIG.pose.bones['upperarm_r'].head
    return arm.place_spear_line(ctx,body,shoulder+Vector(offset),Vector(axis),
                               shoulder+Vector((-.40,.06,-.14)),
                               cone_deg=8,cone_step=4,
                               rolls=np.arange(-180,180,20),
                               swivels=np.arange(-180,180,12),limit=8.0)


stab_hit,stab_rep=axe_hit(primary[4],(0,-.92,.39),(-.13,-.30,-.23))
swing_hit,swing_rep=axe_hit(alt[2],(.40,-.88,.25),(-.16,-.23,-.12))
swing_follow,follow_rep=axe_hit(alt[3],(.47,-.80,-.37),(-.10,-.28,-.22))


def melee_arms(poses,hit,weights):
    out=[]
    for pose,w in zip(poses,weights):
        row=dict(pose)
        for bone in ('upperarm_r','lowerarm_r'):
            row[bone]=(pose[bone][0].slerp(hit[bone][0],w),pose[bone][1].copy())
        row['hand_r']=(arm.WRIST_STRAIGHT.copy(),pose['hand_r'][1].copy())
        out.append(row)
    return out


primary=melee_arms(primary,stab_hit,(0,.08,.27,.62,1,.76))
alt=melee_arms(alt,swing_hit,(0,.27,1,.78))
alt[0]=primary[0]
alt[2]=blend(primary[0],alt[2],.88)
alt[1]=blend(primary[0],alt[2],.50)
follow=dict(alt[3])
for bone in ('upperarm_r','lowerarm_r'):
    follow[bone]=(swing_follow[bone][0].copy(),follow[bone][1].copy())
alt[3]=blend(alt[2],follow,.45)
melee=[primary[0],primary[1],primary[2],primary[3],primary[4],primary[5],
       blend(primary[5],alt[1],.25),blend(primary[5],alt[1],.50),
       blend(primary[5],alt[1],.75),alt[1],alt[2],alt[3]]


def add_digits(action,frames):
    keys={}
    for right,q in GRIP['digit_pose']['rotation_wxyz'].items():
        for name,vals in ((right,q),(right[:-1]+'l',(q[0],q[1],-q[2],-q[3]))):
            path=f'pose.bones["{name}"].rotation_quaternion'
            for i in range(4):keys[(path,i)]=[v for f in frames for v in (f,vals[i])]
    ac.replace_keys(action,keys)


actions={
  'shoot':('Sentinel_Shoot_Level',list(range(1,18)),shoot),
  'melee':('Sentinel_Melee',list(range(1,13)),melee)}
metrics={}
for state,(name,frames_key,poses) in actions.items():
    act=b1.write_action(ctx,name,frames_key,poses);add_digits(act,frames_key)
    moving=sum(max(math.degrees(q.rotation_difference(poses[0][n][0]).angle)
                   for q,_ in (p[n] for p in poses))>.25 for n in b1.BODY)
    step,at=b1.max_step_deg(poses)
    metrics[state]={'action':name,'phases':len(poses),'active_body_bones':moving,
                    'max_phase_step_deg':step,'max_step_after_phase':at+1 if at is not None else None}

for state,poses,order in (
        ('shoot',shoot,[1]*4+[2]*3+[p for p in range(3,9) for _ in range(2)]+[9]+
         [9+p for p in ([1]+[2]*2+[3]*3+[4]*4+[5]*5+[6,7]+[8]*6)]),
        ('melee',melee,[1,2,3,4,5,6,6,6,5,4,3,2,1,10,11,12,11,10])):
    steps=[b1.pose_angle(poses[a-1],poses[b-1]) for a,b in zip(order,order[1:])]
    checks=[]
    for pose in poses:
        b1.apply_pose(ctx,pose)
        checks.append((arm.wrist_bend(ctx,'r'),arm.wrist_bend(ctx,'l'),
                       arm.knuckle_angle(ctx,(shaft if state=='shoot' else axe).matrix_world)))
    metrics[state]['max_requested_step_deg']=round(max(steps),2)
    metrics[state]['max_right_wrist_deg']=round(max(row[0] for row in checks),2)
    metrics[state]['max_left_wrist_deg']=round(max(row[1] for row in checks),2)
    metrics[state]['max_knuckle_axis_deg']=round(max(row[2] for row in checks),2)

# Bow/arrow ride their hand sockets. The carrier releases the game projectile
# at release phase 6; the review hides the held arrow starting at that phase.
ac.play(RIG,bpy.data.actions['Sentinel_Shoot_Level']);SCENE.frame_set(1)
held.hide_render=True;axe.hide_render=True
out=HERE/'Sentinel_Actions.blend';backup(out)
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
report={'source_blend':'art/outfits/outfit_sentinel.blend',
        'motion_sources':{'shoot':'UAL2 Idle_Shield_Loop',
                          'melee_stab':'UAL1 Punch_Cross',
                          'melee_swing':'UAL2 Melee_Hook'},
        'carrier':{'draw_slots':'256-319','aim_level_slots':'320-327',
                   'release_level_slots':'384-447','arrow_leaves':'release phase 6',
                   'melee_slots':'792-887','primary_contact_phase':5,
                   'alternate_contact_phase':11},
        'metrics':metrics,'shoot_arm_key_reports':shoot_reps,
        'melee_hit_reports':{'stab':{k:v for k,v in stab_rep.items() if k!='spear'},
                             'swing':{k:v for k,v in swing_rep.items() if k!='spear'},
                             'follow':{k:v for k,v in follow_rep.items() if k!='spear'}}}
report_path=HERE/'sentinel_report.json';backup(report_path)
report_path.write_text(json.dumps(report,indent=2),encoding='utf8')
print('SENTINEL',json.dumps({'metrics':metrics,'shoot_key_reports':shoot_reps,
                             'stab_hit':report['melee_hit_reports']['stab'],
                             'swing_hit':report['melee_hit_reports']['swing']}))
