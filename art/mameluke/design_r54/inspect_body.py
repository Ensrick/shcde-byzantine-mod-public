"""Bare horse / rejected shell comparison. Read-only inputs, fast native proof."""
from pathlib import Path
import bpy,numpy as np,json
from mathutils import Vector
H=Path(__file__).resolve().parent;W=Path('D:/CodexArt/shcde-mameluke-design/design_r51');D=W.parent/'design_r54'
body=np.load(W/'capture.npz')['collider_Horse'];old=np.load(W/'native_physics_loop_r51j.npz');bad=np.load(W.parent/'design_r53/native_physics_loop_r53.npz');meta=json.loads((W/'capture_topology.json').read_text())
name='Cataphract_R7_Hind_Quarter_Armor'
with bpy.data.libraries.load(str(W/'Native_Physics_Baked_R51_r51j.blend'),link=False) as (src,dst):dst.objects=['R50_Physics_'+name]
af=[list(p.vertices) for p in dst.objects[0].data.polygons]
for o in list(bpy.data.objects):bpy.data.objects.remove(o)
scene=bpy.context.scene
def mesh(n,q,f,col):
 m=bpy.data.meshes.new(n);m.from_pydata(q.tolist(),[],f);o=bpy.data.objects.new(n,m);scene.collection.objects.link(o);mat=bpy.data.materials.new(n);mat.diffuse_color=(*col,1);m.materials.append(mat)
 for p in m.polygons:p.use_smooth=True
 return o
horse=mesh('actual captured horse',body[0],meta['collider_faces']['Horse'],(.44,.44,.44));armor=mesh('rejected crown',bad[name][0],af,(.32,.065,.04))
sub=armor.modifiers.new('native simple subdivision','SUBSURF');sub.subdivision_type='SIMPLE';sub.levels=1
so=armor.modifiers.new('native outward shell','SOLIDIFY');so.thickness=.004;so.offset=1.;so.use_even_offset=False
scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL';scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True;scene.world.color=(.06,.06,.06);scene.render.resolution_x=640;scene.render.resolution_y=640;scene.render.resolution_percentage=100
cam=bpy.data.objects.new('fixed diagnostic camera',bpy.data.cameras.new('camera'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=1.3
for ph in (0,8,16,25):
 horse.data.vertices.foreach_set('co',body[ph].ravel());horse.data.update()
 for label,cache in [('bare',None),('r51j',old),('r53',bad)]:
  armor.hide_render=cache is None
  if cache is not None:armor.data.vertices.foreach_set('co',cache[name][ph].ravel());armor.data.update()
  for view,di in [('rump',Vector((-.55,-.7,-.45))),('side',Vector((1,0,-.2))),('rear',Vector((0,-1,-.18)))]:
   aim=Vector((0,.5,1.15));cam.location=aim-di.normalized()*5;cam.rotation_euler=(aim-cam.location).to_track_quat('-Z','Y').to_euler();p=D/'body_diagnostic'/f'{label}_{view}_{ph:02d}.png';p.parent.mkdir(exist_ok=True);scene.render.filepath=str(p);bpy.ops.render.render(write_still=True)
print('## bare horse and two rejected shells rendered',flush=True)
