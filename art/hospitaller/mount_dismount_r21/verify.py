"""Fresh-file preservation and sampled finite-transfer measurements, not approval."""
import hashlib
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'shield_pennant_r18'))
import bpy
import numpy as np
from mathutils import Vector
from common import sha
import fit

arguments=sys.argv[sys.argv.index('--')+1:]
source,candidate,out=map(Path,arguments[:3])
build=json.loads(Path(arguments[3]).read_text())


def mesh_digest(obj):
    h=hashlib.sha256()
    for v in obj.data.vertices:
        h.update(np.array(v.co,dtype='<f4').tobytes())
        for g in v.groups:
            h.update(f'{obj.vertex_groups[g.group].name}:{g.weight:.9g};'.encode())
    for poly in obj.data.polygons:
        h.update(np.array(poly.vertices,dtype='<i4').tobytes())
    for uv in obj.data.uv_layers:
        h.update(uv.name.encode())
        for data in uv.data:
            h.update(np.array(data.uv,dtype='<f4').tobytes())
    for attr in obj.data.attributes:
        if attr.name.startswith('.') or attr.data_type not in ('FLOAT_VECTOR','FLOAT_COLOR','FLOAT2'):
            continue
        h.update(attr.name.encode())
        for entry in attr.data:
            value=getattr(entry,'vector',getattr(entry,'color',None))
            if value is not None:
                h.update(np.array(value,dtype='<f4').tobytes())
    if obj.data.shape_keys:
        for key in obj.data.shape_keys.key_blocks:
            h.update(key.name.encode())
            h.update(np.array([v.co for v in key.data],dtype='<f4').tobytes())
    return h.hexdigest()


bpy.ops.wm.open_mainfile(filepath=str(source))
source_meshes={o.name:mesh_digest(o) for o in bpy.data.objects if o.type=='MESH'}
source_rig=bpy.data.objects['Templar']
source_rest={b.name:[list(r) for r in b.matrix_local] for b in source_rig.data.bones}
source_pose={b.name:fit.world(source_rig,b).copy() for b in source_rig.pose.bones}
source_images={i.name:hashlib.sha256(bytes(i.packed_file.data)).hexdigest()
               for i in bpy.data.images if i.packed_file}
source_bank=json.loads(bpy.context.scene['r12_bank'])
source_body=bpy.data.objects[source_bank['copies']['Hospitaller R11 | rider body']]
source_points,source_faces=fit.evaluated(source_body)
source_crossings={shape:len(fit.crossings(*fit.evaluated(bpy.data.objects[name]),source_points,source_faces))
                  for shape,name in source_bank['shields'].items()}
bpy.ops.wm.open_mainfile(filepath=str(candidate))
scene=bpy.context.scene
for obj in scene.objects:
    obj.hide_viewport=False
    obj.hide_set(False)
