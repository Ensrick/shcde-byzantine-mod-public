"""Read the actual captured collision, collider placement and helmet structure."""
import bpy,json,sys,hashlib,numpy as np
from pathlib import Path
from collections import Counter
from mathutils import Vector
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(bpy.data.filepath).parent;f=int(sys.argv[-1]);raw=folder/f'preview_{f:03d}.npz';meta=json.loads(raw.with_suffix('.json').read_text())
assert hashlib.sha256(raw.read_bytes()).hexdigest()==meta['raw_sha256']
for ob in bpy.context.scene.objects:
 for m in ob.modifiers:
  if m.type=='CLOTH':m.show_viewport=m.show_render=False
bpy.context.scene.frame_set(f);bpy.context.view_layer.update();q=np.load(raw)['positions']
old=bpy.data.objects['Lord_R11_Continuous_Cloak'];mesh=old.data.copy();ob=bpy.data.objects.new('R14 failed raw contact diagnostic',mesh);bpy.context.scene.collection.objects.link(ob);ob.shape_key_clear()
ob.data.vertices.foreach_set('co',q.ravel());ob.data.update();shell=ob.modifiers.new('Actual2mm displayed shell','SOLIDIFY');shell.thickness=.002;shell.offset=0
helmet=bpy.data.objects['Lord_Helmet_Cylinder.001'];clone=bpy.data.objects['R14 unified collision '+helmet.name]
hv,ht=gk.world_mesh(helmet);cv,ct=gk.world_mesh(clone);assert hv.shape==cv.shape
dv,dt=gk.world_mesh(ob);pairs=gk.world_bvh(ob).overlap(gk.world_bvh(helmet));ids=sorted({int(i)%2580 for a,b in pairs for i in dt[a]})
edges=Counter(tuple(sorted((int(a),int(b)))) for tri in ht for a,b in zip(tri,list(tri[1:])+[tri[0]]))
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];T=rig.matrix_world@rig.pose.bones['spine_03'].matrix
bpy.context.scene.frame_set(120);bpy.context.view_layer.update();T0=(rig.matrix_world@rig.pose.bones['spine_03'].matrix).copy()
s=json.loads((folder.parent/'front_socket_preflight_v2.json').read_text())
pins=[dict(index=i,actual=q[i].tolist(),target=list(T@T0.inverted()@Vector(s['source_positions'][str(i)])),
 displacement=float(np.linalg.norm(q[i]-np.array(T@T0.inverted()@Vector(s['source_positions'][str(i)]))))) for i in s['front_pins']]
result=dict(frame=f,raw_sha256=meta['raw_sha256'],setup_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
 helmet_vertices=len(hv),helmet_triangles=len(ht),helmet_bounds=[hv.min(0).tolist(),hv.max(0).tolist()],boundary_edges=sum(n==1 for n in edges.values()),nonmanifold_edges=sum(n>2 for n in edges.values()),
 helmet_parent=helmet.parent.name if helmet.parent else None,parent_type=helmet.parent_type,parent_bone=helmet.parent_bone,
 modifiers=[dict(name=m.name,type=m.type) for m in helmet.modifiers],groups=[g.name for g in helmet.vertex_groups],
 maximum_clone_geometry_error_m=float(np.linalg.norm(hv-cv,axis=1).max()),pairs=len(pairs),contact_source_indices=ids,
 mantle_contact_vertices=sum(i<1491 for i in ids),cape_contact_vertices=sum(i>=1491 for i in ids),front_pin_motion=pins,
 anatomy_bones=[b.name for b in rig.pose.bones if any(w in b.name.lower() for w in ['head','neck','spine','clav'])],
 scope='Read-only captured failed frame, actual2mm shell versus original helmet, original/collider world-geometry equality and evaluated helmet topology. Not full action, cloth acceptance or source mutation.')
(folder/f'helmet_contact_{f:03d}.json').write_text(json.dumps(result,indent=2));print('## Captured helmet contacts',len(pairs),'mantle/cape vertices',result['mantle_contact_vertices'],result['cape_contact_vertices'],'clone error',result['maximum_clone_geometry_error_m'],flush=True)
