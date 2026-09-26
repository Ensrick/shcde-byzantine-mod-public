"""Three Fire Thrower deaths: natural falls, a released siphon, thick arrow."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix,Quaternion,Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
import core_common as c

ctx=c.b1.Ctx()
assert ctx.uniform
c.ROOT.rotation_euler.z=0
GROUND=0.006
KINDS={'arrow':{'source':'death_back_arrow','slots':'680-871','direction':(-0.82,-0.57,0)},
       'back':{'source':'death_back','slots':'872-1063','direction':(0.91,-0.41,0)},
       'forward':{'source':'death_forward','slots':'1064-1255','direction':(-0.71,0.70,0)}}
guard=c.rest_pose(ctx,16)
idle=c.bpy.data.actions.get('Sol_Outfit_Idle_UAL2_Upright')
relaxed=c.b1.sample(ctx,idle,[0])[0] if idle else guard


def smooth(t):
    t=max(0.0,min(1.0,t))
    return t*t*(3-2*t)


def load_poses(kind):
    path=c.ART/'hoplite'/'actions'/'b3'/f'{kind}.json'
    data=json.loads(path.read_text('utf8'))
    body=next(iter(data['actions'].values()))
    poses=[]
    for i in range(24):
        poses.append({n:(Quaternion(body['rotation_quaternion'][n][i]),
                         Vector(body['location'][n][i]) if n in c.b1.MOVE else Vector((0,0,0)))
                      for n in c.b1.BODY})
    return poses,path


def adapt_arms(poses,kind):
    out=[]
    for i,pose in enumerate(poses):
        phase=i+1
        start=smooth((phase-1)/6)
        # The forward fall gets a dedicated prone arm target below. For the
        # two back falls the neutral arms keep the elbows beside the torso.
        settle=(0.0 if kind=='forward' else 0.84)*smooth((phase-10)/9)
        row=dict(pose)
        for n in ('upperarm_r','lowerarm_r','hand_r','upperarm_l','lowerarm_l','hand_l'):
            q=guard[n][0].slerp(pose[n][0],start)
            q=q.slerp(relaxed[n][0],settle)
            if n=='hand_r' and phase<=4:q=c.b2.WRIST_STRAIGHT.copy()
            row[n]=(q,pose[n][1].copy())
        # Blend the first body frames from the held guard into the B3 fall, so
        # a death entered from standing has no immediate shoulder or leg cut.
        if phase<=4:
            t=smooth((phase-1)/3)
            for n in c.b1.BODY:
                if n in ('upperarm_r','lowerarm_r','hand_r','upperarm_l','lowerarm_l','hand_l'):
                    continue
                row[n]=(guard[n][0].slerp(row[n][0],t),
                        guard[n][1].lerp(row[n][1],t))
        out.append(row)
    return out


def tuck_forward_arms(poses):
    """Fold both arms beside the prone torso, instead of leaving them wide."""
    c.b1.apply_pose(ctx,poses[-1])
    chest=c.RIG.matrix_world @ c.RIG.pose.bones['spine_03'].head
    for side,sign in (('l',1),('r',-1)):
        target=chest+Vector((sign*0.24,0.05,-0.17))
        c.b1.solve_limb(ctx,c.b1.ARMS[side],target,
                        bend_hint=Vector((sign,0,-0.2)))
    tucked=c.b1.capture(c.RIG)
    start=poses[11]
    out=[]
    for phase,pose in enumerate(poses,1):
        weight=smooth((phase-12)/10)
        row=dict(pose)
        if phase>12:
            for side in 'lr':
                for n in c.b1.ARMS[side]:
                    row[n]=(start[n][0].slerp(tucked[n][0],weight),pose[n][1].copy())
        out.append(row)
    return out


def ease_left_release(poses):
    """Unwrap the support arm from its phase-4 grip over four frames."""
    held=poses[3];free=poses[7]
    for phase in (5,6,7):
        t=smooth((phase-4)/4)
        row=dict(poses[phase-1])
        for n in c.b1.ARMS['l']:
            row[n]=(held[n][0].slerp(free[n][0],t),row[n][1].copy())
        poses[phase-1]=row
    return poses


def finger_release(action):
    keys={}
    for n,raw in c.GRIP['digit_pose']['rotation_wxyz'].items():
        a=Quaternion(raw);end=Quaternion((1,0,0,0))
        path=f'pose.bones["{n}"].rotation_quaternion'
        values=[a.slerp(end,smooth((frame-4)/4)) for frame in range(1,25)]
        for j in range(4):
            keys[(path,j)]=[v for frame,q in enumerate(values,1) for v in (frame,q[j])]
    c.ac.replace_keys(action,keys)


def clone_siphon():
    name='Fire_Siphoner_Death_Siphon'
    old=bpy.data.objects.get(name)
    if old:bpy.data.objects.remove(old,do_unlink=True)
    obj=c.SIPHON.copy();obj.data=c.SIPHON.data.copy();obj.name=name
    bpy.context.scene.collection.objects.link(obj)
    obj.parent=c.ROOT;obj.parent_type='OBJECT';obj.parent_bone=''
    obj.matrix_parent_inverse=Matrix.Identity(4)
    obj.rotation_mode='QUATERNION'
    obj.hide_render=True;obj.hide_viewport=False
    return obj


prop=clone_siphon()


def make_arrow():
    name='Fire_Siphoner_Death_Arrow_Prop'
    old=bpy.data.objects.get(name)
    if old:bpy.data.objects.remove(old,do_unlink=True)
    verts=[];faces=[];materials=[]
    sides=10;r=0.022;length=1.0
    for z in (0.0,length):
        verts.extend((r*math.cos(2*math.pi*i/sides),r*math.sin(2*math.pi*i/sides),z)
                     for i in range(sides))
    faces.append(tuple(reversed(range(sides))));materials.append(0)
    for i in range(sides):
        j=(i+1)%sides
        faces.append((i,j,sides+j,sides+i));materials.append(0)
    faces.append(tuple(range(sides,2*sides)));materials.append(0)
    for i in range(3):
        theta=2*math.pi*i/3
        x,y=math.cos(theta),math.sin(theta)
        start=len(verts)
        verts.extend([(r*x,r*y,0.75),((r+0.08)*x,(r+0.08)*y,0.80),
                      ((r+0.08)*x,(r+0.08)*y,0.94),(r*x,r*y,0.98)])
        faces.append(tuple(range(start,start+4)));materials.append(1)
    mesh=bpy.data.meshes.new(name+'_Mesh');mesh.from_pydata(verts,[],faces);mesh.update()
    wood=bpy.data.materials.get('Fire_Death_Arrow_Wood') or bpy.data.materials.new('Fire_Death_Arrow_Wood')
    wood.diffuse_color=(0.45,0.29,0.14,1)
    vane=bpy.data.materials.get('Fire_Death_Arrow_Vane') or bpy.data.materials.new('Fire_Death_Arrow_Vane')
    vane.diffuse_color=(0.91,0.88,0.78,1)
    mesh.materials.append(wood);mesh.materials.append(vane)
    for polygon,mi in zip(mesh.polygons,materials):polygon.material_index=mi
    obj=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(obj)
    obj.parent=c.RIG;obj.parent_type='BONE';obj.parent_bone='spine_03'
    obj.hide_render=True
    return obj


arrow=make_arrow()


def make_blood():
    name='Fire_Siphoner_Death_Blood'
    old=bpy.data.objects.get(name)
    if old:bpy.data.objects.remove(old,do_unlink=True)
    verts=[(0,0,0)]
    for i in range(20):
        a=2*math.pi*i/20
        radius=1+0.09*math.sin(7*a)+0.06*math.cos(11*a)
        verts.append((0.39*radius*math.cos(a),0.31*radius*math.sin(a),0))
    faces=[(0,i+1,(i+1)%20+1) for i in range(20)]
    mesh=bpy.data.meshes.new(name+'_Mesh');mesh.from_pydata(verts,[],faces);mesh.update()
    red=bpy.data.materials.get('Fire_Death_Blood_Red') or bpy.data.materials.new('Fire_Death_Blood_Red')
    red.diffuse_color=(0.29,0.012,0.012,1)
    mesh.materials.append(red)
    obj=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(obj)
    obj.parent=c.ROOT;obj.matrix_parent_inverse=Matrix.Identity(4)
    obj.hide_render=True
    return obj


blood=make_blood()


def bottom(obj,m):
    return min((m @ v.co).z for v in obj.data.vertices)


def fall_path(held,direction,release=4,fall_n=8):
    start=held[release-1]
    heading=Vector(direction).normalized()
    end_q=Vector((0,0,1)).rotation_difference(heading)
    goal=start.translation+Vector((0.56*heading.x,0.44*heading.y,0))
    goal.z=0
    end=Matrix.Translation(goal) @ end_q.to_matrix().to_4x4()
    end.translation.z+=GROUND-bottom(prop,end)
    frames=[]
    for i,holding in enumerate(held):
        phase=i+1
        if phase<=release:
            m=holding.copy()
        else:
            u=min(1.0,(phase-release)/fall_n)
            eased=smooth(u)
            xyz=start.translation.lerp(end.translation,eased)
            xyz.z=start.translation.z+(end.translation.z-start.translation.z)*u*u+0.045*math.sin(math.pi*u)
            q=start.to_quaternion().slerp(end_q,eased)
            m=Matrix.Translation(xyz) @ q.to_matrix().to_4x4()
            low=bottom(prop,m)
            if low<GROUND:m.translation.z+=GROUND-low
            if phase>release+fall_n and phase<release+fall_n+4:
                bounce=0.013*math.sin(math.pi*(phase-release-fall_n)/4)
                m.translation.z+=bounce
        frames.append(m)
    return frames


def write_prop(name,world_matrices):
    old=bpy.data.actions.get(name)
    if old:bpy.data.actions.remove(old)
    keys={};prev=None
    for frame,world in enumerate(world_matrices,1):
        local=c.ROOT.matrix_world.inverted() @ world
        q=local.to_quaternion()
        if prev and prev.dot(q)<0:q.negate()
        prev=q.copy()
        for j in range(3):keys.setdefault(('location',j),[]).extend((frame,local.translation[j]))
        for j in range(4):keys.setdefault(('rotation_quaternion',j),[]).extend((frame,q[j]))
    action=c.ac.write_keys(name,prop,keys)
    action.use_fake_user=True
    return action


report={'carrier':{'facings':8,'phases':24,'updates_per_entry':3,
                   'phase_24_extra_entries':59,'updates_per_block':249},
        'arrow':{'length_m':1.0,'diameter_m':0.044},'kinds':{}}
for kind,spec in KINDS.items():
    poses,source=load_poses(spec['source'])
    poses=adapt_arms(poses,kind)
    if kind=='forward':poses=tuck_forward_arms(poses)
    poses,_floor_before_release=c.b1.body_floor(ctx,poses)
    first,first_reports=c.solve_left(ctx,poses[:4],cyclic=False)
    poses[:4]=first
    poses=ease_left_release(poses)
    poses,floor=c.b1.body_floor(ctx,poses)
    name='Fire_Siphoner_Death_'+kind.capitalize()
    old=bpy.data.actions.get(name)
    if old:bpy.data.actions.remove(old)
    action=c.b1.write_action(ctx,name,list(range(1,25)),poses)
    finger_release(action)
    held=[]
    for pose in poses:
        c.b1.apply_pose(ctx,pose)
        held.append(c.SIPHON.matrix_world.copy())
    prop_path=fall_path(held,spec['direction'])
    prop_action=name+'_Siphon_Fall'
    write_prop(prop_action,prop_path)
    if kind=='arrow':
        c.b1.apply_pose(ctx,poses[0])
        chest=c.RIG.matrix_world @ c.RIG.pose.bones['spine_03'].head
        tip=chest+Vector((-0.10,-0.12,0.06))
        direction=Vector((-0.22,-0.93,0.30)).normalized()
        arrow.matrix_world=Matrix.Translation(tip) @ Vector((0,0,1)).rotation_difference(direction).to_matrix().to_4x4()
    c.b1.apply_pose(ctx,poses[-1])
    pelvis=c.RIG.matrix_world @ c.RIG.pose.bones['pelvis'].head
    blood_at=[round(pelvis.x,5),round(pelvis.y,5),GROUND+0.002]
    settled=min(bottom(prop,m) for m in prop_path[11:])
    early_grip=c.grip_report(ctx,poses[:4])
    active=sum(max(math.degrees(poses[0][n][0].rotation_difference(p[n][0]).angle)
                   for p in poses)>0.5 for n in c.b1.BODY)
    report['kinds'][kind]={'action':name,'source':str(source.relative_to(c.ART)),
                           'slots':spec['slots'],'prop_action':prop_action,
                           'release_phase':4,'land_phase':12,'blood_at':blood_at,
                           'active_body_bones':active,
                           'body_max_step_deg':c.b1.max_step_deg(poses)[0],
                           'body_floor':floor,'held_grip':early_grip,
                           'prop_lowest_settled_mm':round(settled*1000,1)}
    print('DEATH',kind,json.dumps(report['kinds'][kind]))

c.ac.play(c.RIG,bpy.data.actions['Fire_Siphoner_Death_Arrow'])
bpy.context.scene.frame_set(1)
for obj in (prop,arrow,blood):obj.hide_render=True
out=c.HERE/'deaths_report.json';c.backup(out)
out.write_text(json.dumps(report,indent=2),encoding='utf8')
c.save_blend()
