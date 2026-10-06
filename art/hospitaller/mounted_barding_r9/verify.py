"""Fresh-open preservation, iron rotations and sampled emblem surface checks."""
import hashlib
import json
import math
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix,Vector
from mathutils.geometry import barycentric_transform
from mathutils.bvhtree import BVHTree

here=Path(__file__).resolve().parent
cfg=json.loads((here/'settings.json').read_text())
source,candidate,report=map(Path,sys.argv[sys.argv.index('--')+1:][:3])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def vertices(obj):
    return {'coordinates':[list(v.co) for v in obj.data.vertices],
            'weights':[[(g.group,g.weight) for g in v.groups] for v in obj.data.vertices],
            'groups':[(g.index,g.name) for g in obj.vertex_groups]}

def faces(obj):
    return {'faces':[(list(p.vertices),p.material_index,p.use_smooth) for p in obj.data.polygons],
            'uv':{l.name:[list(d.uv) for d in l.data] for l in obj.data.uv_layers},
            'materials':[m.name if m else None for m in obj.data.materials]}

def evaluated(obj):
    e=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me=e.to_mesh()
    me.calc_loop_triangles()
    p=[e.matrix_world@v.co for v in me.vertices]
    f=[tuple(t.vertices) for t in me.loop_triangles]
    e.to_mesh_clear()
    return p,f

def tree(data):
    return BVHTree.FromPolygons(*data,all_triangles=True)

def combined(names):
    p,f=[],[]
    for name in names:
        points,triangles=evaluated(bpy.data.objects[name])
        f.extend(tuple(i+len(p) for i in t) for t in triangles)
        p.extend(points)
    return tree((p,f))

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
            hashes[o.name]=hashlib.sha256(json.dumps((vertices(o),faces(o))).encode()).hexdigest()
            world[o.name]=np.array(o.matrix_world)
            if not o.hide_render:
                visible[o.name]=evaluated(o)
        elif o.type=='ARMATURE':
            rigs[o.name]={b.name:[np.array(b.matrix),np.array(b.bone.matrix_local),np.array(b.scale)]
                          for b in o.pose.bones}
    return hashes,world,rigs,visible

def emblem_probe(obj,spec,kit):
    # Use the actual bound surface without Solidify's duplicate shell, retaining
    # posed coordinates and evaluated loop UVs for each side's texture lookup.
    disabled=[m for m in obj.modifiers if m.type=='SOLIDIFY' and m.show_viewport]
    for m in disabled:
        m.show_viewport=False
    bpy.context.view_layer.update()
    e=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me=e.to_mesh()
    me.calc_loop_triangles()
    points=[e.matrix_world@v.co for v in me.vertices]
    assert len(points)==len(obj.data.vertices)
    layer=me.uv_layers['Emblem UV']
    sides={-1:[],1:[]}
    for t in me.loop_triangles:
        p=[points[i] for i in t.vertices]
        if abs(sum(q.x for q in p)/3)<.12:
            continue
        uv=[Vector((*layer.data[i].uv,0)) for i in t.loops]
        if max(q.x for q in uv)<0 or min(q.x for q in uv)>1 or max(q.y for q in uv)<0 or min(q.y for q in uv)>1:
            continue
        if (uv[1]-uv[0]).cross(uv[2]-uv[0]).length<1e-10:
            continue
        sides[1 if sum(q.x for q in p)>0 else -1].append((uv,p))
    e.to_mesh_clear()
    for m in disabled:
        m.show_viewport=True
    bpy.context.view_layer.update()
    image=next(n.image for m in obj.data.materials for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image)
    pixels=np.array(image.pixels[:],np.float32).reshape(image.size[1],image.size[0],4)
    y,x=np.where(pixels[::4,::4,:3].max(2)>.5)
    samples=[Vector(((int(a)*4+.5)/image.size[0],(int(b)*4+.5)/image.size[1],0)) for a,b in zip(x,y)]
    assert samples
    result={}
    for sign,tris in sides.items():
        assert tris
        uvpoints=[p for uv,world in tris for p in uv]
        uvfaces=[tuple(range(i*3,i*3+3)) for i in range(len(tris))]
        uv_tree=tree((uvpoints,uvfaces))
        misses,occluded=0,0
        missing_uv=[]
        errors,distances=[],[]
        for sample in samples:
            q,n,j,d=uv_tree.ray_cast(sample+Vector((0,0,1)),(0,0,-1),2)
            if q is None:
                misses+=1
                missing_uv.append(list(sample)[:2])
                continue
            uv,p=tris[j]
            world=barycentric_transform(sample,*uv,*p)
            expected_y=spec['center_y_m']+(sample.x-.5)*spec['emblem_size_m']
            expected_z=spec['center_z_m']+(sample.y-.5)*spec['emblem_size_m']
            errors.append(math.hypot(world.y-expected_y,world.z-expected_z))
            distances.append(kit.find_nearest(world)[3])
            hit,n,j,d=kit.ray_cast((sign*2,world.y,world.z),(-sign,0,0),4)
            if hit is not None and sign*hit.x>sign*world.x+1e-4:
                occluded+=1
        assert errors
        result['left' if sign>0 else 'right']={
            'glyph_samples':len(samples),'missing_surface_samples':misses,'kit_occluded_samples':occluded,
            'missing_uv_bounds':None if not missing_uv else [np.array(missing_uv).min(0).tolist(),np.array(missing_uv).max(0).tolist()],
            'maximum_projection_error_m':max(errors),'minimum_kit_distance_m':min(distances)}
    return result