rig=bpy.data.objects['Templar']
changed=[n for n,h in source_meshes.items() if mesh_digest(bpy.data.objects[n])!=h]
assert set(changed)=={'R14 | fitted shoulder mantle','R14 | fitted back cape'},changed
assert all([list(r) for r in b.matrix_local]==source_rest[b.name] for b in rig.data.bones)
assert all(hashlib.sha256(bytes(bpy.data.images[n].packed_file.data)).hexdigest()==h for n,h in source_images.items())
info=json.loads(scene['r21_motion'])
mount=info['action']=='mount'
shapes=('heater','kite','cataphract_kite_no_boss')
props=[o for o in scene.objects if o.name.startswith('R21 transfer')]
bank=json.loads(scene['r12_bank'])
body=bpy.data.objects[bank['copies']['Hospitaller R11 | rider body']]
body_name=body.name
_,_,regions=fit.body_regions(body)
boards={shape:bpy.data.objects['R21 transfer | '+bank['shields'][shape]] for shape in shapes}
shaft=bpy.data.objects['R21 transfer | Mounted lance shaft']
shaft_coords=sorted((v.co.copy() for v in shaft.data.vertices),key=lambda p:p.z)
shaft_low=sum(shaft_coords[:16],Vector())/16
shaft_high=sum(shaft_coords[16:],Vector())/16
palm_local=Vector(build['lance_stow']['palm_socket_local'])
contacts=[]
mirror=[]
records=[]
frames=np.arange(1,144.25,.5)
for frame in frames:
    scene.frame_set(int(frame),subframe=float(frame%1))
    limbs={}
    for side in ('Left','Right'):
        for upper,lower,distal,kind in (('Arm','ForeArm','Hand','arm'),('UpLeg','Leg','Foot','leg')):
            a,b,c=[rig.pose.bones['mixamorig:'+side+n] for n in (upper,lower,distal)]
            p,e,w=[fit.position(rig,bone) for bone in (a,b,c)]
            limbs[side+' '+kind]=dict(shoulder_or_hip=list(p),elbow_or_knee=list(e),wrist_or_ankle=list(w),
                joint_angle_deg=math.degrees((p-e).angle(w-e)),
                connection_m=max((fit.position(rig,a,True)-e).length,(fit.position(rig,b,True)-w).length),
                wrist_axis_deg=math.degrees((w-e).angle(fit.position(rig,c,True)-w)) if kind=='arm' else None)
    records.append(dict(frame=float(frame),limbs=limbs,
        max_scale_error=max(abs(v-1) for b in rig.pose.bones for v in b.scale)))
    mount_frame=float(frame if mount else 145-frame)
    points,faces=fit.evaluated(body)
    boards_contact={}
    for shape,board in boards.items():
        pairs=fit.crossings(*fit.evaluated(board),points,faces)
        boards_contact[shape]=dict(pairs=len(pairs),regions={name:sum(set(faces[j])<=ids for _,j in pairs)
                                                           for name,ids in regions.items()})
    low,high=[shaft.matrix_world@p for p in (shaft_low,shaft_high)]
    axis=(high-low).normalized()
    palm=fit.world(rig,rig.pose.bones['mixamorig:RightHand'])@palm_local
    palm_distance=((palm-low)-axis*(palm-low).dot(axis)).length
    contacts.append(dict(mount_frame=mount_frame,boards=boards_contact,
        lance_palm_axis_distance_m=palm_distance if mount_frame>=113 else None,
        lance_butt_min_z_m=min((shaft.matrix_world@p).z for p in shaft_coords)))
    mirror.append(dict(frame=float(frame),
        bones={b.name:np.array(fit.world(rig,b)) for b in rig.pose.bones},
        props={p.name:np.array(p.matrix_world) for p in props},
        skirt_eval_time=body.data.shape_keys.eval_time))
    if frame%24==0:
        print('VERIFIED',frame,flush=True)
endpoint=144 if mount else 1
scene.frame_set(endpoint)
endpoint_error=max((fit.world(rig,b).translation-source_pose[b.name].translation).length for b in rig.pose.bones)
endpoint_angle=max(math.degrees(fit.world(rig,b).to_quaternion().rotation_difference(source_pose[b.name].to_quaternion()).angle)
                   for b in rig.pose.bones)
endpoint_points,_=fit.evaluated(body)
assert len(endpoint_points)==len(source_points)
endpoint_mesh_error=max((a-b).length for a,b in zip(endpoint_points,source_points))
source_foot=source_pose['mixamorig:LeftFoot'].translation
planted=[]
for f in range(24,145):
    scene.frame_set(f if mount else 145-f)
    planted.append((fit.position(rig,rig.pose.bones['mixamorig:LeftFoot'])-source_foot).length)
surface=[]
bank=json.loads(scene['r12_bank'])
body=bpy.data.objects[bank['copies']['Hospitaller R11 | rider body']]
for f in (1,24,40,50,59,69,83,101,113,125,132,144):
    scene.frame_set(f if mount else 145-f)
    _,_,regions=fit.body_regions(body)
    points,faces=fit.evaluated(body)
    ground={}
    for side in ('Left','Right'):
        groups={g.index for g in body.vertex_groups if g.name.startswith('mixamorig:'+side) and ('Foot' in g.name or 'Toe' in g.name)}
        ids={v.index for v in body.data.vertices if any(g.group in groups and g.weight>.5 for g in v.groups)}
        assert ids
        ground[side]=min(points[i].z for i in ids)
    sheath=bpy.data.objects['R21 | sheathed longsword carrier']
    shield=bpy.data.objects['R21 transfer | '+bank['shields'][info['look']['shield']]]
    board,board_faces=fit.evaluated(shield)
    horse=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']
    horse_points,horse_faces=fit.evaluated(horse)
    surface.append(dict(mount_frame=f,actual_frame=f if mount else 145-f,sole_min_z_m=ground,
        sheath_min_z_m=min((sheath.matrix_world@v.co).z for v in sheath.data.vertices),
        shield_horse_triangle_pairs=len(fit.crossings(board,board_faces,horse_points,horse_faces)),
        shield_body_triangle_pairs=len(fit.crossings(board,board_faces,points,faces))))
