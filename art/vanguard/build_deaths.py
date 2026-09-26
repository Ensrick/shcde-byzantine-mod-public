"""Three Skirmisher death blocks with Vanguard gear falling free.

The body samples come from the approved Hoplite B3 falls on the identical
uniform rig; only Vanguard carry arms and its own released props are added.
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix,Quaternion,Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
import core_common as c
import b2_common as b2

HERE=c.HERE
GROUND=0.006
ctx=c.b1.Ctx()
assert ctx.uniform
c.ROOT.rotation_euler.z=0

KINDS={'arrow':{'source':'death_back_arrow','kit':'javelin','slots':'1752-1943'},
       'back':{'source':'death_back','kit':'sword','slots':'1944-2135'},
       'forward':{'source':'death_forward','kit':'sword','slots':'2172-2363'}}


def load_poses(state):
    path=c.ART/'hoplite'/'actions'/'b3'/f'{state}.json'
    data=json.loads(path.read_text('utf8'))
    body=next(iter(data['actions'].values()))
    poses=[]
    for i in range(24):
        poses.append({n:(Quaternion(body['rotation_quaternion'][n][i]),
                         Vector(body['location'][n][i]) if n in c.b1.MOVE else Vector((0,0,0)))
                      for n in c.b1.BODY})
    return poses,data['meta']['checks']


def blend_arms(poses,guard,relaxed,kind):
    out=[]
    for i,pose in enumerate(poses):
        phase=i+1
        t=max(0.0,min(1.0,(phase-1)/7))
        t=t*t*(3-2*t)
        row=dict(pose)
        for n in ('upperarm_r','lowerarm_r','hand_r','upperarm_l','lowerarm_l','hand_l'):
            q=guard[n][0].slerp(pose[n][0],t)
            if kind in ('arrow','back'):
                # Let released arms settle beside the chest instead of rising
                # into the donor's broad, goalpost-like supine pose.
                down=max(0.0,min(1.0,(phase-10)/9))
                down=down*down*(3-2*down)
                q=q.slerp(relaxed[n][0],0.88*down)
            if n=='hand_r' and phase<=6:
                q=b2.WRIST_STRAIGHT.copy()
            row[n]=(q,pose[n][1].copy())
        out.append(row)
    return out


def finger_release(action):
    keys={}
    for n,raw in c.GRIP['digit_pose']['rotation_wxyz'].items():
        a=Quaternion(raw)
        end=Quaternion((1,0,0,0))
        path=f'pose.bones["{n}"].rotation_quaternion'
        values=[]
        for frame in range(1,25):
            t=max(0.0,min(1.0,(frame-5)/4))
            t=t*t*(3-2*t)
            q=a.slerp(end,t)
            values.append(q)
        for j in range(4):
            keys[(path,j)]=[v for f,q in enumerate(values,1) for v in (f,q[j])]
    c.ac.replace_keys(action,keys)


def clone(obj,name):
    prior=bpy.data.objects.get(name)
    if prior:
        bpy.data.objects.remove(prior,do_unlink=True)
    copy=obj.copy()
    copy.data=obj.data.copy()
    copy.name=name
    bpy.context.scene.collection.objects.link(copy)
    copy.parent=c.ROOT
    copy.parent_type='OBJECT'
    copy.matrix_parent_inverse=Matrix.Identity(4)
    copy.rotation_mode='QUATERNION'
    copy.hide_render=True
    copy.hide_viewport=False
    return copy


gear_sources={'shield':c.SHIELD,'sword':c.SWORD,'javelin':c.JAVELIN,
              'spare_b':c.SPARES[1],'spare_c':c.SPARES[2]}
copies={key:clone(obj,'Vanguard_Death_'+key.capitalize()) for key,obj in gear_sources.items()}


def make_arrow():
    name='Vanguard_Death_Arrow'
    old=bpy.data.objects.get(name)
    if old:bpy.data.objects.remove(old,do_unlink=True)
    verts=[];faces=[]
    sides=10;r=0.022;length=1.0
    for z in (0.0,length):
        verts.extend((r*math.cos(2*math.pi*i/sides),r*math.sin(2*math.pi*i/sides),z)
                     for i in range(sides))
    faces.append(tuple(reversed(range(sides))))
    for i in range(sides):
        j=(i+1)%sides
        faces.append((i,j,sides+j,sides+i))
    faces.append(tuple(range(sides,2*sides)))
    for i in range(3):
        theta=2*math.pi*i/3
        x,y=math.cos(theta),math.sin(theta)
        start=len(verts)
        verts.extend([(r*x,r*y,0.74),((r+0.10)*x,(r+0.10)*y,0.80),
                      ((r+0.10)*x,(r+0.10)*y,0.94),(r*x,r*y,0.98)])
        faces.append(tuple(range(start,start+4)))
    mesh=bpy.data.meshes.new(name+'_Mesh')
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    shaft=bpy.data.materials.get('Vanguard_Death_Arrow_Wood') or bpy.data.materials.new('Vanguard_Death_Arrow_Wood')
    shaft.diffuse_color=(0.44,0.27,0.12,1)
    vane=bpy.data.materials.get('Vanguard_Death_Arrow_Vane') or bpy.data.materials.new('Vanguard_Death_Arrow_Vane')
    vane.diffuse_color=(0.88,0.86,0.78,1)
    mesh.materials.append(shaft);mesh.materials.append(vane)
    for poly in mesh.polygons:poly.material_index=1 if poly.index>=sides+2 else 0
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent=c.RIG
    obj.parent_type='BONE'
    obj.parent_bone='spine_03'
    obj.hide_render=True
    return obj


arrow=make_arrow()


def make_blood():
    name='Vanguard_Death_Blood'
    old=bpy.data.objects.get(name)
    if old:bpy.data.objects.remove(old,do_unlink=True)
    verts=[(0,0,0)]
    for i in range(20):
        a=2*math.pi*i/20
        radius=1+0.09*math.sin(7*a)+0.06*math.cos(11*a)
        verts.append((0.39*radius*math.cos(a),0.31*radius*math.sin(a),0))
    faces=[(0,i+1,(i+1)%20+1) for i in range(20)]
    mesh=bpy.data.meshes.new(name+'_Mesh')
    mesh.from_pydata(verts,[],faces);mesh.update()
    mat=bpy.data.materials.get('Vanguard_Death_Blood_Red') or bpy.data.materials.new('Vanguard_Death_Blood_Red')
    mat.diffuse_color=(0.29,0.012,0.012,1)
    mesh.materials.append(mat)
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent=c.ROOT
    obj.matrix_parent_inverse=Matrix.Identity(4)
    obj.hide_render=True
    return obj


blood=make_blood()


def bottom(obj,m):
    return min((m @ v.co).z for v in obj.data.vertices)


def horizontal(key,fan=0):
    if key=='shield':return Vector((0.48,-0.15,0))
    if key=='sword':return Vector((-0.48,-0.12,0))
    if key=='javelin':return Vector((-0.50,-0.18,0))
    return Vector((0.50+0.10*fan,-0.08+0.22*fan,0))


def final_rotation(key,fan=0):
    if key=='shield':return Quaternion((1,0,0),math.radians(90))
    axis=Vector((-0.15*fan,-1,0)).normalized()
    return Vector((0,0,1)).rotation_difference(axis)


def prop_frames(obj,held,key,release,fall_n,fan=0):
    start=held[release-1]
    shift=horizontal(key,fan)
    end_q=final_rotation(key,fan)
    goal=start.translation+shift
    goal.z=0
    end=Matrix.Translation(goal) @ end_q.to_matrix().to_4x4()
    end.translation.z+=GROUND-bottom(obj,end)
    frames=[]
    for i,hold in enumerate(held):
        phase=i+1
        if phase<=release:
            m=hold.copy()
        else:
            u=min(1.0,(phase-release)/fall_n)
            eased=u*u*(3-2*u)
            xy=start.translation.lerp(end.translation,eased)
            xy.z=start.translation.z+(end.translation.z-start.translation.z)*u*u+0.035*math.sin(math.pi*u)
            q=start.to_quaternion().slerp(end_q,eased)
            m=Matrix.Translation(xy) @ q.to_matrix().to_4x4()
            low=bottom(obj,m)
            if low<GROUND:m.translation.z+=GROUND-low
        frames.append(m)
    return frames


def write_object_path(obj,name,world_matrices):
    old=bpy.data.actions.get(name)
    if old:bpy.data.actions.remove(old)
    keys={}
    prev=None
    for frame,world in enumerate(world_matrices,1):
        m=c.ROOT.matrix_world.inverted() @ world
        q=m.to_quaternion()
        if prev and prev.dot(q)<0:q.negate()
        prev=q.copy()
        for j in range(3):keys.setdefault(('location',j),[]).extend((frame,m.translation[j]))
        for j in range(4):keys.setdefault(('rotation_quaternion',j),[]).extend((frame,q[j]))
    action=c.ac.write_keys(name,obj,keys)
    action.use_fake_user=True
    return action


def held_matrices(poses,kit):
    out={key:[] for key in ('shield',('javelin' if kit=='javelin' else 'sword'))}
    if kit=='javelin':
        out['spare_b']=[];out['spare_c']=[]
    for pose in poses:
        c.b1.apply_pose(ctx,pose)
        for key in out:
            if key=='javelin':
                m=c.sockets.body_socket_world(c.RIG,'hand_r',c.PALM)
            else:
                m=gear_sources[key].matrix_world.copy()
            out[key].append(m.copy())
    return out


report={'carrier':{'facings':8,'phases':24,'updates_per_phase':3,
                   'last_phase_extra_entries':3,'total_updates':81},
        'arrow':{'length_m':1.0,'diameter_m':0.044},'kinds':{}}
relaxed=c.b1.sample(ctx,bpy.data.actions['Sol_Outfit_Idle_UAL2_Upright'],[0])[0]
for kind,spec in KINDS.items():
    poses,source_checks=load_poses(spec['source'])
    guard=c.guard_pose(ctx,spec['kit'])
    poses=blend_arms(poses,guard,relaxed,kind)
    poses,floor_check=c.b1.body_floor(ctx,poses)
    name='Vanguard_Death_'+kind.capitalize()
    old=bpy.data.actions.get(name)
    if old:bpy.data.actions.remove(old)
    action=c.b1.write_action(ctx,name,list(range(1,25)),poses)
    finger_release(action)
    held=held_matrices(poses,spec['kit'])
    release={'shield':(2,5),'sword':(6,5),'javelin':(6,5),'spare_b':(3,5),'spare_c':(3,5)}
    gear_paths={}
    floor_mins={}
    for key,matrices in held.items():
        obj=copies[key]
        at,n=release[key]
        path=prop_frames(obj,matrices,key,at,n,fan=-1 if key=='spare_b' else 1)
        action_name=name+'_'+key.capitalize()+'_Fall'
        write_object_path(obj,action_name,path)
        gear_paths[key]=action_name
        floor_mins[key]=round(min(bottom(obj,m) for m in path[at+n-1:])*1000,1)
    c.b1.apply_pose(ctx,poses[0])
    if kind=='arrow':
        chest=c.RIG.matrix_world @ c.RIG.pose.bones['spine_03'].head
        tip=chest+Vector((-0.10,-0.11,0.06))
        direction=Vector((-0.22,-0.93,0.30)).normalized()
        arrow.matrix_world=Matrix.Translation(tip) @ Vector((0,0,1)).rotation_difference(direction).to_matrix().to_4x4()
    c.b1.apply_pose(ctx,poses[-1])
    pelvis=c.RIG.matrix_world @ c.RIG.pose.bones['pelvis'].head
    blood_at=[round(pelvis.x,5),round(pelvis.y,5),GROUND+0.002]
    report['kinds'][kind]={'action':name,'source':'art/hoplite/actions/b3/'+spec['source']+'.json',
                           'kit':spec['kit'],'slots':spec['slots'],'prop_actions':gear_paths,
                           'release_phases':{k:v[0] for k,v in release.items() if k in held},
                           'blood_at':blood_at,'source_body_max_step_deg':source_checks['max_step_deg'][0],
                           'body_max_step_deg':c.b1.max_step_deg(poses)[0],
                           'active_body_bones':c.report_pose(ctx,poses)['active_body_bones'],
                           'body_floor':floor_check,
                           'gear_lowest_settled_mm':floor_mins}
    print('DEATH',kind,json.dumps(report['kinds'][kind]))

c.ac.play(c.RIG,bpy.data.actions['Vanguard_Death_Arrow'])
bpy.context.scene.frame_set(1)
for obj in (*copies.values(),arrow,blood):obj.hide_render=True
out=HERE/'deaths_report.json'
c.backup(out)
out.write_text(json.dumps(report,indent=2),encoding='utf8')
blend=HERE/'Vanguard_Actions.blend'
c.backup(blend)
bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True)
print('SAVED',blend)
