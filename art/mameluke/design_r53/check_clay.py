from pathlib import Path
import bpy,numpy as np,json,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;W=Path('D:/CodexArt/shcde-mameluke-design/design_r51');D=W.parent/'design_r53'
meta=json.loads((W/'capture_topology.json').read_text());old=np.load(W/'native_physics_loop_r51j.npz');new=np.load(D/'native_physics_loop_r53.npz');body=np.load(W/'capture.npz')['collider_Horse'];name='Cataphract_R7_Hind_Quarter_Armor'
with bpy.data.libraries.load(str(W/'Native_Physics_Baked_R51_r51j.blend'),link=False) as (src,dst):
 dst.objects=['R50_Physics_'+name]
faces=[list(p.vertices) for p in dst.objects[0].data.polygons]
bf=meta['collider_faces']['Horse'];scene=bpy.context.scene
for o in list(bpy.data.objects):bpy.data.objects.remove(o)
def mesh(name,q,f,color):
 me=bpy.data.meshes.new(name);me.from_pydata(q.tolist(),[],f);ob=bpy.data.objects.new(name,me);scene.collection.objects.link(ob);mat=bpy.data.materials.new(name);mat.diffuse_color=(*color,1);me.materials.append(mat)
 for p in me.polygons:p.use_smooth=True
 return ob
horse=mesh('horse',body[0],bf,(.25,.25,.25));armor=mesh('rear',new[name][0],faces,(.38,.08,.04))
su=armor.modifiers.new('source simple','SUBSURF');su.subdivision_type='SIMPLE';su.levels=1
so=armor.modifiers.new('source shell','SOLIDIFY');so.thickness=.004;so.offset=1.;so.use_even_offset=False
checks=[]
for ph in np.arange(0,32,.5):
 i=int(ph);u=ph-i;q=(1-u)*new[name][i]+u*new[name][i+1];b=(1-u)*body[i]+u*body[(i+1)%32];armor.data.vertices.foreach_set('co',q.ravel());armor.data.update();bpy.context.view_layer.update()
 bt=BVHTree.FromPolygons(b.tolist(),bf);e=armor.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles();v=[list(x.co) for x in me.vertices];t=[tuple(p.vertices) for p in me.loop_triangles];pairs=bt.overlap(BVHTree.FromPolygons(v,t,all_triangles=True));e.to_mesh_clear();checks.append({'phase':float(ph),'surface_crossing_pairs':len(pairs)})
(H/'cached_shell_contacts.json').write_text(json.dumps(checks,indent=2));print('## shell crossings',json.dumps([x for x in checks if x['surface_crossing_pairs']]),flush=True)
scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL';scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True;scene.world.color=(.05,.05,.05);scene.render.resolution_x=640;scene.render.resolution_y=640;scene.render.resolution_percentage=100
camdata=bpy.data.cameras.new('cam');cam=bpy.data.objects.new('cam',camdata);scene.collection.objects.link(cam);scene.camera=cam;camdata.type='ORTHO';camdata.ortho_scale=1.35
for ph in (0,8,16,25):
 horse.data.vertices.foreach_set('co',body[ph].ravel());horse.data.update()
 for label,c in [('before',old),('after',new)]:
  armor.data.vertices.foreach_set('co',c[name][ph].ravel());armor.data.update()
  for view,direction in [('rump',Vector((-.55,-.7,-.45))),('side',Vector((1,0,-.2)))]:
   aim=Vector((0,.45,1.12));cam.location=aim-direction.normalized()*5;cam.rotation_euler=(aim-cam.location).to_track_quat('-Z','Y').to_euler();dest=D/'clay'/f'{label}_{view}_{ph:02d}.png';dest.parent.mkdir(exist_ok=True);scene.render.filepath=str(dest);bpy.ops.render.render(write_still=True)
print('## clay review ready',flush=True)