old,ow,orr,ov=snapshot(source)
tack=bpy.data.objects[cfg['tack_source']]
old_tack_vertices=vertices(tack)
old_tack_faces=faces(tack)
old_panel={p['source']:(vertices(bpy.data.objects[p['source']]),faces(bpy.data.objects[p['source']])) for p in cfg['panels']}
kit_names=['Naminoff_Gear_01','Crusader R6 | layered saddle underside',cfg['tack_source']]
kit=combined(kit_names)
iron_specs=json.loads((candidate.parent/'build_receipt.json').read_text())['stirrups']
source_iron_contacts={}
for spec in iron_specs:
    ids=set(spec['indices'])
    iron=tree((ov[cfg['tack_source']][0],[f for f in ov[cfg['tack_source']][1] if set(f)<=ids]))
    source_iron_contacts[spec['side']]={n:len(iron.overlap(tree(ov[n]))) for n in
                                      ['Kenchoo_Body_CC0_Gaits_PROOF','Body']+[p['source'] for p in cfg['panels']]}
baseline_prints={}
for i,p in enumerate(cfg['panels']):
    spec=dict(p,center_y_m=-.52 if i==0 else .325,center_z_m=.95,emblem_size_m=.43)
    baseline_prints[p['source']]=emblem_probe(bpy.data.objects[p['source']],spec,kit)

