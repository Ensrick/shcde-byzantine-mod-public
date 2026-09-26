"""Three Varangian loadout attacks on the uniform-scale CC0 body."""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix,Quaternion,Vector

HERE=Path(__file__).resolve().parent
ART=HERE.parent
sys.path[:0]=[str(ART/'tools'),str(ART/'hoplite'/'actions'),str(ART/'outfits')]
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


def obj_mesh(name,v,f,m,materials):
    me=bpy.data.meshes.new(name+'_Mesh');me.from_pydata(v,[],f);me.update()
    obj=bpy.data.objects.new(name,me);SCENE.collection.objects.link(obj)
    for mat in materials:me.materials.append(mat)
    for poly,mi in zip(me.polygons,m):poly.material_index=mi
    return obj


def tube(v,f,m,a,b,r,mid,sides=10):
    a,b=Vector(a),Vector(b);axis=(b-a).normalized()
    u=axis.cross(Vector((0,1,0)))
    if u.length<.01:u=axis.cross(Vector((1,0,0)))
    u.normalize();w=axis.cross(u).normalized();first=len(v)
    for p in (a,b):
        for i in range(sides):
            t=2*math.pi*i/sides
            v.append(tuple(p+r*(u*math.cos(t)+w*math.sin(t))))
    f.append(tuple(first+i for i in reversed(range(sides))));m.append(mid)
    for i in range(sides):
        j=(i+1)%sides
        f.append((first+i,first+j,first+sides+j,first+sides+i));m.append(mid)
    f.append(tuple(first+sides+i for i in range(sides)));m.append(mid)


def box(v,f,m,x0,x1,y0,y1,z0,z1,mid):
    a=len(v)
    v.extend(((x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1),
              (x0,y1,z0),(x1,y1,z0),(x1,y1,z1),(x0,y1,z1)))
    for face in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(3,7,6,2),(0,4,7,3),(1,2,6,5)):
        f.append(tuple(a+i for i in face));m.append(mid)


def prism_xz(v,f,m,outline,thick,mid):
    n=len(outline);a=len(v)
    v.extend((x,-thick,z) for x,z in outline)
    v.extend((x,thick,z) for x,z in outline)
    f.append(tuple(a+i for i in range(n)));m.append(mid)
    f.append(tuple(a+n+i for i in reversed(range(n))));m.append(mid)
    for i in range(n):
        j=(i+1)%n
        f.append((a+i,a+j,a+n+j,a+n+i));m.append(mid)


steel=material('Varangian_Bright_Steel',(.62,.67,.70,1),.83,.32)
darksteel=material('Varangian_Dark_Steel',(.31,.35,.39,1),.76,.42)
wood=material('Varangian_Wood',(.29,.17,.09,1),0,.82)
leather=material('Varangian_Leather',(.30,.15,.08,1),0,.82)
shieldwood=material('Varangian_Shield_Wood',(.36,.20,.11,1),0,.76)


def axe(name,long):
    v,f,m=[],[],[]
    if long:
        tube(v,f,m,(0,0,-.30),(0,0,1.08),.022,2)
        tube(v,f,m,(0,0,-.33),(0,0,-.30),.032,1)
        outline=[(-.03,.79),(.10,.77),(.28,.71),(.42,.61),
                 (.37,.82),(.42,1.04),(.27,.94),(.10,.88),(-.03,.88)]
    else:
        tube(v,f,m,(0,0,-.14),(0,0,.57),.018,2)
        tube(v,f,m,(0,0,-.16),(0,0,-.14),.031,1)
        outline=[(-.02,.37),(.07,.35),(.20,.30),(.31,.23),
                 (.27,.40),(.31,.59),(.20,.53),(.07,.48),(-.02,.48)]
    prism_xz(v,f,m,outline,.027 if long else .023,0)
    return obj_mesh(name,v,f,m,(steel,darksteel,wood))


def sword():
    v,f,m=[],[],[]
    tube(v,f,m,(0,0,-.16),(0,0,.13),.018,2)
    tube(v,f,m,(0,0,-.20),(0,0,-.16),.035,1)
    box(v,f,m,-.14,.14,-.025,.025,.10,.15,1)
    prism_xz(v,f,m,[(-.055,.15),(.055,.15),(.044,.67),(0,.84),(-.044,.67)],.012,0)
    return obj_mesh('Varangian_Sword',v,f,m,(steel,darksteel,leather))


