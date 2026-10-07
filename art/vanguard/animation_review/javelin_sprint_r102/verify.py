"""Reopen the equipped sprint; check untouched body keys, original meshes and haft clearance."""
import bpy, json, hashlib, sys, math
from pathlib import Path
import numpy as np
from mathutils import Matrix, Vector, Quaternion
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
sys.path.insert(0,str(ROOT/'art/tools'));import anim_cookbook as ac
m=json.loads((HERE/'manifest.json').read_text());original=json.loads((HERE.parent/'sprint_guard_r92/manifest.json').read_text())
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==m['sha256']
rig=bpy.data.objects[m['rig']];scene=bpy.context.scene
current=rig.animation_data.action;assert current.name==m['action']
with bpy.data.libraries.load(m['source_scene'],link=False) as (src,dst):dst.actions=[m['action']]
donor=dst.actions[0]

def curves(a):
    result={}
    for c in ac.channelbag(a).fcurves:
        values=[]
        for attr in ('co','handle_left','handle_right'):
            arr=np.empty(len(c.keyframe_points)*2,dtype=np.float32);c.keyframe_points.foreach_get(attr,arr);values.append(arr.tobytes())
        result[c.data_path,c.array_index]=(c.extrapolation,values,[(p.interpolation,p.easing,p.handle_left_type,p.handle_right_type) for p in c.keyframe_points])
    return result
assert curves(current)==curves(donor),'Approved body animation changed'

def geometry(o):
    data={'v':[list(v.co) for v in o.data.vertices],
          'f':[list(p.vertices) for p in o.data.polygons],
          'm':[p.material_index for p in o.data.polygons],
          'slots':[m.name for m in o.data.materials],
          'uv':[[list(d.uv) for d in layer.data] for layer in o.data.uv_layers],
          'weights':[[(g.group,round(g.weight,7)) for g in v.groups] for v in o.data.vertices]}
    return hashlib.sha256(json.dumps(data,separators=(',',':')).encode()).hexdigest()
for name,want in original['geometry'].items():assert geometry(bpy.data.objects[name])==want,name

def world_tree(o,exclude_hands=False):
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh();mesh.calc_loop_triangles()
    vv=[ev.matrix_world@v.co for v in mesh.vertices]
    ids=set()
    if exclude_hands:
        groups={g.index for g in o.vertex_groups if g.name.startswith(('hand_','index_','middle_','ring_','pinky_','thumb_'))}
        ids={v.index for v in mesh.vertices if sum(g.weight for g in v.groups if g.group in groups)>.7}
    tt=[list(t.vertices) for t in mesh.loop_triangles if not any(i in ids for i in t.vertices)]
    ev.to_mesh_clear();return BVHTree.FromPolygons(vv,tt,all_triangles=True),len(tt)

def fist(side):
    ps=rig.pose.bones
    p=[ps[f'{n}_0{i}_{side}'].head.copy() for n in ('index','middle','ring','pinky') for i in (1,2,3)]
    p += [ps[f'{n}_03_{side}'].tail.copy() for n in ('index','middle','ring','pinky')]
    return rig.matrix_world@(sum(p,Vector())/len(p))

targets=['Male_Peasant_Feet','Male_Peasant_Legs','Male_Peasant_Arms','Vanguard_War_Helmet',
         'Vanguard_Fantasy_Scale_Torso_Skirt_R17','Byzantine_Padded_Sleeve_L','Byzantine_Padded_Sleeve_R',
         'Vanguard_Leather_Scale_Arms_R24_L','Vanguard_Leather_Scale_Arms_R24_R','Vanguard_Kite_Shield']
assert all(n in bpy.data.objects for n in targets)
hidden_targets=[n for n in targets if bpy.data.objects[n].hide_render]
targets=[n for n in targets if not bpy.data.objects[n].hide_render]
assert not bpy.data.objects['Vanguard_Sword_Sheathed'].hide_render
assert bpy.data.objects['Vanguard_Sword'].hide_render
samples=[];hits=[];minfloor=1e9;maxmount=0;maxfinger=0;maxgrip={k:0. for k in m['mounts']};coverage={}
for i in range(81):
    f=1+i*.5;scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
    body={}
    for name in targets:
        body[name],coverage[name]=world_tree(bpy.data.objects[name],name=='Male_Peasant_Arms')
    props={}
    for key,entry in m['mounts'].items():
        o=bpy.data.objects[entry['object']];props[key],coverage[entry['object']]=world_tree(o)
        bone=rig.pose.bones[entry['bone']];want=rig.matrix_world@bone.matrix@Matrix(entry['hand_relative'])
        maxmount=max(maxmount,max(abs(a-b) for ra,rb in zip(o.matrix_world,want) for a,b in zip(ra,rb)))
        v,_=ac.world_mesh(o);minfloor=min(minfloor,float(v[:,2].min()))
        co=np.array([list(v.co) for v in o.data.vertices]);xy=co[:,:2].mean(axis=0)
        origin=o.matrix_world@Vector((float(xy[0]),float(xy[1]),0));axis=o.matrix_world.to_3x3().col[2].normalized()
        palm=fist('r' if key=='javelin' else 'l');p=palm-origin
        maxgrip[key]=max(maxgrip[key],(p-axis*p.dot(axis)).length)
    framehits={}
    for key,tree in props.items():
        for name,bt in body.items():
            pairs=tree.overlap(bt)
            if pairs:framehits[key+'/'+name]=len(pairs)
    keys=list(props)
    for j,k in enumerate(keys):
        for other in keys[j+1:]:
            pairs=props[k].overlap(props[other])
            if pairs:framehits[k+'/'+other]=len(pairs)
    if framehits:hits.append(dict(frame=f,hits=framehits))
    for n,q in original['fingers'].items():
        maxfinger=max(maxfinger,max(abs(a-b) for a,b in zip(rig.pose.bones[n].rotation_quaternion,q)))
    if i%40==0:print('## R102 checked',f,'contact frames so far',len(hits),flush=True)
    samples.append(dict(frame=f,hits=framehits))
assert all(v>0 for v in coverage.values())
result=dict(sha256=m['sha256'],source_body_curve_equality=True,source_mesh_hashes_matched=len(original['geometry']),
            samples=81,minimum_haft_floor_m=minfloor,max_bone_mount_matrix_error=maxmount,
            original_finger_component_error=maxfinger,palm_to_shaft_max_distance_m=maxgrip,
            checked_triangle_counts=coverage,hidden_targets_excluded=hidden_targets,contact_hit_frames=hits,rows=samples,
            scope='Original R92 complete body keys/handles exact, mesh/UV/weight/material-slot hashes exact. Actual equipped shaft surfaces vs named body meshes, both sleeves, shield and one another at half frames; intentionally gripping hand/finger triangles excluded from bare-arm target. Surface intersections only; no universal anatomy or continuous/containment certification. Fist-centre line distances are diagnostics, not human approval.')
(HERE/'saved_checks.json').write_text(json.dumps(result,indent=2)+'\n')
assert minfloor>.05 and maxmount<2e-5 and maxfinger<1e-5
assert not hits,hits[:5]
print('## R102 complete saved sprint checked; floor',minfloor,'source motion and original fists preserved',flush=True)
