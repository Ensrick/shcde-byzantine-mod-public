"""Fresh-open face-only trim, preserved assembly and scoped static contact checks."""
import hashlib
import json
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from tack import selection

cfg=json.loads((here/'settings.json').read_text())
source,candidate,report=map(Path,sys.argv[sys.argv.index('--')+1:][:3])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def evaluated(obj):
    e=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me=e.to_mesh()
    me.calc_loop_triangles()
    points=[e.matrix_world@v.co for v in me.vertices]
    faces=[tuple(t.vertices) for t in me.loop_triangles]
    e.to_mesh_clear()
    return points,faces

def vertices(obj):
    return {'coordinates':[list(v.co) for v in obj.data.vertices],
            'weights':[[(g.group,g.weight) for g in v.groups] for v in obj.data.vertices],
            'groups':[(g.index,g.name) for g in obj.vertex_groups]}

def faces(obj):
    return [{'vertices':list(p.vertices),'material':p.material_index,'smooth':p.use_smooth,
             'uv':{l.name:[list(l.data[i].uv) for i in p.loop_indices] for l in obj.data.uv_layers}}
            for p in obj.data.polygons]

def fingerprint(obj):
    record={'vertices':vertices(obj),'faces':faces(obj),
            'materials':[m.name if m else None for m in obj.data.materials]}
    return hashlib.sha256(json.dumps(record).encode()).hexdigest()

def tree(data):
    return BVHTree.FromPolygons(*data,all_triangles=True)

def snapshot(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    for o in bpy.context.scene.objects:
        if not o.hide_render:
            o.hide_viewport=False
            o.hide_set(False)
    bpy.context.view_layer.update()
    hashes,world,rigs,visible={},{},{},{}
    for o in bpy.context.scene.objects:
        if o.type=='MESH':
            hashes[o.name]=fingerprint(o)
            world[o.name]=np.array(o.matrix_world)
            if not o.hide_render:
                visible[o.name]=evaluated(o)
        elif o.type=='ARMATURE':
            rigs[o.name]={b.name:[np.array(b.matrix),np.array(b.bone.matrix_local),np.array(b.scale)]
                          for b in o.pose.bones}
    return hashes,world,rigs,visible

old,ow,orr,ov=snapshot(source)
tack=bpy.data.objects[cfg['tack_object']]
removed,parts=selection(tack,cfg)
old_vertices=vertices(tack)
old_faces=faces(tack)
expected_faces=[f for f in old_faces if not any(i in removed for i in f['vertices'])]
old_materials=[m.name if m else None for m in tack.data.materials]
rear_name='Crusader R7 | wrapped tail-parted rear cloth'
front_name='Crusader R6 | saddle-tucked forepart and clasped neck'
hood_name='Crusader R5 | plain head cloth hood'
source_tack_contacts={n:len(tree(ov[cfg['tack_object']]).overlap(tree(ov[n])))
                      for n in (rear_name,front_name,hood_name)}

new,nw,nrr,nv=snapshot(candidate)
assert all(new[n]==value for n,value in old.items())
world_delta=max(float(abs(m-nw[n]).max()) for n,m in ow.items())
rig_delta=max(float(abs(a-b).max()) for n,bones in orr.items() for name,values in bones.items()
              for a,b in zip(values,nrr[n][name]))
assert world_delta<1e-6 and rig_delta==0
protected={n:data for n,data in ov.items() if n!=cfg['tack_object']}
assert all(len(points)==len(nv[n][0]) and tri==nv[n][1] for n,(points,tri) in protected.items())
drift=max(max((a-b).length for a,b in zip(points,nv[n][0])) for n,(points,tri) in protected.items())
assert drift<1e-6
assert set(nv)==set(protected)|{cfg['derived_object']}
trimmed=bpy.data.objects[cfg['derived_object']]
assert vertices(trimmed)==old_vertices
assert faces(trimmed)==expected_faces
assert [m.name if m else None for m in trimmed.data.materials]==old_materials
assert not any(i in removed for p in trimmed.data.polygons for i in p.vertices)
assert bpy.data.objects[cfg['tack_object']].hide_render
retained_drift=max((a-b).length for a,b in zip(ov[cfg['tack_object']][0],nv[cfg['derived_object']][0]))
assert retained_drift<1e-6
expected_tri=[f for f in ov[cfg['tack_object']][1] if not any(i in removed for i in f)]
assert expected_tri==nv[cfg['derived_object']][1]

cloth=[front_name,rear_name]
mail=['Crusader R6 | saddle-tucked front split mail hem','Crusader R7 | wrapped rear mail hem']
others=['Kenchoo_Body_CC0_Gaits_PROOF','Naminoff_Gear_01','Crusader R6 | layered saddle underside']
trees={n:tree(nv[n]) for n in cloth+mail+others+[cfg['derived_object'],hood_name]}
contacts={n:{t:len(trees[n].overlap(trees[t])) for t in others} for n in cloth+mail}
linings={n:len(trees[n].overlap(trees[t])) for n,t in zip(cloth,mail)}
assert not any(v for counts in contacts.values() for v in counts.values())
assert not any(linings.values())
retained_tack_contacts={n:len(trees[cfg['derived_object']].overlap(trees[n]))
                        for n in (rear_name,front_name,hood_name)}
assert retained_tack_contacts[rear_name]==0
assert retained_tack_contacts[front_name]<=source_tack_contacts[front_name]
assert retained_tack_contacts[hood_name]<=source_tack_contacts[hood_name]
result={'state':'PROPOSED','source_sha256':sha(source),'candidate_sha256':sha(candidate),
        'source_meshes_exact':len(old),'source_world_delta_m':world_delta,'rig_delta':rig_delta,
        'unrelated_visible_objects':len(protected),'unrelated_evaluated_drift_m':drift,
        'removed_parts':len(parts),'removed_vertices_selected':len(removed),
        'removed_faces':len(old_faces)-len(expected_faces),'retained_faces':len(expected_faces),
        'derived_vertex_coordinates_weights_groups_exact':True,'derived_retained_faces_uv_materials_exact':True,
        'removed_region_rendered_faces':0,'retained_tack_evaluated_drift_m':retained_drift,
        'source_tack_contacts':source_tack_contacts,'retained_tack_contacts':retained_tack_contacts,
        'garment_contacts':contacts,'cloth_lining_contacts':linings,
        'limitations':'Static preservation and scoped triangle crossings only; retained accessory contacts and motion unresolved'}
report.write_text(json.dumps(result,indent=2))
print(json.dumps(result),flush=True)
