"""Actual saved-candidate pattern inspection under the production lights."""
import bpy,sys,json,math,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/varangian_barding_r4'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')];import gear_kit as gk,render_sprites as rs
record=json.loads((OUT/'manifest.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(R/record['scene'])==record['sha256']
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());frames=OUT/'frames';frames.mkdir(exist_ok=True)
views=[]
def draw(label,facing,horse_only=False,native=False):
 rs.setup_render(cfg,8);rs.setup_lights(cfg,'hoplite-b');scene=bpy.context.scene;scene.render.threads=2
 scene.render.use_motion_blur=False;scene.render.use_border=False
 tt=bpy.data.objects['Review_Turntable'];tt.rotation_euler.z=math.radians((3-facing)*45);bpy.context.view_layer.update()
 old=[]
 horse_names={'Kenchoo_Body_CC0_Gaits_PROOF','Kenchoo_Sphere','Kenchoo_Sphere.001','BR_Tack',*record['contract']['targets']}
 if horse_only:
  for ob in scene.objects:
   if ob.type=='MESH' and not ob.hide_render and ob.name not in horse_names:
    old.append((ob,ob.hide_render));ob.hide_render=True
 pixels=(640,760) if not horse_only else (760,640)
 elevation=math.radians(30 if native else 10);direction=Vector((0,math.cos(elevation),-math.sin(elevation)))
 right=Vector((1,0,0));up=Vector((0,math.sin(elevation),math.cos(elevation)))
 pts=np.concatenate([gk.world_mesh(ob)[0] for ob in scene.objects if ob.type=='MESH' and not ob.hide_render and ob.name!='Ground'])
 xp=pts@np.array(right);yp=pts@np.array(up);dp=pts@np.array(direction)
 target=right*float((xp.min()+xp.max())*.5)+up*float((yp.min()+yp.max())*.5)+direction*float(dp.mean())
 ortho=float(max(np.ptp(yp),np.ptp(xp)/(pixels[0]/pixels[1]))*1.08)
 if native:pixels=(256,256);ortho=256/57.37
 cam=gk.ensure_camera('Cataphract_Varangian_Barding_Review_R4');gk.aim_camera(cam,target,direction,ortho)
 path=frames/(label+'.png');gk.render_png(cam,path,pixels)
 for ob,state in old:ob.hide_render=state
 views.append({'image':str(path.relative_to(R)),'sha256':sha(path),'facing':facing,'pixels':pixels,'ortho_m':ortho,'elevation_deg':math.degrees(elevation),
 'hidden_for_horse_inspection':[ob.name for ob,state in old]})
 print('## rendered pattern',label,flush=True)
draw('after_horse_threequarter',2,True)
draw('after_full_threequarter',2)
draw('after_full_side',1)
draw('after_full_back',7)
draw('after_native_threequarter',2,native=True)
bpy.ops.wm.open_mainfile(filepath=str(R/record['contract']['source']))
draw('before_horse_threequarter',2,True)
assert sha(R/record['scene'])==record['sha256'] and sha(R/record['contract']['source'])==record['contract']['source_sha256']
(OUT/'media_receipt.json').write_text(json.dumps({'scene_sha256':record['sha256'],'render':'Cycles 8 samples, hoplite-b lights; static rest; original shader preserved on rider','views':views},indent=2))
print('## texture review complete',flush=True)