new,nw,nrr,nv=snapshot(candidate)
assert all(new[n]==v for n,v in old.items())
world_delta=max(float(abs(m-nw[n]).max()) for n,m in ow.items())
rig_delta=max(float(abs(a-b).max()) for n,bones in orr.items() for name,values in bones.items() for a,b in zip(values,nrr[n][name]))
assert world_delta<1e-6 and rig_delta==0
replaced={cfg['tack_source']}|{p['source'] for p in cfg['panels']}
protected={n:d for n,d in ov.items() if n not in replaced}
assert all(len(p)==len(nv[n][0]) and f==nv[n][1] for n,(p,f) in protected.items())
drift=max(max((a-b).length for a,b in zip(p,nv[n][0])) for n,(p,f) in protected.items())
assert drift<1e-6
assert set(nv)==set(protected)|{cfg['tack_candidate']}|{p['candidate'] for p in cfg['panels']}
receipt=json.loads((candidate.parent/'build_receipt.json').read_text())
tack=bpy.data.objects[cfg['tack_candidate']]
new_tack_vertices=vertices(tack)
assert new_tack_vertices['weights']==old_tack_vertices['weights'] and new_tack_vertices['groups']==old_tack_vertices['groups']
assert faces(tack)==old_tack_faces
changed={i for p in receipt['stirrups'] for i in p['indices']}
assert len(changed)==372
untouched_delta=max((Vector(a)-Vector(b)).length for i,(a,b) in enumerate(zip(old_tack_vertices['coordinates'],new_tack_vertices['coordinates'])) if i not in changed)
assert untouched_delta==0
irons={}
for p in receipt['stirrups']:
    pivot=Vector(p['pivot_world'])
    rotation=Matrix.Rotation(math.radians(p['rotation_z_degrees']),3,'Z')
    old_obj=bpy.data.objects[cfg['tack_source']]
    target=[pivot+rotation@(old_obj.matrix_world@Vector(old_tack_vertices['coordinates'][i])-pivot) for i in p['indices']]
    actual=[tack.matrix_world@tack.data.vertices[i].co for i in p['indices']]
    error=max((a-b).length for a,b in zip(target,actual))
    assert error<1e-6
    ids=set(p['indices'])
    iron=tree((nv[cfg['tack_candidate']][0],[f for f in nv[cfg['tack_candidate']][1] if set(f)<=ids]))
    targets=['Kenchoo_Body_CC0_Gaits_PROOF','Body']+[spec['candidate'] for spec in cfg['panels']]
    contacts={n:len(iron.overlap(tree(nv[n]))) for n in targets}
    assert contacts['Kenchoo_Body_CC0_Gaits_PROOF']==0
    assert not any(contacts[spec['candidate']] for spec in cfg['panels'])
    irons[p['side']]={'rotation_z_degrees':p['rotation_z_degrees'],'selected_points':len(ids),
                      'pivot_world':list(pivot),'target_error_m':error,'contacts':contacts,
                      'baseline_contacts':source_iron_contacts[p['side']]}

panels={}
for spec in cfg['panels']:
    obj=bpy.data.objects[spec['candidate']]
    v,f=old_panel[spec['source']]
    assert vertices(obj)==v
    current=faces(obj)
    assert current['faces']==f['faces'] and current['materials']==f['materials']
    assert current['uv']['Fabric UV']==f['uv']['Fabric UV']
    assert len(ov[spec['source']][0])==len(nv[spec['candidate']][0]) and ov[spec['source']][1]==nv[spec['candidate']][1]
    delta=max((a-b).length for a,b in zip(ov[spec['source']][0],nv[spec['candidate']][0]))
    assert delta<1e-6
    panels[spec['candidate']]={'control_geometry_weights_groups_exact':True,'fabric_uv_exact':True,'evaluated_geometry_delta_m':delta}
kit=combined(['Naminoff_Gear_01','Crusader R6 | layered saddle underside',cfg['tack_candidate']])
prints={p['candidate']:emblem_probe(bpy.data.objects[p['candidate']],p,kit) for p in cfg['panels']}
print('EMBLEM PROBES',json.dumps({'baseline':baseline_prints,'candidate':prints}),flush=True)
if not all(m['missing_surface_samples']==0 and m['kit_occluded_samples']==0 for sides in prints.values() for m in sides.values()):
    (candidate.parent/'failed_emblem_probe.json').write_text(json.dumps({'baseline':baseline_prints,'candidate':prints},indent=2))
assert all(m['missing_surface_samples']==0 and m['kit_occluded_samples']==0 and m['maximum_projection_error_m']<1e-6 for sides in prints.values() for m in sides.values())
result={'state':'PROPOSED','source_sha256':sha(source),'candidate_sha256':sha(candidate),
        'source_meshes_exact':len(old),'source_world_delta_m':world_delta,'rig_delta':rig_delta,
        'unrelated_visible_objects':len(protected),'unrelated_evaluated_drift_m':drift,
        'unrotated_tack_points':len(old_tack_vertices['coordinates'])-len(changed),'unrotated_tack_delta_m':untouched_delta,
        'tack_topology_uv_weights_materials_exact':True,'stirrups':irons,'panels':panels,
        'baseline_emblem_samples':baseline_prints,'candidate_emblem_samples':prints,
        'limitations':'Static samples/rig preservation only; boot contact counts reported, not complete enclosure or physical fit; inherited accessory contacts and motion unresolved'}
report.write_text(json.dumps(result,indent=2))
print(json.dumps(result),flush=True)
