"""Saved-scene preservation, hip mounting, palm support and recovery checks."""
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
from mathutils import Vector

p=argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True)
p.add_argument('--candidate',type=Path,required=True)
p.add_argument('--build',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
build=json.loads(a.build.read_text())
frames=np.arange(1,144.01,.5)

def support_reference(side,f):
    first=build['samples'][int(f)-1]['hands'][side]
    second=build['samples'][min(int(f),143)]['hands'][side]
    point=Vector(first['target']).lerp(Vector(second['target']),float(f%1))
    down=Vector(first['normal']).lerp(Vector(second['normal']),float(f%1)).normalized()
    return point,down

def mesh_hash(obj):
    h=hashlib.sha256()
    h.update(np.array([v.co[:] for v in obj.data.vertices],dtype='<f4').tobytes())
    h.update(json.dumps([[list(p.vertices),p.material_index] for p in obj.data.polygons]).encode())
    h.update(json.dumps([[[(obj.vertex_groups[g.group].name,g.weight) for g in v.groups]] for v in obj.data.vertices]).encode())
    for uv in obj.data.uv_layers:
        h.update(np.array([v.uv[:] for v in uv.data],dtype='<f4').tobytes())
    if obj.data.shape_keys:
        for key in obj.data.shape_keys.key_blocks:
            h.update(key.name.encode());h.update(np.array([v.co[:] for v in key.data],dtype='<f4').tobytes())
    for attr in obj.data.attributes:
        if attr.data_type=='FLOAT_VECTOR' and not attr.name.startswith('.'):
            h.update(attr.name.encode());h.update(np.array([v.vector[:] for v in attr.data],dtype='<f4').tobytes())
    h.update(json.dumps([s.material.name if s.material else None for s in obj.material_slots]).encode())
    return h.hexdigest()

def action_hash(act):
    values=[]
    for layer in act.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    values.append([fc.data_path,fc.array_index,[(k.co[:],k.interpolation) for k in fc.keyframe_points]])
    return hashlib.sha256(json.dumps(values).encode()).hexdigest()

def rig_only():
    for obj in bpy.context.scene.objects:
        if obj.type=='MESH' and obj.name!='R21 | sheathed longsword carrier':
            obj.hide_viewport=True;obj.hide_set(True)
    # A hidden carrier stops evaluating its bone parent and leaves stale matrices.
    sheath=bpy.data.objects['R21 | sheathed longsword carrier']
    sheath.hide_viewport=False;sheath.hide_set(False)
    fit.update()

def frame(f):
    bpy.context.scene.frame_set(int(f),subframe=float(f%1))

bpy.ops.wm.open_mainfile(filepath=str(a.source))
rig=bpy.data.objects['Templar']
old_meshes={obj.name:mesh_hash(obj) for obj in bpy.data.objects if obj.type=='MESH'}
old_actions={act.name:action_hash(act) for act in bpy.data.actions}
old_images={i.name:hashlib.sha256(bytes(i.packed_file.data)).hexdigest() for i in bpy.data.images if i.packed_file}
old_rest={bone.name:[list(row) for row in bone.matrix_local] for bone in rig.data.bones}
allowed={f'mixamorig:{side}{part}' for side in ('Left','Right') for part in ('Shoulder','Arm','ForeArm','Hand')}
allowed|={'mixamorig:Spine','mixamorig:Spine1','mixamorig:Spine2'}
rig_only()
old=[]
sheath=bpy.data.objects['R21 | sheathed longsword carrier']
mouth=Vector((0,0,max(v.co.z for v in sheath.data.vertices)))
for f in frames:
    frame(f)
    old.append(dict(bones={b.name:np.array(fit.world(rig,b)) for b in rig.pose.bones},
        basis={b.name:np.array(b.matrix_basis) for b in rig.pose.bones},
        sheath_axis=(sheath.matrix_world.to_3x3()@Vector((0,0,1))).normalized(),
        sheath_mouth=sheath.matrix_world@mouth))
bpy.ops.wm.open_mainfile(filepath=str(a.candidate))
scene=bpy.context.scene
rig=bpy.data.objects['Templar']
assert all(mesh_hash(bpy.data.objects[name])==digest for name,digest in old_meshes.items())
missing_actions=[name for name in old_actions if name not in bpy.data.actions]
assert not missing_actions,missing_actions
assert all(action_hash(bpy.data.actions[name])==digest for name,digest in old_actions.items())
assert all([list(row) for row in b.matrix_local]==old_rest[b.name] for b in rig.data.bones)
assert all(hashlib.sha256(bytes(bpy.data.images[name].packed_file.data)).hexdigest()==digest for name,digest in old_images.items())
live=[(o.name,m.name) for o in scene.objects for m in o.modifiers if m.type in ('CLOTH','COLLISION') and (m.show_viewport or m.show_render)]
assert not live,live
sheath=bpy.data.objects['R21 | sheathed longsword carrier']
assert sheath.parent==rig and sheath.parent_type=='BONE' and sheath.parent_bone=='mixamorig:Hips'
rig_only()
rows=[]
max_protected=max_finger=max_recovery=max_mount=max_axis=max_gap=max_scale=0.0
reference_mount=None
for f,source in zip(frames,old):
    frame(f)
    gap=max(max((fit.position(rig,rig.pose.bones['mixamorig:'+side+first],True)-fit.position(rig,rig.pose.bones['mixamorig:'+side+second])).length
        for first,second in (('Arm','ForeArm'),('ForeArm','Hand'),('UpLeg','Leg'),('Leg','Foot'))) for side in ('Left','Right'))
    max_gap=max(max_gap,gap)
    max_scale=max(max_scale,max(abs(v-1) for b in rig.pose.bones for v in b.scale))
    for b in rig.pose.bones:
        if b.name not in allowed and 'Hand' not in b.name:
            max_protected=max(max_protected,float(np.abs(np.array(fit.world(rig,b))-source['bones'][b.name]).max()) if not any(x in b.name for x in ('Head','Neck')) else float(np.abs(np.array(b.matrix_basis)-source['basis'][b.name]).max()))
        if 'Hand' in b.name and not b.name.endswith('Hand'):
            max_finger=max(max_finger,float(np.abs(np.array(b.matrix_basis)-source['basis'][b.name]).max()))
        if f>=91:
            max_recovery=max(max_recovery,float(np.abs(np.array(fit.world(rig,b))-source['bones'][b.name]).max()))
    hip=fit.world(rig,rig.pose.bones['mixamorig:Hips'])
    mount=hip.inverted()@sheath.matrix_world
    if reference_mount is None:
        reference_mount=np.array(mount)
    max_mount=max(max_mount,float(np.abs(np.array(mount)-reference_mount).max()))
    max_axis=max(max_axis,math.degrees((sheath.matrix_world.to_3x3()@Vector((0,0,1))).normalized().angle(source['sheath_axis'])))
    assert (sheath.matrix_world@mouth-source['sheath_mouth']).length<3e-6
    hands={}
    for side in ('Left','Right'):
        full=(24<=f<=83) if side=='Left' else (24<=f<=48 or 64<=f<=74)
        if not full:
            continue
        hand=rig.pose.bones['mixamorig:'+side+'Hand']
        c=build['palms'][side]
        target,down=support_reference(side,f)
        point=fit.world(rig,hand)@Vector(c['center'])
        normal=(fit.world(rig,hand).to_3x3()@Vector(c['normal'])).normalized()
        lower=rig.pose.bones['mixamorig:'+side+'ForeArm']
        lo=(fit.position(rig,lower,True)-fit.position(rig,lower)).normalized()
        long=(fit.world(rig,hand).to_3x3()@Vector(c['long'])).normalized()
        hands[side]=dict(palm_socket_error_m=(point-target).length,
            normal_angle_degrees=math.degrees(normal.angle(down)),wrist_long_axis_degrees=math.degrees(lo.angle(long)))
    rows.append(dict(frame=float(f),hands=hands))
    if f%24==0:
        print('CHECKED',f,flush=True)
assert max_gap<2e-5 and max_scale<2e-5
assert max_protected<2e-5 and max_finger<2e-5 and max_recovery<2e-5
assert max_mount<2e-5 and max_axis<.05,dict(hip_relative_mount_max_matrix_error=max_mount,blade_axis_max_change_degrees=max_axis)
mesh_samples=[]
body=bpy.data.objects['R21 | transfer body and dependent drape']
body.hide_viewport=False;body.hide_set(False)
for f in (24,34,48,64,69,74,83):
    frame(f)
    pts,_=fit.evaluated(body)
    for side in ('Left','Right'):
        if side=='Right' and f in (34,69,83):
            continue
        c=build['palms'][side]
        centers=[];areas=[];normals=[]
        for face in c['pad_faces']:
            x,y,z=[pts[i] for i in face]
            n=(y-x).cross(z-x)
            centers.append((x+y+z)/3);areas.append(n.length/2);normals.append(n.normalized())
        center=sum((p*w for p,w in zip(centers,areas)),Vector())/sum(areas)
        normal=sum((n*w for n,w in zip(normals,areas)),Vector()).normalized()
        target,down=support_reference(side,f)
        mesh_samples.append(dict(frame=f,side=side,actual_pad_center_error_m=(center-target).length,
            actual_pad_normal_degrees=math.degrees(normal.angle(down)),faces=len(c['pad_faces'])))
report=dict(state='PROPOSED',source_sha256=sha(a.source),candidate_sha256=sha(a.candidate),
    preserved=dict(meshes=len(old_meshes),actions=len(old_actions),packed_images=len(old_images),rest_bones=len(old_rest)),
    frames=len(frames),joint_connection_max_m=max_gap,bone_scale_max_error=max_scale,
    protected_pose_max_matrix_error=max_protected,finger_basis_max_matrix_error=max_finger,
    recovery_all_bones_max_matrix_error=max_recovery,hip_relative_mount_max_matrix_error=max_mount,
    blade_axis_max_change_degrees=max_axis,live_simulation_modifiers=live,palm_samples=rows,actual_pad_samples=mesh_samples,
    limitations=['Palm surface checks are centroid/normal, not full finger/saddle contact or force simulation',
        'Head/neck world position follows torso; their local poses preserved',
        'Known R23 cloth intersections remain; no new comprehensive cloth clearance certificate',
        'No game timing, all-cosmetic-motion variants, sprite export or installation'])
a.out.write_text(json.dumps(report,indent=2))
print('AUDIT',json.dumps({k:v for k,v in report.items() if k not in ('palm_samples','actual_pad_samples')}),flush=True)
