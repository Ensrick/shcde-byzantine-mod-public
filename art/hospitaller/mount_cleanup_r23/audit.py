"""Reopen frozen cloth and compare protected data and sampled surface contacts."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'mounted_posture_r14'))
import fit
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

p=argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True)
p.add_argument('--candidate',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--samples',type=Path,required=True)
p.add_argument('--step',type=float,default=1.0)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()


def mesh_digest(obj):
    h=hashlib.sha256()
    h.update(np.array([v.co[:] for v in obj.data.vertices],dtype='<f4').tobytes())
    h.update(json.dumps([[list(p.vertices),p.material_index] for p in obj.data.polygons]).encode())
    for v in obj.data.vertices:
        h.update(json.dumps([(obj.vertex_groups[g.group].name,g.weight) for g in v.groups]).encode())
    for uv in obj.data.uv_layers:
        h.update(uv.name.encode())
        h.update(np.array([x.uv[:] for x in uv.data],dtype='<f4').tobytes())
    if obj.data.shape_keys:
        for k in obj.data.shape_keys.key_blocks:
            h.update(k.name.encode())
            h.update(np.array([v.co[:] for v in k.data],dtype='<f4').tobytes())
    for attr in obj.data.attributes:
        if attr.data_type=='FLOAT_VECTOR' and not attr.name.startswith('.'):
            h.update(attr.name.encode())
            h.update(np.array([d.vector[:] for d in attr.data],dtype='<f4').tobytes())
    h.update(json.dumps([s.material.name if s.material else None for s in obj.material_slots]).encode())
    return h.hexdigest()


def action_digest(action):
    values=[]
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    values.append([fc.data_path,fc.array_index,[(k.co[:],k.interpolation) for k in fc.keyframe_points]])
    return hashlib.sha256(json.dumps(values).encode()).hexdigest()


def enabled_scene():
    for obj in bpy.context.scene.objects:
        obj.hide_viewport=False
        obj.hide_set(False)
    bpy.context.view_layer.update()


def surface(obj):
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=ev.to_mesh()
    mesh.calc_loop_triangles()
    points=[ev.matrix_world @ v.co for v in mesh.vertices]
    triangles=[tuple(t.vertices) for t in mesh.loop_triangles]
    ev.to_mesh_clear()
    return points,triangles,BVHTree.FromPolygons(points,triangles,all_triangles=True)


bpy.ops.wm.open_mainfile(filepath=str(a.source))
enabled_scene()
old_mesh={obj.name:mesh_digest(obj) for obj in bpy.data.objects if obj.type=='MESH'}
old_actions={act.name:action_digest(act) for act in bpy.data.actions}
old_images={i.name:hashlib.sha256(bytes(i.packed_file.data)).hexdigest() for i in bpy.data.images if i.packed_file}
old_rest={b.name:[list(row) for row in b.matrix_local] for b in bpy.data.objects['Templar'].data.bones}
bank=json.loads(bpy.context.scene['r12_bank'])
cloth_sources={role:bank['copies'][f'Hospitaller R11 | {role}'] for role in ('shoulder mantle','back cape')}
bpy.ops.wm.open_mainfile(filepath=str(a.candidate))
enabled_scene()
scene=bpy.context.scene
changed=[name for name,digest in old_mesh.items() if mesh_digest(bpy.data.objects[name])!=digest]
actions_changed=[name for name,digest in old_actions.items() if action_digest(bpy.data.actions[name])!=digest]
assert not changed,changed
assert not actions_changed,actions_changed
assert all([list(row) for row in b.matrix_local]==old_rest[b.name] for b in bpy.data.objects['Templar'].data.bones)
assert all(hashlib.sha256(bytes(bpy.data.images[name].packed_file.data)).hexdigest()==digest for name,digest in old_images.items())
live=[(obj.name,m.name) for obj in scene.objects for m in obj.modifiers if m.type in ('CLOTH','COLLISION') and (m.show_viewport or m.show_render)]
assert not live,live
sample=np.load(a.samples)
bank=json.loads(scene['r12_bank'])
garments={role:bpy.data.objects[bank['copies'][f'Hospitaller R11 | {role}']] for role in cloth_sources}
fixed={}
for role,obj in garments.items():
    original=bpy.data.objects[cloth_sources[role]]
    assert len(obj.data.vertices)==len(original.data.vertices)
    assert [tuple(p.vertices) for p in obj.data.polygons]==[tuple(p.vertices) for p in original.data.polygons]
    assert [s.material.name for s in obj.material_slots]==[s.material.name for s in original.material_slots]
    for original_uv,new_uv in zip(original.data.uv_layers,obj.data.uv_layers):
        assert all(tuple(a.uv)==tuple(b.uv) for a,b in zip(original_uv.data,new_uv.data))
    attr='R21 approved cloth coordinates'
    assert all(tuple(a.vector)==tuple(b.vector) for a,b in zip(original.data.attributes[attr].data,obj.data.attributes[attr].data))
    indices=sample[role+'::embedding_indices']
    weights=sample[role+'::embedding_weights']
    top=29 if role=='shoulder mantle' else 41
    fixed[role]=np.sum(weights*(indices<top),axis=1)>.999
    scene.frame_set(1)
    posed=np.array(surface(obj)[0])
    assert np.max(np.linalg.norm(posed-sample[role+'::display'][0],axis=1))<2e-6
colliders=[obj for obj in scene.objects if obj.type=='MESH' and not obj.hide_render and obj not in garments.values()]
frames=sorted(set([1.0,144.0,*np.arange(1,144,a.step).tolist()]))
rows=[]
proxy_errors=[]
proxies=[obj for obj in scene.objects if obj.type=='MESH' and obj.name.startswith('R23 actual surface collision | ')]
for frame in frames:
    scene.frame_set(int(frame),subframe=float(frame%1))
    cached={o.name:surface(o) for o in colliders}
    for proxy in proxies:
        original_name=proxy.name.removeprefix('R23 actual surface collision | ')
        target=np.array(cached[original_name][0])
        actual=np.array(surface(proxy)[0])
        assert target.shape==actual.shape
        error=float(np.max(np.linalg.norm(target-actual,axis=1)))
        proxy_errors.append(dict(frame=frame,source=original_name,error_m=error))
        assert error<2e-6,(frame,original_name,error)
    cloth={role:surface(o) for role,o in garments.items()}
    for role,(points,triangles,tree) in cloth.items():
        pairs={}
        for name,(target_points,target_faces,target) in cached.items():
            overlaps=fit.crossings(points,triangles,target_points,target_faces)
            if overlaps:
                free=sum(not fixed[role][list(triangles[i])].all() for i,j in overlaps)
                face_ids=set(i for i,j in overlaps)
                area=sum((points[triangles[i][1]]-points[triangles[i][0]]).cross(points[triangles[i][2]]-points[triangles[i][0]]).length/2 for i in face_ids)
                pairs[name]=dict(all=len(overlaps),outside_fixed_collar=free,crossed_triangle_area_m2=area)
        other='back cape' if role=='shoulder mantle' else 'shoulder mantle'
        overlaps=fit.crossings(points,triangles,*cloth[other][:2])
        free=sum(not fixed[role][list(triangles[i])].all() for i,j in overlaps)
        face_ids=set(i for i,j in overlaps)
        area=sum((points[triangles[i][1]]-points[triangles[i][0]]).cross(points[triangles[i][2]]-points[triangles[i][0]]).length/2 for i in face_ids)
        pairs['other garment']=dict(all=len(overlaps),outside_fixed_collar=free,crossed_triangle_area_m2=area)
        p=np.array(points)
        rows.append(dict(frame=frame,garment=role,contacts=pairs,min_z_m=float(p[:,2].min())))
    print('CONTACT_FRAME',frame,flush=True)
report=dict(state='PROPOSED',candidate_sha256=sha(a.candidate),source_sha256=sha(a.source),
    preserved=dict(meshes=len(old_mesh),actions=len(old_actions),packed_images=len(old_images),rest_bones=len(old_rest),
        changed_source_meshes=changed,changed_source_actions=actions_changed,display_topology_uv_material_slots_coordinate_attribute_exact=True),
    frozen=dict(live_simulation_modifiers=live,reopened_first_frame_maximum_error_m=2e-6),
    sampled_contact_frames=frames,contacts=rows,
    actual_collision_copy_check=dict(copies=len(proxies),samples=len(proxy_errors),
        maximum_error_m=max((r['error_m'] for r in proxy_errors),default=None),
        coverage='Saved evaluated source/copy correspondence at contact samples, not arbitrary substep interpolation'),
    limitations=['Sampled triangle crossings only, not continuous containment or signed thickness clearance',
        'Collar crossings classified separately, not certified physically correct sewing',
        'Body motion retained from reviewed draft; clinical joint bounds/dynamic balance not newly certified',
        'No native-size palette/metal/gamestate tests or installation'])
a.out.write_text(json.dumps(report,indent=2))
print('AUDIT',json.dumps({k:v for k,v in report.items() if k!='contacts'}),flush=True)
