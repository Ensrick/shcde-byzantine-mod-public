"""Actual saved-scene Cycles review: fitting, complete unit and mace finishes."""
import bpy,sys,json,math,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;R=HERE.parents[3]
OUT=R/'art/cataphract/review/varangian_limbs_r2'
sys.path[:0]=[str(HERE),str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import fit,guard,safe_pose,gear_kit as gk,render_sprites as rs
record=json.loads((OUT/'manifest.json').read_text());file=R/record['scene'];source=R/record['contract']['source']
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(file)==record['sha256']
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text())
frames=OUT/'frames';frames.mkdir(exist_ok=True)
views=[]
def setup():
 rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset'])
 scene=bpy.context.scene;scene.render.threads=2;scene.render.use_motion_blur=False;scene.render.use_border=False
 return bpy.data.objects['Review_Turntable'],gk.ensure_camera('Cataphract_Limb_Fitting_Review')
def draw(label,facing,target,ortho,pixels=(800,1000),diagnostic=False):
 tt,cam=setup();tt.rotation_euler.z=math.radians((3-facing)*45);bpy.context.view_layer.update()
 hidden=[]
 if diagnostic:
  for n in ('Cataphract_Shield','Cataphract_Native_Cloth_Cloak_R1'):
   ob=bpy.data.objects[n];hidden.append((ob,ob.hide_render));ob.hide_render=True
 angle=math.radians(10);direction=Vector((0,math.cos(angle),-math.sin(angle)))
 if target=='auto':
  points=[]
  for ob in bpy.context.scene.objects:
   if ob.type=='MESH' and not ob.hide_render and ob.name!='Ground':
    co=gk.world_mesh(ob)[0]
    if len(co):points.append(co)
  points=np.concatenate(points);assert len(points)>2000
  right=Vector((1,0,0));up=Vector((0,math.sin(angle),math.cos(angle)))
  xp=points@np.array(right);yp=points@np.array(up);dp=points@np.array(direction)
  target=list(right*((xp.min()+xp.max())*.5)+up*((yp.min()+yp.max())*.5)+direction*float(dp.mean()))
  ortho=float(max(np.ptp(yp),np.ptp(xp)/(pixels[0]/pixels[1]))*1.09)
 gk.aim_camera(cam,Vector(target),direction,ortho)
 path=frames/f'{label}.png';gk.render_png(cam,path,pixels)
 for ob,state in hidden:ob.hide_render=state
 views.append({'image':str(path.relative_to(R)),'sha256':sha(path),'facing':facing,'target':target,'ortho':ortho,
  'pixels':pixels,'hidden_for_inspection':[o.name for o,s in hidden]})
 print('## review rendered',label,flush=True)

# Complaint-focused matching cameras first. The source armor/underlayers remain
# protected; temporary visibility is labelled and restored after each render.
full_only='full-only' in sys.argv
if not full_only:
 draw('after_sleeve_front',3,(0,-.33,1.86),.98,diagnostic=True)
 draw('after_sleeve_right',1,(.33,0,1.84),.98,diagnostic=True)
for label,facing in [('front',3),('right',1),('back',7),('threequarter',2)]:
 draw('full_'+label,facing,'auto',3.05,(800,1000))

# Readable steel/gold material-only comparison on the same figure and pose.
tt,cam=setup();tt.rotation_euler.z=math.radians(45);bpy.context.view_layer.update()
mace=bpy.data.objects['Cataphract_Mace']
points=gk.world_mesh(mace)[0];target=Vector(points.mean(axis=0))
extent=max(np.ptp(points[:,0]),np.ptp(points[:,1]),np.ptp(points[:,2]))*1.15
if not full_only:
 for gilded,label in [(False,'mace_dark_steel'),(True,'mace_original_gold')]:
  fit.select_mace_finish(mace,gilded)
  draw(label,2,list(target),float(extent),(640,900),diagnostic=True)
 fit.select_mace_finish(mace,False)
 bpy.ops.wm.open_mainfile(filepath=str(source))
 draw('before_sleeve_front',3,(0,-.33,1.86),.98,diagnostic=True)
 draw('before_sleeve_right',1,(.33,0,1.84),.98,diagnostic=True)
assert sha(file)==record['sha256'];assert sha(source)==record['contract']['source_sha256']
if full_only:
 previous=json.loads((OUT/'media_receipt.json').read_text())
 assert previous['scene_sha256']==record['sha256']
 replace={v['image'] for v in views};views=[v for v in previous['views'] if v['image'] not in replace]+views
(OUT/'media_receipt.json').write_text(json.dumps({'scene_sha256':record['sha256'],'render':'Cycles 12 samples; hoplite-b lights; 10-degree inspection camera',
 'views':views,'scope':'Static actual geometry; original cloth cache retained and not rebaked; no source/candidate saved by renderer'},indent=2))
print('## limb and dark steel review complete',flush=True)
