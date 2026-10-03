"""Unobstructed gap proof plus complete mounted rest, production Cycles path."""
import bpy,sys,json,math,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/saddle_gap_r5'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')];import gear_kit as gk,render_sprites as rs
record=json.loads((OUT/'manifest.json').read_text());spec=record['contract'];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(R/record['scene'])==record['sha256']
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());frames=OUT/'frames';frames.mkdir(exist_ok=True)
views=[];cameras={}
horse_names={'Kenchoo_Body_CC0_Gaits_PROOF','Kenchoo_Sphere','Kenchoo_Sphere.001','BR_Tack',spec['original_body'],spec['front'],spec['hind'],
 'Cataphract_R3_Full_Neck_Scale_Hood','Cataphract_R3_Fitted_Brow_Nose_Cheek_Armor'}
def draw(label,facing,horse_only=True,overhead=False):
 rs.setup_render(cfg,8);rs.setup_lights(cfg,'hoplite-b');scene=bpy.context.scene;scene.render.threads=2
 scene.render.use_motion_blur=False;scene.render.use_border=False
 bpy.data.objects['Review_Turntable'].rotation_euler.z=math.radians((3-facing)*45);bpy.context.view_layer.update()
 hidden=[]
 if horse_only:
  for ob in scene.objects:
   if ob.type=='MESH' and not ob.hide_render and ob.name not in horse_names:
    hidden.append((ob,ob.hide_render));ob.hide_render=True
 pixels=(760,640) if horse_only else (640,760)
 direction=Vector((0,0,-1)) if overhead else Vector((0,math.cos(math.radians(10)),-math.sin(math.radians(10))))
 key=(facing,horse_only,overhead)
 if key not in cameras:
  pts=[]
  for ob in scene.objects:
   if ob.type=='MESH' and not ob.hide_render and ob.name!='Ground':
    co,tris=gk.world_mesh(ob)
    if len(tris):pts.append(co[np.unique(tris)])
  points=np.concatenate(pts)
  right=Vector((1,0,0));up=Vector((0,1,0)) if overhead else Vector((0,math.sin(math.radians(10)),math.cos(math.radians(10))))
  xp=points@np.array(right);yp=points@np.array(up);dp=points@np.array(direction)
  target=right*float((xp.min()+xp.max())*.5)+up*float((yp.min()+yp.max())*.5)+direction*float(dp.mean())
  scale=float(max(np.ptp(yp),np.ptp(xp)/(pixels[0]/pixels[1]))*1.09)
  cameras[key]=(target,direction,scale)
 target,direction,scale=cameras[key]
 cam=gk.ensure_camera('Cataphract_Saddle_Gap_R5_Review');gk.aim_camera(cam,target,direction,scale)
 path=frames/(label+'.png');gk.render_png(cam,path,pixels)
 for ob,state in hidden:ob.hide_render=state
 views.append({'image':str(path.relative_to(R)),'sha256':sha(path),'facing':facing,'pixels':pixels,'overhead':overhead,
 'target':list(target),'ortho':scale,'hidden_for_inspection':[o.name for o,s in hidden]})
 print('## saddle gap rendered',label,flush=True)
draw('after_horse_side',1)
draw('after_horse_top',3,overhead=True)
draw('after_horse_front',3)
draw('after_horse_back',7)
draw('after_full_threequarter',2,horse_only=False)
bpy.ops.wm.open_mainfile(filepath=str(R/spec['source']))
draw('before_horse_side',1)
draw('before_horse_top',3,overhead=True)
assert sha(R/record['scene'])==record['sha256'] and sha(R/spec['source'])==spec['source_sha256']
(OUT/'media_receipt.json').write_text(json.dumps({'render':'Cycles 8 samples; production hoplite-b lights; matched fixed cameras for each before/after','views':views},indent=2))
print('## saddle gap review complete',flush=True)
