"""Correct belt roll and open-palm saddle support on the protected mounting action."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'mounted_posture_r14'))
import fit
import bpy
import numpy as np
from mathutils import Matrix,Quaternion,Vector
from mathutils.bvhtree import BVHTree

p=argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--align-support-wrist',action='store_true')
p.add_argument('--support-front-x',type=float,default=.18)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
assert sha(a.source)=='2509924359e6cc8c6092b0541e691e341a6723619e334d10839f1c0fc82d4148'
a.out.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(a.source))
scene=bpy.context.scene
rig=bpy.data.objects['Templar']
source_action=rig.animation_data.action
source_action.use_fake_user=True
for o in scene.objects:
    o.hide_viewport=False
    o.hide_set(False)
body=bpy.data.objects['R21 | transfer body and dependent drape']
sheath=bpy.data.objects['R21 | sheathed longsword carrier']
assert sheath.parent==rig and sheath.parent_type=='BONE' and sheath.parent_bone=='mixamorig:Hips'
sheath.matrix_basis=sheath.matrix_basis@Matrix.Rotation(math.pi/2,4,'Z')
scene.frame_set(24)
points,faces=fit.evaluated(body)
calibration={}
for side in ('Left','Right'):
    hand=rig.pose.bones['mixamorig:'+side+'Hand']
    inv=fit.world(rig,hand).inverted()
    local=[inv@v for v in points]
    group=body.vertex_groups['R14 REGION '+side+'_hand'].index
    ids={v.index for v in body.data.vertices if any(g.group==group and g.weight>.99 for g in v.groups)}
    pad=[]
    for face in faces:
        if not set(face)<=ids:
            continue
        x,y,z=[local[i] for i in face]
        normal=(y-x).cross(z-x)
        center=(x+y+z)/3
        if normal.length>1e-9 and .05<center.y<.26 and abs(center.x)<.13 and normal.normalized().z>.55:
            pad.append((face,normal.length/2,center,normal.normalized()))
    assert len(pad)>=3,(side,len(pad))
    area=sum(row[1] for row in pad)
    center=sum((row[2]*row[1] for row in pad),Vector())/area
    normal=sum((row[3]*row[1] for row in pad),Vector()).normalized()
    metacarpals=[inv@fit.position(rig,rig.pose.bones['mixamorig:'+side+'Hand'+name+'1'])
        for name in ('Index','Middle','Pinky')]
    long=sum(metacarpals,Vector())/3
    long=(long-normal*long.dot(normal)).normalized()
    width=long.cross(normal).normalized()
    basis=Matrix((width,long,normal)).transposed()
    calibration[side]=dict(center=center,normal=normal,long=long,basis=basis,
        pad_faces=[list(row[0]) for row in pad],region_vertices=len(ids),pad_area_rig_units=area)

obstacles=[]
for name in ('Naminoff_Gear_01','Crusader R6 | layered saddle underside'):
    o=bpy.data.objects[name]
    pts,tris=fit.evaluated(o)
    obstacles.append((name,BVHTree.FromPolygons(pts,tris,all_triangles=True)))

def contact(x,y):
    hits=[]
    for name,tree in obstacles:
        point,normal,face,distance=tree.ray_cast(Vector((x,y,3)),Vector((0,0,-1)),3)
        if point is not None:
            if normal.z<0:
                normal=-normal
            assert normal.z>.25,(name,list(normal))
            hits.append((point.z,point,normal,name,face))
    assert hits,('No saddle surface',x,y)
    _,point,normal,name,face=max(hits,key=lambda row:row[0])
    return dict(point=point,normal=normal,mesh=name,triangle=face)

front=contact(.18,-.30)
end_front=contact(a.support_front_x,-.30)
back=contact(.18,.10)
inboard=contact(.10,-.20)
grid=[]
for x in (.08,.18,.24,.29):
    for y in (-.4,-.3,-.2,0,.1,.2):
        try:
            c=contact(x,y)
            grid.append({k:list(v) if isinstance(v,Vector) else v for k,v in c.items()})
        except AssertionError:
            pass
(a.out/'saddle_contacts.json').write_text(json.dumps(dict(grid=grid,
    selected={name:{k:list(v) if isinstance(v,Vector) else v for k,v in c.items()}
        for name,c in (('front',front),('back',back),('inboard',inboard))}),indent=2))
# Only the rig is needed during endpoint fitting; old cloth/collider keys are large.
for obj in scene.objects:
    if obj.type=='MESH':
        obj.hide_viewport=True
        obj.hide_set(True)

def smooth(lo,hi,f):
    t=np.clip((f-lo)/(hi-lo),0,1)
    return float(t*t*(3-2*t))

def support(side,f):
    if side=='Left':
        patch=contact(.18+(a.support_front_x-.18)*smooth(24,42,f),-.30) if a.align_support_wrist else front
        return patch['point'].copy(),patch['normal'].copy()
    w=smooth(48,64,f)
    point=back['point'].lerp(inboard['point'],w)
    point.z+=.045*math.sin(math.pi*w)
    return point,back['normal'].lerp(inboard['normal'],w).normalized()

scene.frame_set(144)
final_hip_q=fit.world(rig,rig.pose.bones['mixamorig:Hips']).to_quaternion()
bank=json.loads(scene['r12_bank'])
garments={role:bpy.data.objects[bank['copies']['Hospitaller R11 | '+role]] for role in ('shoulder mantle','back cape')}
cloth_after={role:[] for role in garments}
results=[]
last_direction={side:Vector((-1,0,0)) for side in calibration}
last_support_q={}
names=['mixamorig:'+side+part for side in calibration for part in ('Shoulder','Arm','ForeArm','Hand')]+['mixamorig:'+part for part in ('Spine','Spine1','Spine2')]
for f in range(1,145):
    rig.animation_data.action=source_action
    scene.frame_set(f)
    source_chest=fit.world(rig,rig.pose.bones['mixamorig:Spine2']).copy()
    lean=math.radians(22)*smooth(8,24,f)*(1-smooth(69,91,f))
    hip_delta=fit.world(rig,rig.pose.bones['mixamorig:Hips']).to_quaternion()@final_hip_q.inverted()
    lean_axis=hip_delta@Vector((1,0,0))
    for part,portion in (('Spine',.55),('Spine1',.30),('Spine2',.15)):
        spine=rig.pose.bones['mixamorig:'+part]
        fit.set_rotation(rig,spine,Quaternion(lean_axis,lean*portion)@fit.world(rig,spine).to_quaternion())
    chest_delta=fit.world(rig,rig.pose.bones['mixamorig:Spine2'])@source_chest.inverted()
    for role,obj in garments.items():
        assert len(obj.data.shape_keys.key_blocks)==145
        co=np.array([v.co[:] for v in obj.data.shape_keys.key_blocks[f].data])
        clothed=(np.array(chest_delta)@np.column_stack((co,np.ones(len(co)))).T).T[:,:3]
        cloth_after[role].append(clothed.astype(np.float32))
    row=dict(frame=f,extra_lean_degrees=math.degrees(lean),hands={})
    rotations={}
    for side in ('Left','Right'):
        release=(83,91) if side=='Left' else (74,90)
        weight=smooth(8,24,f)*(1-smooth(*release,f))
        hand=rig.pose.bones['mixamorig:'+side+'Hand']
        lower=rig.pose.bones['mixamorig:'+side+'ForeArm']
        source_arm_q={part:rig.pose.bones['mixamorig:'+side+part].rotation_quaternion.copy() for part in ('Arm','ForeArm','Hand')}
        original_q=fit.world(rig,hand).to_quaternion()
        wrist=fit.position(rig,hand)
        elbow=fit.position(rig,lower)
        point,up=support(side,f)
        point+=up*.001
        direction=point-elbow
        direction-=up*direction.dot(up)
        if direction.length<.04:
            direction=last_direction[side]-up*last_direction[side].dot(up)
        direction.normalize()
        last_direction[side]=direction.copy()
        down=-up
        width=direction.cross(down).normalized()
        desired_basis=Matrix((width,direction,down)).transposed()
        desired_q=(desired_basis@calibration[side]['basis'].transposed()).to_quaternion()
        target_q=original_q.slerp(desired_q,weight)
        scale=fit.world(rig,hand).to_scale().x
        desired_wrist=point-desired_q@(calibration[side]['center']*scale)
        record=None
        if weight>0:
            target=wrist.lerp(desired_wrist,weight)
            clavicle=rig.pose.bones['mixamorig:'+side+'Shoulder']
            source_clavicle_q=fit.world(rig,clavicle).to_quaternion()
            upper=rig.pose.bones['mixamorig:'+side+'Arm']
            root=fit.position(rig,clavicle)
            initial_axis=fit.position(rig,clavicle,True)-root
            toward=(target-root).normalized()
            turn=initial_axis.normalized().rotation_difference(toward)
            maximum_turn=math.radians(30)*weight
            reach=sum((fit.position(rig,b,True)-fit.position(rig,b)).length for b in (upper,lower))
            applied=0.0
            if (target-fit.position(rig,upper)).length>reach*.985:
                base_clav=fit.world(rig,clavicle).to_quaternion()
                distance=(target-root).length
                length=initial_axis.length
                cosine=(distance*distance+length*length-(reach*.985)**2)/(2*distance*length)
                required=max(0,turn.angle-math.acos(float(np.clip(cosine,-1,1))))
                applied=min(maximum_turn,required)
                q=Quaternion(turn.axis,applied)
                fit.set_rotation(rig,clavicle,q@base_clav)
            try:
                record=fit.limb(rig,side,'arm',target,elbow)
            except AssertionError as exc:
                upper=rig.pose.bones['mixamorig:'+side+'Arm']
                lengths=[(fit.position(rig,b,True)-fit.position(rig,b)).length for b in (upper,lower)]
                if not a.align_support_wrist:
                    raise AssertionError(dict(frame=f,side=side,target=list(target),
                        shoulder=list(fit.position(rig,upper)),distance_m=(target-fit.position(rig,upper)).length,
                        reach_m=sum(lengths))) from exc
            if record:
                record['clavicle_turn_degrees']=math.degrees(applied)
            axis=(fit.position(rig,lower,True)-fit.position(rig,lower)).normalized()
            current=fit.world(rig,hand).to_quaternion()@calibration[side]['normal']
            desired=target_q@calibration[side]['normal']
            current-=axis*current.dot(axis)
            desired-=axis*desired.dot(axis)
            if min(current.length,desired.length)>1e-5:
                current.normalize();desired.normalize()
                angle=math.atan2(axis.dot(current.cross(desired)),current.dot(desired))
                fit.set_rotation(rig,lower,Quaternion(axis,angle)@fit.world(rig,lower).to_quaternion())
            fit.set_rotation(rig,hand,target_q)
            if a.align_support_wrist:
                # Search the free in-plane palm rotation, refitting the actual
                # native chain for each option. Fixed-point iteration can oscillate.
                base_palm_q=desired_q.copy()
                best=None
                tested=0
                outward=hip_delta@Vector((1 if side=='Left' else -1,0,0))
                guides=[elbow,elbow+outward*.08+Vector((0,0,-.05)),
                    elbow+outward*.15+Vector((0,0,-.10)),
                    elbow+outward*.10+Vector((0,-.10,-.05))]
                def option(degrees,guide):
                    q=Quaternion(up,math.radians(degrees))@base_palm_q
                    target_q=original_q.slerp(q,weight)
                    desired_wrist=point-q@(calibration[side]['center']*scale)
                    target=wrist.lerp(desired_wrist,weight)
                    fit.set_rotation(rig,clavicle,source_clavicle_q)
                    for part,rotation in source_arm_q.items():
                        rig.pose.bones['mixamorig:'+side+part].rotation_quaternion=rotation
                    fit.update()
                    distance=(target-root).length
                    toward=(target-root).normalized()
                    turn=initial_axis.normalized().rotation_difference(toward)
                    length=initial_axis.length
                    cosine=(distance*distance+length*length-(reach*.985)**2)/(2*distance*length)
                    applied=min(maximum_turn,max(0,turn.angle-math.acos(float(np.clip(cosine,-1,1)))))
                    if applied>0:
                        fit.set_rotation(rig,clavicle,Quaternion(turn.axis,applied)@source_clavicle_q)
                    try:
                        record=fit.limb(rig,side,'arm',target,guide)
                    except AssertionError:
                        return None
                    record['clavicle_turn_degrees']=math.degrees(applied)
                    axis=(fit.position(rig,lower,True)-fit.position(rig,lower)).normalized()
                    current=fit.world(rig,hand).to_quaternion()@calibration[side]['normal']
                    desired=target_q@calibration[side]['normal']
                    current-=axis*current.dot(axis);desired-=axis*desired.dot(axis)
                    if min(current.length,desired.length)>1e-5:
                        current.normalize();desired.normalize()
                        angle=math.atan2(axis.dot(current.cross(desired)),current.dot(desired))
                        fit.set_rotation(rig,lower,Quaternion(axis,angle)@fit.world(rig,lower).to_quaternion())
                    fit.set_rotation(rig,hand,target_q)
                    long=(fit.world(rig,hand).to_3x3()@calibration[side]['long']).normalized()
                    bend=math.degrees(axis.angle(long))
                    previous=last_support_q.get(side,target_q)
                    delta=math.degrees(previous.rotation_difference(target_q).angle)
                    delta=min(delta,360-delta)
                    displacement=(fit.position(rig,lower)-elbow).length
                    score=bend*bend+.04*delta*delta+.003*degrees*degrees+500*displacement*displacement
                    if weight==1 and bend>=70:
                        score+=100_000
                    rotations={part:rig.pose.bones['mixamorig:'+side+part].rotation_quaternion.copy() for part in ('Shoulder','Arm','ForeArm','Hand')}
                    return dict(score=score,degrees=degrees,bend=bend,rotations=rotations,record=record,q=target_q,guide=guide)
                for guide in guides:
                    for degrees in range(-180,180,15):
                        candidate_fit=option(degrees,guide);tested+=1
                        if candidate_fit and (best is None or candidate_fit['score']<best['score']):
                            best=candidate_fit
                assert best is not None,(f,side,'No native-length saddle support')
                for offset in (-6,-3,3,6):
                    candidate_fit=option(best['degrees']+offset,best['guide']);tested+=1
                    if candidate_fit and candidate_fit['score']<best['score']:
                        best=candidate_fit
                for part,rotation in best['rotations'].items():
                    rig.pose.bones['mixamorig:'+side+part].rotation_quaternion=rotation
                fit.update()
                record=best['record']
                record['support_palm_rotation_options']=tested
                record['support_wrist_long_axis_degrees']=best['bend']
                record['elbow_guide_offset_m']=list(best['guide']-elbow)
                last_support_q[side]=best['q'].copy()
                if weight==1:
                    assert best['bend']<70,(f,side,'Support wrist',best['bend'])
        achieved=fit.world(rig,hand)@calibration[side]['center']
        normal=(fit.world(rig,hand).to_3x3()@calibration[side]['normal']).normalized()
        row['hands'][side]=dict(weight=weight,target=list(point),normal=list(down),
            palm_error_m=(achieved-point).length,normal_angle_deg=math.degrees(normal.angle(down)),
            limb=record)
    for name in names:
        rotations[name]=list(rig.pose.bones[name].rotation_quaternion)
    results.append((rotations,row))
    if f%24==0:
        print('SUPPORTED',f,flush=True)
new_action=source_action.copy()
new_action.name='R24 | Mount | saddle palms and belt sword'
rig.animation_data.action=new_action
previous={}
for f,(rotations,row) in enumerate(results,1):
    for name,values in rotations.items():
        q=Quaternion(values)
        if name in previous and q.dot(previous[name])<0:
            q.negate()
        previous[name]=q.copy()
        rig.pose.bones[name].rotation_quaternion=q
        rig.pose.bones[name].keyframe_insert('rotation_quaternion',frame=f)
for layer in new_action.layers:
    for strip in layer.strips:
        for bag in strip.channelbags:
            for fc in bag.fcurves:
                for key in fc.keyframe_points:
                    key.interpolation='LINEAR'
for role,original in garments.items():
    obj=original.copy()
    obj.data=original.data.copy()
    scene.collection.objects.link(obj)
    obj.name='R24 chest-carried '+role
    obj.animation_data_clear()
    obj.shape_key_clear()
    for modifier in list(obj.modifiers):
        obj.modifiers.remove(modifier)
    obj.data.vertices.foreach_set('co',cloth_after[role][0].ravel())
    obj.shape_key_add(name='Basis')
    obj.data.shape_keys.use_relative=False
    for frame,co in enumerate(cloth_after[role],1):
        key=obj.shape_key_add(name=f'R24 chest-carried frozen cloth {frame:03d}')
        key.interpolation='KEY_LINEAR'
        key.data.foreach_set('co',co.ravel())
        obj.data.shape_keys.eval_time=key.frame
        obj.data.shape_keys.keyframe_insert('eval_time',frame=frame)
    obj.data.shape_keys.animation_data.action.name='R24 | Mount | chest-carried '+role
    for layer in obj.data.shape_keys.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for key in fc.keyframe_points:
                        key.interpolation='LINEAR'
    original.hide_render=True
    obj.hide_render=False
    bank['copies']['Hospitaller R11 | '+role]=obj.name
scene['r12_bank']=json.dumps(bank)
scene['r24_support']=json.dumps(dict(sheath_roll_degrees=90,extra_lean_maximum_degrees=22,
    cloth='R23 frozen folds carried by chest delta; no new physics',
    support_phases=dict(Left=[24,83],Right=[[24,48],[64,74]])))
scene.frame_set(1)
for obj in scene.objects:
    obj.hide_viewport=False
    obj.hide_set(False)
bpy.context.preferences.filepaths.save_version=0
candidate=a.out/'crusader_mount_support_r24.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
receipt=dict(state='PROPOSED',source_sha256=sha(a.source),candidate_sha256=sha(candidate),frames=[1,144],fps=24,
    support_wrist_alignment=a.align_support_wrist,
    left_support_path=dict(start=front['point'][:],end=end_front['point'][:],shift_frames=[24,42]),
    sheath=dict(parent=rig.name,bone=sheath.parent_bone,roll_degrees=90,blade_axis_and_belt_anchor_preserved=True),
    palms={side:dict(center=list(c['center']),normal=list(c['normal']),long=list(c['long']),
        pad_faces=c['pad_faces'],region_vertices=c['region_vertices']) for side,c in calibration.items()},
    saddle_contacts={name:{k:list(v) if isinstance(v,Vector) else v for k,v in c.items()}
        for name,c in (('front',front),('back',back),('inboard',inboard))},
    samples=[row for _,row in results],limitations=['R23 cloth folds chest-carried without new simulation; known source contact failures remain',
        'Geometric saddle support, not force/dynamic balance simulation','Saved-scene and between-key checks pending'])
(a.out/'build.json').write_text(json.dumps(receipt,indent=2))
print('BUILT',candidate,flush=True)
