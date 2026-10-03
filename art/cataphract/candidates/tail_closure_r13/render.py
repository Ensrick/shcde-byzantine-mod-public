import bpy,sys,json,math,numpy as np
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/tail_closure_r13';FR=OUT/'frames'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,render_sprites as rs,common as c
rec=json.loads((OUT/'manifest.json').read_text());spec=rec['contract'];cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());views=[];cameras={}
def draw(label,facing,full=False):
 samples=8 if full else 16;rs.setup_render(cfg,samples);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene;sc.render.threads=2;sc.render.use_motion_blur=False;sc.render.use_border=False
 bpy.data.objects['Review_Turntable'].rotation_euler.z=math.radians((3-facing)*45);bpy.context.view_layer.update();rig=bpy.data.objects['AnimalArmature'];direction=Vector((0,.99,-.14)).normalized()
 if (facing,full) not in cameras:
  if full:
   p=np.concatenate([co[np.unique(tr)] for o in sc.objects if o.type=='MESH' and not o.hide_render and o.name!='Ground' for co,tr in [gk.world_mesh(o)] if len(tr)]);up=Vector((0,-direction.z,direction.y));yp=p@np.array(up);xp=p[:,0];dp=p@np.array(direction);target=Vector((float((xp.min()+xp.max())*.5),0,0))+up*float((yp.min()+yp.max())*.5)+direction*float(dp.mean());scale=float(max(np.ptp(yp),np.ptp(xp)/(540/640))*1.09)
  else:target=rig.matrix_world@Vector((0,.60,1.23));scale=.69
  cameras[(facing,full)]=(target,scale)
 target,scale=cameras[(facing,full)];cam=gk.ensure_camera('Cataphract_R13_Tail_Closure_Review');gk.aim_camera(cam,target,direction,scale)
 cloak=bpy.data.objects['Cataphract_Native_Cloth_Cloak_R1'];prior=cloak.hide_render
 if not full:cloak.hide_render=True
 path=FR/(label+'.png');gk.render_png(cam,path,(540,640) if full else (720,720));cloak.hide_render=prior
 views.append({'path':str(path.relative_to(R)),'sha256':c.sha(path),'facing':facing,'samples':samples,'cloak_hidden_for_diagnostic':not full});print('## closure render',label,flush=True)
draft='--draft' in sys.argv
for prefix,file in [('before',R/spec['source']),('after',R/rec['scene'])]:
 if draft and prefix=='before':continue
 bpy.ops.wm.open_mainfile(filepath=str(file));draw(prefix+'_rear',7)
 if not draft and prefix=='after':
  draw('after_rear_quarter',6)
  for f,label in [(3,'front'),(1,'side'),(2,'quarter'),(7,'back')]:draw('after_full_'+label,f,True)
assert c.sha(R/spec['source'])==spec['source_sha256'] and c.sha(R/rec['scene'])==rec['sha256']
(OUT/('draft_media_receipt.json' if draft else 'media_receipt.json')).write_text(json.dumps({'source_sha256':spec['source_sha256'],'scene_sha256':rec['sha256'],'renderer':'Cycles / production hoplite-b lighting / matched cameras','views':views},indent=2))