def round_shield(name):
    sides=24;v=[(0,-.065,0),(0,.045,0)];f=[];m=[]
    r=.405
    for y in (-.038,.04):
        for i in range(sides):
            t=2*math.pi*i/sides
            v.append((r*math.sin(t),y,r*math.cos(t)))
    for i in range(sides):
        j=(i+1)%sides
        f.extend(((0,2+i,2+j),(1,2+sides+j,2+sides+i),
                  (2+i,2+sides+i,2+sides+j,2+j)))
        m.extend((0,0,1))
        t=2*math.pi*i/sides;u=2*math.pi*j/sides;a=len(v)
        for radius,angle in ((r-.027,t),(r,t),(r-.027,u),(r,u)):
            v.append((radius*math.sin(angle),-.050,radius*math.cos(angle)))
        f.append((a,a+1,a+3,a+2));m.append(1)
    tube(v,f,m,(0,-.115,0),(0,-.065,0),.105,1)
    return obj_mesh(name,v,f,m,(shieldwood,steel))


for name in ('Byzantine_Right_Hand_Spear','Byzantine_Left_Forearm_Shield',
             'Shield_Leather_Forearm_Band','Shield_Band_lower_Rivet','Shield_Band_upper_Rivet'):
    bpy.data.objects[name].hide_render=bpy.data.objects[name].hide_viewport=True
RIG.animation_data_create().action=None
for pb in RIG.pose.bones:pb.matrix_basis=Matrix.Identity(4)
for name,q in GRIP['digit_pose']['rotation_wxyz'].items():
    RIG.pose.bones[name].rotation_quaternion=Quaternion(q)
    RIG.pose.bones[name[:-1]+'l'].rotation_quaternion=Quaternion((q[0],q[1],-q[2],-q[3]))
bpy.context.view_layer.update()

danish=axe('Varangian_Danish_Axe',True)
sword_obj=sword()
hand_axe=axe('Varangian_One_Hand_Axe',False)
back=round_shield('Varangian_Shield_Back')
held=round_shield('Varangian_Shield_Held')


def local_socket(bone,world,role,description):
    local=(RIG.matrix_world @ RIG.pose.bones[bone].matrix).inverted() @ world
    return {'bone_role':role,'description':description,
            'translation_m':[float(x) for x in local.translation],
            'rotation_wxyz':[float(x) for x in local.to_quaternion()]}


gear=json.loads(GEAR_FILE.read_text('utf8'))
fore=sockets.body_socket_world(RIG,'lowerarm_l',gear['body_sockets']['left_forearm_shield_strap'])
fore.translation+=Vector((.105,-.055,-.015))
frames={'schema_version':1,'units':'meters','quaternion_order':'wxyz',
        'body_sockets':{
          'left_forearm_round_strap':local_socket('lowerarm_l',fore,'left_forearm',
                                                 'Large round shield clear of face.')},
        'prop_sockets':{}}
for item,name in ((danish,'danish_axe_main'),(sword_obj,'sword_main'),
                  (hand_axe,'hand_axe_main'),(back,'shield_back_center'),
                  (held,'shield_held_center')):
    frames['prop_sockets'][name]={'object':item.name,'description':'Local held or sling frame.',
                                 'translation_m':[0,0,0],'rotation_wxyz':[1,0,0,0]}
frames['prop_sockets']['danish_axe_off_grip']={
    'object':danish.name,'description':'Left hand 12 cm up the Danish axe haft.',
    'translation_m':[0,0,.12],'rotation_wxyz':[1,0,0,0]}
path=HERE/'attachment_frames_varangian.json';backup(path)
path.write_text(json.dumps(frames,indent=2),encoding='utf8')
all_frames=gk.load_frames((GEAR_FILE,GRIP_FILE,path),sockets)


def attach(obj,body,prop):sockets.align_by_names(RIG,obj,all_frames,ANATOMY,body,prop)
for item,socket in ((danish,'danish_axe_main'),(sword_obj,'sword_main'),
                    (hand_axe,'hand_axe_main')):
    attach(item,'right_palm_power_grip',socket)
attach(back,'upper_back_shield_sling','shield_back_center')
attach(held,'left_forearm_round_strap','shield_held_center')

ctx=b1.Ctx()
for name,q in GRIP['digit_pose']['rotation_wxyz'].items():
    ctx.finger_pose[name]=Quaternion(q)
    ctx.finger_pose[name[:-1]+'l']=Quaternion((q[0],q[1],-q[2],-q[3]))
posture=b1.capture(RIG)
posture_q={n:q.copy() for n,(q,_loc) in posture.items()}
posture_loc={n:posture[n][1].copy() for n in b1.MOVE}


def donor(lib,clip,times,keep):
    raw,_first,_last=ctx.retarget(lib,clip)
    samples=b1.sample(ctx,raw,times);ref=samples[0]
    return [b1.layer(p,ref,posture_q,keep,posture_loc) for p in samples]


def blend(a,b,t):
    return {n:(a[n][0].slerp(b[n][0],t),a[n][1].lerp(b[n][1],t)) for n in a}


