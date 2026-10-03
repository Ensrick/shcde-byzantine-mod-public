"""Read-only eight-camera close review of the accepted R15 static assembly."""
import bpy,sys,json,math,numpy as np
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/turnaround_r15';FR=OUT/'frames'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,render_sprites as rs,common as c
SOURCE=R/'art/cataphract/review/front_split_r15/_work/cataphract_front_split_r15.blend'
SHA='6be9c95d907cfb345426e8d5dbcfa906fafb5b927818bbb3b3864b98b08addba'
assert c.sha(SOURCE)==SHA and Path(bpy.data.filepath).resolve()==SOURCE.resolve()
OUT.mkdir(parents=True,exist_ok=True)
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text())
geo={o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'}
rigs={o.name:c.rig_hash(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'}
mats={m.name:c.material_hash(m) for m in bpy.data.materials}
visible=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and o.name!='Ground']
actor_states={o.name:c.state(o) for o in visible}
bpy.context.view_layer.update()
points=np.concatenate([p[np.unique(t)] for o in visible for p,t in [gk.world_mesh(o)] if len(t)])
assert len(visible)>25 and len(points)>10000
horse_only='--horse-only' in sys.argv
samples=12 if horse_only else 20
rs.setup_render(cfg,samples);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene
sc.render.threads=2;sc.render.use_motion_blur=False;sc.render.use_border=False
views=[]
if horse_only:
 previous=json.loads((OUT/'media_receipt.json').read_text());assert previous['scene_sha256']==SHA
 views=[v for v in previous['views'] if v['kind']!='horse armor detail']
 for v in views:v.setdefault('samples',20);assert c.sha(R/v['path'])==v['sha256']
camera=gk.ensure_camera('Cataphract_R15_Close_Turnaround_Camera')
labels=['Front','Front right','Right side','Rear right','Back','Rear left','Left side','Front left']
def frame_bounds(p,direction,aspect):
 d=Vector(direction).normalized();rot=d.to_track_quat('-Z','Y').to_matrix()
 right=np.array(rot.col[0]);up=np.array(rot.col[1]);depth=np.array(d)
 x,y,z=p@right,p@up,p@depth
 center=right*((x.min()+x.max())*.5)+up*((y.min()+y.max())*.5)+depth*((z.min()+z.max())*.5)
 # Orthographic scale spans the longer image dimension, including landscape.
 scale=max(float(np.ptp(y))*max(1,aspect),float(np.ptp(x))*max(1,1/aspect))*1.07
 return Vector(center),scale
def direction(angle):
 a=math.radians(angle);return Vector((math.sin(a)*.99,math.cos(a)*.99,-.14)).normalized()
# Orbit the CAMERA, never rotate the actor: preserves the original evaluated
# Shrinkwrap/Surface Deform assembly while exposing every side for close review.
full_bounds=[frame_bounds(points,direction(i*45),920/1040) for i in range(8)]
common_scale=max(s for p,s in full_bounds)
def render(name,label,angle,target,scale,size,kind):
 d=direction(angle);gk.aim_camera(camera,target,d,scale)
 path=FR/(name+'.png');gk.render_png(camera,path,size)
 views.append({'name':name,'label':label,'angle_deg':angle,'kind':kind,'path':str(path.relative_to(R)),'sha256':c.sha(path),'target':list(target),'direction':list(d),'ortho_scale':scale,'resolution':list(size),'samples':samples})
 print('## close view',name,flush=True)
if not horse_only:
 for i,(target,_) in enumerate(full_bounds):render(f'full_{i}',labels[i],i*45,target,common_scale,(920,1040),'complete')
# Tight crop of the rider in context: no mesh or occluding equipment is hidden.
rider=points[points[:,2]>1.40];rider=rider[(rider[:,1]>-.80)&(rider[:,1]<.66)]
assert len(rider)>10000
if not horse_only:
 for i in [0,2,4,6]:
  target,scale=frame_bounds(rider,direction(i*45),900/940)
  render(f'rider_{i}',labels[i],i*45,target,scale,(900,940),'rider detail')
# Mounted horse detail includes rider legs, tack, seams and head armor.
horse=points[points[:,2]<1.86];assert len(horse)>10000
for i in [0,1,4,6]:
 target,scale=frame_bounds(horse,direction(i*45),1040/860)
 render(f'horse_{i}',labels[i],i*45,target,scale,(1040,860),'horse armor detail')
assert c.sha(SOURCE)==SHA
assert all(c.mesh_hash(bpy.data.objects[n])==h for n,h in geo.items())
assert all(c.rig_hash(bpy.data.objects[n])==h for n,h in rigs.items())
assert all(c.material_hash(bpy.data.materials[n])==h for n,h in mats.items())
assert all(c.digest(c.state(bpy.data.objects[n]))==c.digest(s) for n,s in actor_states.items())
rec={'scene':str(SOURCE.relative_to(R)),'scene_sha256':SHA,'source_review_commit':'07383fb5','frame':sc.frame_current,'renderer':'Cycles / production hoplite-b lighting / samples recorded per view','camera_method':'Eight orbital cameras; actor pose, transforms and evaluation unchanged','views':views,'preservation':{'exact_mesh_hashes':len(geo),'exact_rigs':len(rigs),'exact_materials':len(mats),'exact_visible_actor_states':len(actor_states),'source_file_unchanged':True},'author_review':'Latest shield/seam first look accepted; complete turnaround requested for further inspection','limitations':'Static R15 scene only; heavy armor cloth simulation and deeper Hoplite-like team tint remain pending. Mace/steel/bay appearance only.','installed':False}
if horse_only:rec['framing_correction']='Horse crop raised through 1.86 m and landscape orthographic scale corrected; original eight full views and four rider views retained byte-identical.'
(OUT/'media_receipt.json').write_text(json.dumps(rec,indent=2))
print('## complete turnaround',json.dumps(rec['preservation']),flush=True)
