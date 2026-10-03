import bpy,sys,json,math,numpy as np
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/center_seams_r12'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,render_sprites as rs,common as c
spec=json.loads((HERE/'contract.json').read_text());rec=json.loads((OUT/'manifest.json').read_text());cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());frames=OUT/'frames';views=[];cameras={}
def draw(label,facing,kind='rear',uncover=False):
 samples=8 if kind=='full' else (12 if 'quarter' in label else 20)
 resolution=(540,640) if kind=='full' else ((720,720) if 'quarter' in label else (850,850))
 rs.setup_render(cfg,samples);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene;sc.render.threads=2;sc.render.use_motion_blur=False;sc.render.use_border=False
 bpy.data.objects['Review_Turntable'].rotation_euler.z=math.radians((3-facing)*45);bpy.context.view_layer.update();rig=bpy.data.objects['AnimalArmature'];direction=Vector((0,.99,-.14)).normalized()
 if (facing,kind) not in cameras:
  if kind=='full':
   pts=[]
   for o in sc.objects:
    if o.type=='MESH' and not o.hide_render and o.name!='Ground':
     co,tr=gk.world_mesh(o)
     if len(tr):pts.append(co[np.unique(tr)])
   p=np.concatenate(pts);up=Vector((0,-direction.z,direction.y));yp=p@np.array(up);xp=p[:,0];dp=p@np.array(direction)
   target=Vector((float((xp.min()+xp.max())*.5),0,0))+up*float((yp.min()+yp.max())*.5)+direction*float(dp.mean());scale=float(max(np.ptp(yp),np.ptp(xp)/(720/850))*1.09)
  elif kind=='front':target=rig.matrix_world@Vector((0,-.86,.92));scale=1.08
  else:target=rig.matrix_world@Vector((0,.62,1.02));scale=1.10
  cameras[(facing,kind)]=(target,scale)
 target,scale=cameras[(facing,kind)];cam=gk.ensure_camera('Cataphract_R12_Center_Join_Review');gk.aim_camera(cam,target,direction,scale)
 cloak=bpy.data.objects['Cataphract_Native_Cloth_Cloak_R1'];prior=cloak.hide_render
 if uncover:cloak.hide_render=True
 path=frames/(label+'.png');gk.render_png(cam,path,resolution);cloak.hide_render=prior
 views.append({'path':str(path.relative_to(R)),'sha256':c.sha(path),'facing':facing,'kind':kind,'cloak_hidden_for_diagnostic':uncover,'samples':samples,'resolution':resolution});print('## joins rendered',label,flush=True)
draft='--draft' in sys.argv
remaining='--remaining' in sys.argv
if remaining:
 previous=json.loads((OUT/'draft_media_receipt.json').read_text());assert previous['scene_sha256']==rec['sha256'];views.extend(previous['views'])
 for v in previous['views']:
  assert c.sha(R/v['path'])==v['sha256'];v.setdefault('samples',20);v.setdefault('resolution',[850,850])
for prefix,file in [('before',R/spec['source']),('after',R/rec['scene'])]:
 if draft and prefix=='before':continue
 bpy.ops.wm.open_mainfile(filepath=str(file))
 if not (remaining and prefix=='after'):
  if '--rear-only' not in sys.argv:draw(prefix+'_front',3,'front')
  draw(prefix+'_rear',7,uncover=True)
 if not draft and prefix=='after':
  draw('after_front_quarter',2,'front');draw('after_rear_quarter',6,uncover=True);draw('after_full_quarter',2,'full');draw('after_full_back',7,'full');draw('after_full_front',3,'full');draw('after_full_side',1,'full')
assert c.sha(R/spec['source'])==spec['source_sha256'] and c.sha(R/rec['scene'])==rec['sha256']
(OUT/('draft_media_receipt.json' if draft else 'media_receipt.json')).write_text(json.dumps({'source_sha256':spec['source_sha256'],'scene_sha256':rec['sha256'],'render':'Cycles / production hoplite-b lights / fixed matched source-candidate cameras; main pairs 20 samples, quarters 12, full views 8','views':views},indent=2))