KEEP={'core':.58,'legs':.58,'spine':.62,'neck':.34,'arm_r':.45,'arm_l':.28}
tree=donor('UAL2','TreeChopping_Loop',(0,2,4,6,8,10,12,14,17,12,6,0),KEEP)
step=donor('UAL2','OverhandThrow',(0,1,2,3,4,5,6,7,8,7,4,0),KEEP)
chop_body=[b1.mix({'core':step[i],'legs':step[i],'spine':tree[i],
                   'neck':tree[i],'arm_r':tree[i],'arm_l':tree[i],
                   'rest':tree[i]}) for i in range(12)]
thrust_body=donor('UAL1','Punch_Cross',(0,1,2,3,4,6,8,10,12,10,5,0),KEEP)
hook=donor('UAL2','Melee_Hook',(0,1,2,3,4,6,8,10,12,10,5,0),
           dict(KEEP,core=0.0,legs=0.0,spine=.63,neck=.30,arm_l=0.0))
axe_body=[b1.mix({'core':thrust_body[i],'legs':thrust_body[i],
                  'spine':hook[i],'neck':hook[i],'arm_r':hook[i],
                  'arm_l':thrust_body[i],'rest':hook[i]}) for i in range(12)]


def axe_solver(item):
    arm.PALM=all_frames['body_sockets']['right_palm_power_grip']
    arm.GRIP=all_frames['prop_sockets'][item]
    arm.GRIP_HEIGHT=0.0
    arm.SPEAR=arm.GRIP['object']
    arm.DIGITS={n:Quaternion(q) for n,q in GRIP['digit_pose']['rotation_wxyz'].items()}


def right_target(body,axis,offset):
    b1.apply_pose(ctx,body)
    shoulder=RIG.matrix_world @ RIG.pose.bones['upperarm_r'].head
    return arm.place_spear_line(ctx,body,shoulder+Vector(offset),Vector(axis),
                               shoulder+Vector((-.40,.08,-.16)),
                               cone_deg=8,cone_step=4,
                               rolls=np.arange(-180,180,20),
                               swivels=np.arange(-180,180,12),limit=8.0)


ATTACK_WEIGHTS=(0,.12,.28,.47,.65,.83,1.0,.84,.64,.42,.18,0)
def weapon_arms(body,guard,hit):
    result=[]
    for i,pose in enumerate(body,1):
        row=dict(pose)
        for bone in ('upperarm_r','lowerarm_r'):
            q=guard[bone][0].slerp(hit[bone][0],ATTACK_WEIGHTS[i-1])
            row[bone]=(q,pose[bone][1].copy())
        row['hand_r']=(arm.WRIST_STRAIGHT.copy(),pose['hand_r'][1].copy())
        result.append(row)
    return result


axe_solver('danish_axe_main')
danish_keys={};danish_solve_reports={}
for phase,axis,offset in (
        (1,(.06,-.20,.98),(.10,-.09,-.27)),
        (7,(0,-.99,.12),(.18,-.10,-.12))):
    danish_keys[phase],rep=right_target(chop_body[phase-1],axis,offset)
    danish_solve_reports[phase]={k:v for k,v in rep.items() if k!='spear'}
danish_poses=weapon_arms(chop_body,danish_keys[1],danish_keys[7])

# The left palm follows the shaft's named off-hand frame through the chop.
off=all_frames['prop_sockets']['danish_axe_off_grip']
danish_two=[];left_reports=[]
prev_roll,prev_swivel=None,None
for phase,pose in enumerate(danish_poses,1):
    b1.apply_pose(ctx,pose)
    grip=danish.matrix_world @ arm.L(off)
    shoulder=RIG.matrix_world @ RIG.pose.bones['upperarm_l'].head
    reach=(RIG.pose.bones['lowerarm_l'].head-RIG.pose.bones['upperarm_l'].head).length + \
          (RIG.pose.bones['hand_l'].head-RIG.pose.bones['lowerarm_l'].head).length
    rolls=np.arange(-180,180,15)
    swivels=np.arange(-180,180,15)
    solved,rep=arm.place_hand_on_shaft(
        ctx,pose,'l',grip,shoulder+Vector((.34,.04,-.14)),
        rolls=rolls,swivels=swivels,limit=9.0)
    danish_two.append(solved);left_reports.append(dict(phase=phase,
        target_distance_mm=round((grip.translation-shoulder).length*1000,1),
        arm_reach_mm=round(reach*1000,1),**rep))
    prev_roll,prev_swivel=rep['roll_deg'],rep['swivel_deg']
danish_poses=danish_two