max_connection=max(v['connection_m'] for r in records for v in r['limbs'].values())
assert max_connection<2e-5
assert max(r['max_scale_error'] for r in records)<2e-5
result=dict(state='PROPOSED',candidate_sha256=sha(candidate),source_sha256=sha(source),action=info['action'],
    protected=dict(source_meshes=len(source_meshes),unchanged_source_meshes=len(source_meshes)-len(changed),
        intentional_garment_rebinding=changed,rest_rig_exact=True,packed_images_exact=len(source_images),
        coverage='Mesh coordinates/topology/UV/weights/selected attributes/rest rig/packed image bytes; not semantic material network validation'),
    sample_count=len(records),max_connection_m=max_connection,scale_max_error=max(r['max_scale_error'] for r in records),
    endpoint_max_position_error_m=endpoint_error,endpoint_max_rotation_error_deg=endpoint_angle,
    endpoint_body_mesh_max_error_m=endpoint_mesh_error,
    planted_left_ankle_max_error_m=max(planted),samples=records,surface_samples=surface,
    source_mounted_shield_body_pairs=source_crossings,half_frame_surface_samples=contacts,
    shield_half_frame_summary={s:dict(max_pairs=max(c['boards'][s]['pairs'] for c in contacts),
        frames_with_crossings=sum(c['boards'][s]['pairs']>0 for c in contacts),
        mount_ascent_max_pairs=max(c['boards'][s]['pairs'] for c in contacts if c['mount_frame']<=83)) for s in shapes},
    lance_held_max_palm_axis_distance_m=max(c['lance_palm_axis_distance_m'] for c in contacts if c['lance_palm_axis_distance_m'] is not None),
    lance_min_butt_z_m=min(c['lance_butt_min_z_m'] for c in contacts),
    wrist_axis_max_deg={s:max(r['limbs'][s+' arm']['wrist_axis_deg'] for r in records) for s in ('Left','Right')},
    limitations=['Numerical anatomy diagnostics, not clinical limits or natural-motion certification',
        '287 half-frame shield/body samples for each board, twelve shield/horse samples; not continuous collision guarantee',
        'Containment, fabric/self contact, lance/body/head and full saddle/tack contacts not checked',
        'Initial deterministic garment skin binding, not native cloth physics',
        'No game timing, event or author acceptance'])
if len(arguments)>4:
    print('CHECK_SUMMARY',json.dumps({k:v for k,v in result.items() if k not in ('samples','surface_samples','half_frame_surface_samples')}),flush=True)
    reverse=Path(arguments[4])
    bpy.ops.wm.open_mainfile(filepath=str(reverse))
    reverse_scene=bpy.context.scene
    reverse_rig=bpy.data.objects['Templar']
    errors=[]
    for record in mirror:
        f=145-record['frame']
        reverse_scene.frame_set(int(f),subframe=float(f%1))
        errors.extend(float(np.max(np.abs(np.array(fit.world(reverse_rig,reverse_rig.pose.bones[n]))-matrix))) for n,matrix in record['bones'].items())
        errors.extend(float(np.max(np.abs(np.array(bpy.data.objects[n].matrix_world)-matrix))) for n,matrix in record['props'].items())
        errors.append(abs(bpy.data.objects[body_name].data.shape_keys.eval_time-record['skirt_eval_time']))
    result['reversal']=dict(candidate_sha256=sha(reverse),sample_count=len(mirror),matrix_and_shape_time_max_error=max(errors))
    assert max(errors)<1e-4
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(result,indent=2))
print(json.dumps({k:v for k,v in result.items() if k not in ('samples','surface_samples','half_frame_surface_samples')}))
print('SURFACE',json.dumps(surface))
