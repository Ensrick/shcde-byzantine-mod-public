"""Actual649 goals + actual initial2mm shell against a helmet-only core."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(sys.argv[-1]);d=np.load(folder/'source_cloud.npz');h=np.load(folder/'core_geometry.npz')
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==json.loads((folder/'source_cloud.json').read_text())['source_sha256']
v=h['vertices'];faces=h['faces'];planes=h['planes'];bad=[];minimum=1e9
for step in range(649):
    matrix=d['matrices'][step];world=(matrix@np.column_stack([v,np.ones(len(v))]).T).T[:,:3]
    tree=BVHTree.FromPolygons(world.tolist(),faces.tolist(),all_triangles=True)
    targets=d['targets'][step];local=(np.linalg.inv(matrix)@np.column_stack([targets,np.ones(len(targets))]).T).T[:,:3]
    inside=(local@planes[:,:3].T+planes[:,3]).max(1)<=1e-7
    for j,index in enumerate(d['pins']):
        distance=float(tree.find_nearest(Vector(targets[j]))[3]);minimum=min(minimum,distance)
        if distance<.0055 or inside[j]:bad.append(dict(frame=120+step/2,index=int(index),distance=distance,inside=bool(inside[j])))
    if step%100==0:print('## Helmet core target audit',step,'unsafe',len(bad),flush=True)
for ob in bpy.context.scene.objects:
    for m in ob.modifiers:
        if m.type=='CLOTH':m.show_viewport=False
bpy.context.scene.frame_set(120);bpy.context.view_layer.update();guard=bpy.data.objects['R14 thin helmet guard']
new=bpy.data.meshes.new('R14 helmet convex core input proof')
# Positive world winding even when the retained parent matrix is mirrored.
if guard.matrix_world.to_3x3().determinant()<0:faces=faces[:,[0,2,1]]
new.from_pydata(v.tolist(),[],faces.tolist());new.update();guard.data=new
cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];rest=cloth.data.shape_keys.key_blocks['Fixed connected fabric rest']
mesh=cloth.data.copy();ob=bpy.data.objects.new('R14 helmet core initial shell proof',mesh);bpy.context.scene.collection.objects.link(ob)
ob.shape_key_clear();ob.matrix_world=cloth.matrix_world.copy();ob.hide_render=True
mesh.vertices.foreach_set('co',np.array([tuple(p.co) for p in rest.data]).ravel());mesh.update()
shell=ob.modifiers.new('Actual2mm shell','SOLIDIFY');shell.thickness=.002;shell.offset=0;bpy.context.view_layer.update()
tree=gk.world_bvh(ob);protected=[x for x in bpy.context.scene.objects if x.type=='MESH' and (not x.hide_render or x.name=='R14 thin helmet guard') and x.name not in ['Lord_R11_Continuous_Cloak','Lord_R14_Unified_Native_Cloth']]
hits={x.name:len(tree.overlap(gk.world_bvh(x))) for x in protected if len(x.data.vertices)};hits={n:k for n,k in hits.items() if k}
q,_=gk.world_mesh(ob);local=(np.linalg.inv(np.array(guard.matrix_world))@np.column_stack([q,np.ones(len(q))]).T).T[:,:3]
contained=np.flatnonzero((local@planes[:,:3].T+planes[:,3]).max(1)<-1e-7).tolist()
receipt=dict(samples=649,pins=120,minimum_target_distance_m=minimum,required_margin_m=.0055,unsafe_goals=bad,
 initial2mm_shell_contacts=hits,initial_shell_inside_core=contained,pass_input=not bad and not hits and not contained,
 geometry_sha256=hashlib.sha256((folder/'core_geometry.npz').read_bytes()).hexdigest(),physics=False,original_file_saved=False,
 scope='Independent helmet-only convex core. Complete nominal-goal and initial-shell gates only; no simulation or visual approval.')
(folder/'preflight.json').write_text(json.dumps(receipt,indent=2))
print('## Helmet core input result',receipt['pass_input'],'unsafe',len(bad),'contacts',hits,'contained',len(contained),'minimum',minimum,flush=True)
assert receipt['pass_input'],'Unsafe core: native launch forbidden.'