axe_solver('sword_main')
sword_keys={};sword_solve_reports={}
for phase,axis,offset in (
        (1,(0,-.58,.81),(-.12,-.10,-.30)),
        (7,(0,-.99,.12),(-.10,-.40,-.19))):
    sword_keys[phase],rep=right_target(thrust_body[phase-1],axis,offset)
    sword_solve_reports[phase]={k:v for k,v in rep.items() if k!='spear'}
sword_poses=weapon_arms(thrust_body,sword_keys[1],sword_keys[7])


axe_solver('hand_axe_main')
hand_keys={};hand_solve_reports={}
for phase,axis,offset in (
        (1,(0,-.42,.91),(-.13,-.10,-.29)),
        (7,(.47,-.78,-.41),(-.07,-.32,-.22))):
    hand_keys[phase],rep=right_target(axe_body[phase-1],axis,offset)
    hand_solve_reports[phase]={k:v for k,v in rep.items() if k!='spear'}
hand_poses=weapon_arms(axe_body,hand_keys[1],hand_keys[7])


def add_digits(action,frames_key):
    keys={}
    for right,q in GRIP['digit_pose']['rotation_wxyz'].items():
        for name,vals in ((right,q),(right[:-1]+'l',(q[0],q[1],-q[2],-q[3]))):
            base=f'pose.bones["{name}"].rotation_quaternion'
            for i in range(4):keys[(base,i)]=[v for f in frames_key for v in (f,vals[i])]
    ac.replace_keys(action,keys)


actions={'danish_axe':('Varangian_Danish_Axe_Chop',danish_poses,danish),
         'sword_shield':('Varangian_Sword_Shield_Thrust',sword_poses,sword_obj),
         'one_hand_axe':('Varangian_One_Hand_Axe_Swing',hand_poses,hand_axe)}
metrics={}
order0=[1,2,3,4,4,5,6,7,8,9,9,9,10,11,12]
order1=[1,2,3,4,5,6,7,7,7,8,9,10,11,12]
for state,(name,poses,item) in actions.items():
    frames_key=list(range(1,13))
    action=b1.write_action(ctx,name,frames_key,poses);add_digits(action,frames_key)
    moving=sum(max(math.degrees(q.rotation_difference(poses[0][n][0]).angle)
                   for q,_ in (p[n] for p in poses))>.25 for n in b1.BODY)
    step,at=b1.max_step_deg(poses)
    requested=[b1.pose_angle(poses[a-1],poses[b-1])
               for order in (order0,order1) for a,b in zip(order,order[1:])]
    axe_solver({'danish_axe':'danish_axe_main','sword_shield':'sword_main',
                'one_hand_axe':'hand_axe_main'}[state])
    grip=[]
    for phase,pose in enumerate(poses,1):
        b1.apply_pose(ctx,pose)
        grip.append({'phase':phase,'right_wrist_deg':round(arm.wrist_bend(ctx,'r'),2),
                     'knuckle_deg':round(arm.knuckle_angle(ctx,item.matrix_world),2),
                     'left_wrist_deg':round(arm.wrist_bend(ctx,'l'),2)})
    metrics[state]={'action':name,'phases':12,'active_body_bones':moving,
                    'max_phase_step_deg':step,
                    'max_step_after_phase':at+1 if at is not None else None,
                    'max_requested_step_deg':round(max(requested),2),
                    'loop_seam_deg':round(b1.pose_angle(poses[0],poses[-1]),2),
                    'grip_checks':grip}

ac.play(RIG,bpy.data.actions['Varangian_Danish_Axe_Chop']);SCENE.frame_set(1)
back.hide_render=False
held.hide_render=sword_obj.hide_render=hand_axe.hide_render=True
out=HERE/'Varangian_Actions.blend';backup(out)
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
report={'source_blend':'art/outfits/outfit_varangian.blend',
        'motion_sources':{'danish_axe':'UAL2 TreeChopping_Loop + UAL2 OverhandThrow',
                          'sword_shield':'UAL1 Punch_Cross',
                          'one_hand_axe':'UAL1 Punch_Cross + UAL2 Melee_Hook'},
        'carrier':{'variant0_slots':'224-319','variant1_slots':'320-415',
                   'hit_phase':7,'updates_per_entry':3,
                   'variant0_order':order0,'variant1_order':order1},
        'metrics':metrics,'danish_right_solves':danish_solve_reports,
        'danish_left_grip':left_reports,
        'sword_solves':sword_solve_reports,'one_hand_axe_solves':hand_solve_reports}
report_path=HERE/'varangian_report.json';backup(report_path)
report_path.write_text(json.dumps(report,indent=2),encoding='utf8')
print('VARANGIAN',json.dumps({k:{j:v for j,v in data.items() if j!='grip_checks'}
                              for k,data in metrics.items()}))
print('VARANGIAN_LEFT_GRIP',json.dumps(left_reports))
