"""R17 reversible static neck/chest collar, reconstructed from protected R16."""
import bpy,sys,json,math,hashlib
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import gear_kit as gk,render_sprites as rs,game_team_tint
out=Path('C:/CodexArtBackups/lord-varangian/neck_guard_r17/v2');out.mkdir(parents=True,exist_ok=True)
source=Path(bpy.data.filepath);assert hashlib.sha256(source.read_bytes()).hexdigest()=='02d463f36682b28093e7bd7fbee6f7f5786b5c8e6570574ad57627d066acdd18'
scene=bpy.context.scene;scene.frame_set(660);bpy.context.view_layer.update()
protected={}
for ob in scene.objects:
 if ob.type=='MESH' and not ob.hide_render:
  v,t=gk.world_mesh(ob);protected[ob.name]=hashlib.sha256(v.tobytes()+t.tobytes()).hexdigest()
anatomy_names=['CC0_Head_Only','Varangian_Armour_Throat','Male_Peasant_Body','Varangian_Armour_Torso','Lord_R14_Lamellar_Torso']
verts=[];tris=[]
for name in anatomy_names:
 v,t=gk.world_mesh(bpy.data.objects[name]);offset=len(verts);verts.extend(v.tolist());tris.extend((t+offset).tolist())
body=BVHTree.FromPolygons(verts,tris,all_triangles=True)
mat=bpy.data.objects['Lord_Helmet_Sphere'].data.materials[0]
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
N=96;R=13;points=[];adjusted=0
for row in range(R):
 t=row/(R-1);rx=.088+(.21-.088)*(t*t*(3-2*t));ry=.086+(.145-.086)*t
 for j in range(N):
  a=2*math.pi*j/N;front=(1-math.cos(a))/2
  z=1.443-t*(.083+.065*front)
  p=Vector((.008+rx*math.sin(a),.043+ry*math.cos(a),z))
  center=Vector((.008,.043,z));d=(p-center).normalized();travel=0.;outer=0.;origin=center.copy()
  for k in range(24):
   hit,n,face,dist=body.ray_cast(origin,d,.29-travel)
   if hit is None:break
   travel+=(hit-origin).length;outer=max(outer,travel);origin=hit+d*.0001;travel+=.0001
  radius=(p-center).length
  if outer and radius<outer+.0035:p=center+d*(outer+.0035);adjusted+=1
  points.append(p)
faces=[(r*N+j,r*N+(j+1)%N,(r+1)*N+(j+1)%N,(r+1)*N+j) for r in range(R-1) for j in range(N)]
mesh=bpy.data.meshes.new('R17 fitted neck to breastplate profile');mesh.from_pydata(points,[],faces);mesh.update();uv=mesh.uv_layers.new(name='UVMap')
for p in mesh.polygons:
 p.use_smooth=True
 for li,vi in zip(p.loop_indices,p.vertices):uv.data[li].uv=(vi%N/N,vi//N/(R-1))
mesh.materials.append(mat);guard=bpy.data.objects.new('Lord_R17_Neck_and_Upper_Chest_Guard',mesh);scene.collection.objects.link(guard)
guard['role']='Rigid fitted gorget: throat and upper chest junction; static review pending';guard['protected_source']=str(source)
guard.parent=rig;guard.parent_type='BONE';guard.parent_bone='spine_03';guard.matrix_world=Matrix.Identity(4)
solid=guard.modifiers.new('R17 collar metal thickness','SOLIDIFY');solid.thickness=.0018;solid.offset=-1
bpy.context.view_layer.update()
for name,expected in protected.items():
 v,t=gk.world_mesh(bpy.data.objects[name]);assert hashlib.sha256(v.tobytes()+t.tobytes()).hexdigest()==expected,('Protected surface changed',name)
v,t=gk.world_mesh(guard);assert np.isfinite(v).all()
report=dict(status='PROPOSED',source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),frame=660,guard_vertices=len(mesh.vertices),guard_faces=len(mesh.polygons),fitted_profile_vertices=adjusted,material=mat.name,parent_bone='spine_03',protected_visible_surfaces=len(protected),scope='Static fitted collar and upper-chest bib. Original geometry, cloak, clasp, helmet, materials, rig and actions untouched. No animation/all-action clearance, sprite export or deployment claimed.')
candidate=out/'Lord_Neck_Guard_R17.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True);report['candidate_sha256']=hashlib.sha256(candidate.read_bytes()).hexdigest()
(out/'report.json').write_text(json.dumps(report,indent=2));print('## R17',json.dumps(report),flush=True)
cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1)
scene.render.film_transparent=False;scene.render.threads=2
for key,d in [('front',Vector((-.3,-4,.08))),('side',Vector((-4,-.15,.08))),('threequarter',Vector((-3,-4,.08)))]:
 cam=gk.ensure_camera('Lord_R17_'+key);target=Vector((.005,.025,1.48));cam.location=target+d;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.86
 gk.render_png(cam,out/('guard_'+key+'.png'),(760,900))
