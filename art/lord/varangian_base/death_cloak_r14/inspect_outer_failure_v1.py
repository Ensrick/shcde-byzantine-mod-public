"""Locate shell contacts and measure native cloth versus sole helmet envelope."""
import bpy,json,sys,numpy as np,hashlib
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
here=Path(__file__).parent;sys.path[:0]=[str(here),str(here.parents[2]/'tools')]
import gear_kit as gk
from outer_guard_envelope import winding_samples
folder=Path(bpy.data.filepath).parent;frame=int(sys.argv[-1])
for ob in bpy.context.scene.objects:
 for m in ob.modifiers:
  if m.type=='CLOTH':m.show_viewport=False
bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];q=np.load(folder/f'preview_{frame:03d}.npz')['positions']
mesh=cloth.data.copy();ob=bpy.data.objects.new('R14 read-only contact geometry',mesh);bpy.context.scene.collection.objects.link(ob);ob.shape_key_clear()
mesh.vertices.foreach_set('co',q.ravel());mesh.update();shell=ob.modifiers.new('Actual2mm shell','SOLIDIFY');shell.thickness=.002;shell.offset=0
bpy.context.view_layer.update();v,t=gk.world_mesh(ob);shell_tree=gk.world_bvh(ob)
helmet=bpy.data.objects['Lord_Helmet_Cylinder.001'];guard=bpy.data.objects['R14 thin helmet guard'];gv,gt=gk.world_mesh(guard);guard_tree=gk.world_bvh(guard)
pairs=shell_tree.overlap(gk.world_bvh(helmet));faces=sorted({a for a,b in pairs});ids=sorted({int(j)%len(q) for i in faces for j in t[i]})
cl=next(m for m in cloth.modifiers if m.type=='CLOTH');group=cloth.vertex_groups[cl.settings.vertex_group_mass]
pins={vv.index for vv in cloth.data.vertices for x in vv.groups if x.group==group.index and x.weight>0}
shell.show_viewport=False;bpy.context.view_layer.update();rv,rt=gk.world_mesh(ob);raw_tree=gk.world_bvh(ob)
inside=winding_samples(q[ids],gv,gt);closest=[float(guard_tree.find_nearest(Vector(q[j]))[3]) for j in ids]
points=[dict(vertex=j,nominal_goal=j in pins,nearest_guard_distance_m=closest[k],guard_winding=float(inside[k])) for k,j in enumerate(ids)]
record=dict(frame=frame,shell_helmet_pairs=len(pairs),raw_helmet_pairs=len(raw_tree.overlap(gk.world_bvh(helmet))),
 raw_guard_pairs=len(raw_tree.overlap(guard_tree)),shell_guard_pairs=len(shell_tree.overlap(guard_tree)),
 guard_source_pairs=len(guard_tree.overlap(gk.world_bvh(helmet))),contact_vertices=points,
 raw_sha256=hashlib.sha256((folder/f'preview_{frame:03d}.npz').read_bytes()).hexdigest(),
 scope='Actual deformed geometry and2mm shell at one retained native frame. Locations/distances/winding only; not unique cause or full-motion correction.')
(folder/f'outer_contact_{frame:03d}.json').write_text(json.dumps(record,indent=2))
print('## Outer envelope contact',json.dumps(record),flush=True)
