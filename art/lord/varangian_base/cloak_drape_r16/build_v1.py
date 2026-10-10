"""R16 connected shoulder mantle/back cape, static native gravity drape only."""
import bpy,sys,json,math,hashlib,time
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import gear_kit as gk,render_sprites as rs,game_team_tint
out=Path('C:/CodexArtBackups/lord-varangian/cloak_drape_r16/v1');out.mkdir(parents=True,exist_ok=True)
source=Path(bpy.data.filepath);assert hashlib.sha256(source.read_bytes()).hexdigest()=='a0f2bc2a275054f3b9ad5a2afb2c1b047ba3d7bc2673615c1ec5c3b1e72dc96a'
source_scene=bpy.context.scene;source_scene.frame_set(660);bpy.context.view_layer.update()
old=bpy.data.objects['Lord_R11_Continuous_Cloak'];material=old.data.materials[0]
body_vertices=[];body_faces=[];parts={};protected={}
for ob in source_scene.objects:
 if ob.type!='MESH' or ob.hide_render or ob.name in ['Ground',old.name,'Lord_Mace'] or ob.name.startswith('Chest clasp'):continue
 v,t=gk.world_mesh(ob)
 if not len(v):continue
 protected[ob.name]=hashlib.sha256(v.tobytes()).hexdigest();parts[ob.name]=len(t)
 offset=len(body_vertices);body_vertices.extend(v.tolist());body_faces.extend((t+offset).tolist())
body=BVHTree.FromPolygons(body_vertices,body_faces,all_triangles=True)
# Single open-front connected panel: neck opening, shoulder flare, then vertical back.
cols,rows=37,29;grid=[];fitted=0
for r in range(rows):
 if r<=4:
  rx=[.09,.147,.213,.266,.289][r];ry=[.115,.15,.185,.215,.22][r]
  zb=[1.405,1.395,1.374,1.35,1.306][r];zf=[1.35,1.336,1.315,1.28,1.27][r]
  max_theta=[math.pi-.18,math.pi-.18,2.92,2.63,2.16][r]
 else:
  t=(r-4)/(rows-1-4);rx=.295+.025*math.sin(t*math.pi)-.022*t;ry=.22+.006*math.sin(t*math.pi);zb=zf=1.306-t*1.015;max_theta=1.78
 for j in range(cols):
  theta=-max_theta+2*max_theta*j/(cols-1);side=(1-math.cos(theta))/2
  z=zb+(zf-zb)*side;x=-.014+rx*math.sin(theta);y=.026+ry*math.cos(theta)
  if r>4:y+=.007*math.sin(5*theta)*math.sin(math.pi*(r-4)/(rows-5))
  p=Vector((x,y,z));center=Vector((.005,.045,z));d=p-center;radius=d.length;d.normalize();origin=center.copy();outer=0.;travel=0.
  # Keep the outermost actual body/armor surface, rather than an inner donor layer.
  for hitcount in range(24):
   hit,normal,face,distance=body.ray_cast(origin,d,.43-travel)
   if hit is None:break
   travel+=(hit-origin).length
   if travel>.42:break
   outer=max(outer,travel);origin=hit+d*.00015;travel+=.00015
  if outer and radius<outer+.012:p=center+d*(outer+.012);fitted+=1
  grid.append(p)
