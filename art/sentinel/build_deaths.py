"""Three Archer deaths and the eight-phase ladder fall with a released bow."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix,Quaternion,Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
import core_common as c

ctx=c.b1.Ctx();assert ctx.uniform
c.ROOT.rotation_euler.z=0
GROUND=.006
KINDS={
    'arrow':{'source':'death_back_arrow','slots':'1176-1367','count':24,'release':3,'direction':(-.54,-.43,0)},
    'forward':{'source':'death_forward','slots':'1368-1559','count':24,'release':3,'direction':(-.54,-.30,0)},
    'back':{'source':'death_back','slots':'1560-1751','count':24,'release':4,'direction':(-.48,.40,0)},
    'ladder':{'source':'death_back','slots':'984-1047','count':8,'release':2,'direction':(-.56,.30,0)}}
guard=c.guard_pose()
idle=bpy.data.actions.get('Sol_Outfit_Idle_UAL2_Upright')
relaxed=c.b1.sample(ctx,idle,[0])[0] if idle else guard


def smooth(t):
    t=max(0.0,min(1.0,t))
    return t*t*(3-2*t)


def load_source(name):
    path=c.ART/'hoplite'/'actions'/'b3'/f'{name}.json'
    data=json.loads(path.read_text('utf8'))
    body=next(iter(data['actions'].values()))
    return [{n:(Quaternion(body['rotation_quaternion'][n][i]),
                Vector(body['location'][n][i]) if n in c.b1.MOVE else Vector((0,0,0)))
             for n in c.b1.BODY} for i in range(24)]


def adapt(kind,spec):
    source=load_source(spec['source'])
    samples=source if kind!='ladder' else [source[i] for i in (0,3,6,9,12,16,20,23)]
    poses=[]
    for i,src in enumerate(samples):
        phase=i+1
        row={n:(q.copy(),loc.copy()) for n,(q,loc) in src.items()}
        body_t=smooth((phase-1)/(5 if kind=='ladder' else 6))
        arm_t=smooth((phase-spec['release'])/(4 if kind=='ladder' else 7))
        for n in c.b1.BODY:
            if c.b1.REGION[n].startswith('arm_'):
                if kind=='ladder':
                    # One smooth tuck as he lets the bow go; the short ladder
                    # block cannot afford the B3 24-frame arm sweep.
                    q=guard[n][0].slerp(relaxed[n][0],smooth((phase-2)/6))
                else:
                    q=guard[n][0].slerp(src[n][0],arm_t)
                if kind in ('arrow','back'):
                    settle=.75*smooth((phase-(5 if kind=='ladder' else 12))/(3 if kind=='ladder' else 10))
                    q=q.slerp(relaxed[n][0],settle)
                row[n]=(q,src[n][1].copy())
            elif body_t<1.0:
                row[n]=(guard[n][0].slerp(src[n][0],body_t),
                        guard[n][1].lerp(src[n][1],body_t))
        poses.append(row)
    poses,floor=c.b1.body_floor(ctx,poses)
    return poses,floor


def clone(obj,name,parent):
    old=bpy.data.objects.get(name)
    if old:bpy.data.objects.remove(old,do_unlink=True)
    copy=obj.copy();copy.data=obj.data.copy();copy.name=name
    bpy.context.scene.collection.objects.link(copy)
    copy.parent=parent;copy.parent_type='OBJECT';copy.parent_bone=''
    copy.matrix_parent_inverse=Matrix.Identity(4)
    copy.rotation_mode='QUATERNION'
    copy.hide_render=True;copy.hide_viewport=False
    return copy


c.b1.apply_pose(ctx,guard)
string_offset=c.BOW.matrix_world.inverted() @ c.STRING.matrix_world
bow=clone(c.BOW,'Sentinel_Death_Bow',c.ROOT)
string=clone(c.STRING,'Sentinel_Death_Bowstring',bow)
string.matrix_basis=string_offset
if string.data.shape_keys:
    keys=string.data.shape_keys
    if keys.animation_data:keys.animation_data.action=None
    for key in keys.key_blocks:
        if key.name!='Basis':key.value=0.0


def make_arrow():
    name='Sentinel_Death_Arrow'
    old=bpy.data.objects.get(name)
    if old:bpy.data.objects.remove(old,do_unlink=True)
    verts=[];faces=[];material_ids=[]
    sides=10;r=.022
    for z in (0.0,1.0):
        verts.extend((r*math.cos(2*math.pi*i/sides),r*math.sin(2*math.pi*i/sides),z) for i in range(sides))
    faces.append(tuple(reversed(range(sides))));material_ids.append(0)
    for i in range(sides):
        j=(i+1)%sides;faces.append((i,j,sides+j,sides+i));material_ids.append(0)
    faces.append(tuple(range(sides,2*sides)));material_ids.append(0)
    for i in range(3):
        theta=2*math.pi*i/3;x,y=math.cos(theta),math.sin(theta)
        a=len(verts)
        verts.extend([(r*x,r*y,.75),((r+.09)*x,(r+.09)*y,.80),
                      ((r+.09)*x,(r+.09)*y,.94),(r*x,r*y,.98)])
        faces.append(tuple(range(a,a+4)));material_ids.append(1)
    mesh=bpy.data.meshes.new(name+'_Mesh');mesh.from_pydata(verts,[],faces);mesh.update()
    wood=bpy.data.materials.get('Sentinel_Death_Arrow_Wood') or bpy.data.materials.new('Sentinel_Death_Arrow_Wood')
    wood.diffuse_color=(.44,.28,.13,1)
    vane=bpy.data.materials.get('Sentinel_Death_Arrow_Vane') or bpy.data.materials.new('Sentinel_Death_Arrow_Vane')
    vane.diffuse_color=(.92,.88,.77,1)
    mesh.materials.append(wood);mesh.materials.append(vane)
    for polygon,mid in zip(mesh.polygons,material_ids):polygon.material_index=mid
    obj=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(obj)
    obj.parent=c.RIG;obj.parent_type='BONE';obj.parent_bone='spine_03';obj.hide_render=True
    return obj


def make_blood():
    name='Sentinel_Death_Blood'
    old=bpy.data.objects.get(name)
    if old:bpy.data.objects.remove(old,do_unlink=True)
    verts=[(0,0,0)]
    for i in range(20):
        a=2*math.pi*i/20;radius=1+.09*math.sin(7*a)+.06*math.cos(11*a)
        verts.append((.37*radius*math.cos(a),.30*radius*math.sin(a),0))
    faces=[(0,i+1,(i+1)%20+1) for i in range(20)]
    mesh=bpy.data.meshes.new(name+'_Mesh');mesh.from_pydata(verts,[],faces);mesh.update()
    red=bpy.data.materials.get('Sentinel_Death_Blood_Red') or bpy.data.materials.new('Sentinel_Death_Blood_Red')
    red.diffuse_color=(.29,.012,.012,1);mesh.materials.append(red)
    obj=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(obj)
    obj.parent=c.ROOT;obj.matrix_parent_inverse=Matrix.Identity(4);obj.hide_render=True
    return obj


arrow=make_arrow();blood=make_blood()


def bottom(obj,m):
    return min((m @ v.co).z for v in obj.data.vertices)


def bow_path(held,direction,release,land):
    start=held[release-1]
    shift=Vector(direction)
    end_q=Vector((0,0,1)).rotation_difference(Vector((-.12,-1,.04)).normalized())
    goal=start.translation+shift;goal.z=0
    end=Matrix.Translation(goal) @ end_q.to_matrix().to_4x4()
    end.translation.z+=GROUND-bottom(bow,end)
    result=[]
    for i,m0 in enumerate(held):
        phase=i+1
        if phase<=release:m=m0.copy()
        else:
            u=min(1.0,(phase-release)/(land-release))
            ease=smooth(u)
            xyz=start.translation.lerp(end.translation,ease)
            xyz.z=start.translation.z+(end.translation.z-start.translation.z)*u*u+.035*math.sin(math.pi*u)
            q=start.to_quaternion().slerp(end_q,ease)
            m=Matrix.Translation(xyz) @ q.to_matrix().to_4x4()
            low=bottom(bow,m)
            if low<GROUND:m.translation.z+=GROUND-low
        result.append(m)
    return result


def write_bow(name,matrices):
    old=bpy.data.actions.get(name)
    if old:bpy.data.actions.remove(old)
    keys={};prev=None
    for frame,world in enumerate(matrices,1):
        local=c.ROOT.matrix_world.inverted() @ world
        q=local.to_quaternion()
        if prev and prev.dot(q)<0:q.negate()
        prev=q.copy()
        for j in range(3):keys.setdefault(('location',j),[]).extend((frame,local.translation[j]))
        for j in range(4):keys.setdefault(('rotation_quaternion',j),[]).extend((frame,q[j]))
    action=c.ac.write_keys(name,bow,keys);action.use_fake_user=True
    return action


def fingers_release(action,release,count):
    keys={}
    for right,raw in c.GRIP['digit_pose']['rotation_wxyz'].items():
        for name,values in ((right,raw),(right[:-1]+'l',(raw[0],raw[1],-raw[2],-raw[3]))):
            start=Quaternion(values);end=Quaternion((1,0,0,0))
            rotations=[start.slerp(end,smooth((frame-release)/(3 if count==8 else 4))) for frame in range(1,count+1)]
            path=f'pose.bones["{name}"].rotation_quaternion'
            for j in range(4):keys[(path,j)]=[v for frame,q in enumerate(rotations,1) for v in (frame,q[j])]
    c.ac.replace_keys(action,keys)


report={'carrier':{'death_facings':8,'death_phases':24,'death_updates_per_entry':3,
                   'death_updates_per_block':81,'ladder_facings':8,'ladder_phases':8,
                   'ladder_updates_per_entry':2,'ladder_final_hold_entries':120,
                   'ladder_display_facing_offset':4},
        'arrow':{'length_m':1.0,'diameter_m':.044},'kinds':{}}
for kind,spec in KINDS.items():
    poses,floor=adapt(kind,spec)
    name='Sentinel_Death_'+kind.capitalize()
    action=c.write_body(ctx,name,poses,close=False)
    fingers_release(action,spec['release'],spec['count'])
    held=[]
    for pose in poses:
        c.b1.apply_pose(ctx,pose)
        held.append(c.BOW.matrix_world.copy())
    land=6 if kind=='ladder' else spec['release']+7
    path=bow_path(held,spec['direction'],spec['release'],land)
    bow_action=name+'_Bow_Fall';write_bow(bow_action,path)
    if kind=='arrow':
        c.b1.apply_pose(ctx,poses[0])
        chest=c.RIG.matrix_world @ c.RIG.pose.bones['spine_03'].head
        tip=chest+Vector((-.06,-.11,.07))
        direction=Vector((-.18,-.95,.27)).normalized()
        arrow.matrix_world=Matrix.Translation(tip) @ Vector((0,0,1)).rotation_difference(direction).to_matrix().to_4x4()
    c.b1.apply_pose(ctx,poses[-1])
    pelvis=c.RIG.matrix_world @ c.RIG.pose.bones['pelvis'].head
    blood_at=[round(pelvis.x,5),round(pelvis.y,5),GROUND+.002]
    metrics=c.body_report(ctx,poses,cyclic=False)
    settled=min(bottom(bow,m) for m in path[land-1:])
    report['kinds'][kind]={'action':name,'source':spec['source'],'slots':spec['slots'],
                           'phases':spec['count'],'bow_action':bow_action,
                           'release_phase':spec['release'],'land_phase':land,
                           'blood_at':blood_at,'body_floor':floor,'metrics':metrics,
                           'bow_lowest_settled_mm':round(settled*1000,1)}
    print('DEATH',kind,json.dumps(report['kinds'][kind]))

c.ac.play(c.RIG,bpy.data.actions['Sentinel_Death_Arrow']);bpy.context.scene.frame_set(1)
for obj in (bow,string,arrow,blood):obj.hide_render=True
out=c.HERE/'deaths_report.json';c.backup(out);out.write_text(json.dumps(report,indent=2),encoding='utf8')
c.save()