faces=[(r*cols+j,r*cols+j+1,(r+1)*cols+j+1,(r+1)*cols+j) for r in range(rows-1) for j in range(cols-1)]
positions=np.asarray([list(p) for p in grid],dtype=float);np.savez_compressed(out/'initial_pattern.npz',positions=positions,faces=np.asarray(faces),pins=np.arange(cols))
# Isolated static simulation scene: actual evaluated surfaces, no source animation edits.
sim=bpy.data.scenes.new('Lord R16 static garment settling');bpy.context.window.scene=sim
colls=bpy.data.collections.new('R16 actual frozen body collision');sim.collection.children.link(colls)
bm=bpy.data.meshes.new('R16 actual visible body surface');bm.from_pydata(body_vertices,[],body_faces);bm.update()
collider=bpy.data.objects.new('R16 actual body collision',bm);colls.objects.link(collider);collider.hide_render=True;collider.modifiers.new('Enabled actual contact','COLLISION');collider.collision.thickness_outer=.003;collider.collision.thickness_inner=.001;collider.collision.cloth_friction=.2;collider.collision.use_culling=False
mesh=bpy.data.meshes.new('R16 connected open front cloak pattern');mesh.from_pydata(positions.tolist(),[],faces);mesh.update();uv=mesh.uv_layers.new(name='UVMap')
for poly in mesh.polygons:
 poly.use_smooth=True
 for li,vi in zip(poly.loop_indices,poly.vertices):uv.data[li].uv=(vi%cols/(cols-1),1-(vi//cols)/(rows-1))
mesh.materials.append(material);cape=bpy.data.objects.new('Lord_R16_Native_Static_Cloak',mesh);sim.collection.objects.link(cape)
group=cape.vertex_groups.new(name='R16 Neckline attachment only');group.add(list(range(cols)),1,'REPLACE')
cloth=cape.modifiers.new('R16 native gravity drape','CLOTH');s=cloth.settings;s.quality=8;s.mass=.025;s.air_damping=2;s.tension_stiffness=s.compression_stiffness=s.shear_stiffness=18;s.bending_stiffness=.025;s.tension_damping=s.compression_damping=s.shear_damping=4;s.bending_damping=.5;s.vertex_group_mass=group.name;s.pin_stiffness=1
for prop in s.effector_weights.bl_rna.properties:
 if prop.type=='FLOAT' and not prop.is_readonly:setattr(s.effector_weights,prop.identifier,1 if prop.identifier in ['all','gravity'] else 0)
c=cloth.collision_settings;c.collection=colls;c.use_collision=True;c.collision_quality=6;c.distance_min=.004;c.use_self_collision=True;c.self_distance_min=.002;c.self_friction=3
END=100;cloth.point_cache.frame_start=1;cloth.point_cache.frame_end=END;sim.frame_start=1;sim.frame_end=END;sim.render.fps=30;sim.gravity=(0,0,-9.81)
raw=[];observations=[];started=time.monotonic()
for frame in range(1,END+1):
 sim.frame_set(frame);bpy.context.view_layer.update();v,t=gk.world_mesh(cape);assert v.shape==positions.shape and np.isfinite(v).all();raw.append(v.copy())
 assert time.monotonic()-started<450,'Bounded native settle exceeded 450 seconds'
 if frame%10==0:
  crossings=len(BVHTree.FromPolygons(v,t,all_triangles=True).overlap(body));row=dict(frame=frame,body_triangle_pairs=crossings,back_y_max_m=float(v[:,1].max()),hem_z_m=float(v[:,2].min()));observations.append(row)
  np.savez_compressed(out/'latest.npz',positions=v,frame=frame);(out/'progress.json').write_text(json.dumps(observations,indent=2));print('## R16 gravity settle',row,flush=True)
np.savez_compressed(out/'native_static_drape.npz',positions=np.asarray(raw),faces=np.asarray(faces),pins=np.arange(cols))
final=raw[-1];assert np.max(np.linalg.norm(final[:cols]-positions[:cols],axis=1))<.0002,'Neckline attachment drift'
# Reopen approved model, import only the new garment and hide the preserved old one.
bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene;scene.frame_set(660);bpy.context.view_layer.update()
old=bpy.data.objects['Lord_R11_Continuous_Cloak'];old.hide_render=True;old.hide_set(True)
newmesh=bpy.data.meshes.new('Lord R16 gravity settled cloak');newmesh.from_pydata(final.tolist(),[],faces);newmesh.update();uv=newmesh.uv_layers.new(name='UVMap')
for poly in newmesh.polygons:
 poly.use_smooth=True
 for li,vi in zip(poly.loop_indices,poly.vertices):uv.data[li].uv=(vi%cols/(cols-1),1-(vi//cols)/(rows-1))
for mat in old.data.materials:newmesh.materials.append(mat)
new=bpy.data.objects.new('Lord_R16_Close_Back_Cloak',newmesh);scene.collection.objects.link(new);pin=new.vertex_groups.new(name='R16 Neckline attachment only');pin.add(list(range(cols)),1,'REPLACE')
# Keep a chest bone attachment for the model; moving-action native rebake remains pending.
new.parent=bpy.data.objects['Shared_Humanoid_CC0_Rig'];new.parent_type='BONE';new.parent_bone='spine_03';new.matrix_world=Matrix.Identity(4)
solid=new.modifiers.new('R16 two millimetre fabric','SOLIDIFY');solid.thickness=.002;solid.offset=0
bpy.context.view_layer.update()
for name,expected in protected.items():
 v,t=gk.world_mesh(bpy.data.objects[name]);assert hashlib.sha256(v.tobytes()).hexdigest()==expected,('Protected actor changed',name)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Lord_Cloak_Drape_R16.blend'),compress=True)
report=dict(status='PROPOSED',source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),candidate_sha256=hashlib.sha256((out/'Lord_Cloak_Drape_R16.blend').read_bytes()).hexdigest(),vertices=len(final),faces=len(faces),neckline_pins=cols,initial_body_fitted_vertices=fitted,native_frames=END,static_gravity_only=True,wind_noise=False,collision_parts=parts,observations=observations,protected_actor_world_surface_hashes=protected,maximum_pin_error_m=float(np.max(np.linalg.norm(final[:cols]-positions[:cols],axis=1))),scope='Static garment remake and actual native gravity settle. Original body/head/equipment/clasp/actions retained by reopening approved source. No moving-action cloth bake, sprites or install.')
(out/'report.json').write_text(json.dumps(report,indent=2));print('## R16 candidate saved',json.dumps({k:v for k,v in report.items() if k not in ['protected_actor_world_surface_hashes','observations','collision_parts']}),flush=True)
cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);scene.cycles.use_denoising=True;scene.cycles.denoiser='OPENIMAGEDENOISE';scene.render.film_transparent=False;scene.render.threads=2
for key,d in [('side',Vector((-4,-.05,.12))),('rear',Vector((0,4,.12))),('front',Vector((-.5,-4,.12)))]:
 cam=gk.ensure_camera('Lord_R16_'+key);target=Vector((0,.05,1.08));cam.location=target+d;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=1.94
 gk.render_png(cam,out/('cloak_'+key+'.png'),(800,1000))
