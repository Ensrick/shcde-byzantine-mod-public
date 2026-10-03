import bpy,sys,json,math,numpy as np
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/rider_skirt_fit_r11'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,render_sprites as rs,common as c
spec=json.loads((HERE/'contract.json').read_text());rec=json.loads((OUT/'manifest.json').read_text());cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());views=[];cameras={};frames=OUT/'frames'
def draw(label,facing,kind='hip',diagnostic=False):
 rs.setup_render(cfg,20);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene;sc.render.threads=2;sc.render.use_motion_blur=False;sc.render.use_border=False
 bpy.data.objects['Review_Turntable'].rotation_euler.z=math.radians((3-facing)*45);bpy.context.view_layer.update()
 direction=Vector((0,math.cos(math.radians(14)),-math.sin(math.radians(14))))
 if (facing,kind) not in cameras:
  rig=bpy.data.objects['AnimalArmature']
  if kind=='full':
   pts=[]
   for o in sc.objects:
    if o.type=='MESH' and not o.hide_render and o.name!='Ground':
     co,tr=gk.world_mesh(o)
     if len(tr):pts.append(co[np.unique(tr)])
   p=np.concatenate(pts);up=Vector((0,math.sin(math.radians(14)),math.cos(math.radians(14))))
   yp=p@np.array(up);xp=p[:,0];dp=p@np.array(direction)
   target=Vector((float((xp.min()+xp.max())*.5),0,0))+up*float((yp.min()+yp.max())*.5)+direction*float(dp.mean());scale=float(max(np.ptp(yp),np.ptp(xp)/(720/850))*1.09)
  else:target=rig.matrix_world@Vector((0,-.32,1.40));scale=.88
  cameras[(facing,kind)]=(target,scale)
 target,scale=cameras[(facing,kind)];cam=gk.ensure_camera('Cataphract_R11_Skirt_Review');gk.aim_camera(cam,target,direction,scale)
 hidden=[]
 if diagnostic:
  for n in ['Cataphract_Shield','Cataphract_Native_Cloth_Cloak_R1']:
   o=bpy.data.objects[n];hidden.append((o,o.hide_render));o.hide_render=True
 path=frames/(label+'.png');gk.render_png(cam,path,(720,850) if kind=='full' else (900,900))
 for o,h in hidden:o.hide_render=h
 views.append({'path':str(path.relative_to(R)),'sha256':c.sha(path),'facing':facing,'kind':kind,'shield_cloak_hidden_for_diagnostic':diagnostic});print('## skirt rendered',label,flush=True)
draft='--draft' in sys.argv
if '--remaining' in sys.argv:
 cached=json.loads((OUT/'draft_media_receipt.json').read_text());assert cached['scene_sha256']==rec['sha256'],'Final draft is stale'
 for v in cached['views']:assert c.sha(R/v['path'])==v['sha256'],'Draft image changed'
for prefix,file in [('before',R/spec['source']),('after',R/rec['scene'])]:
 if '--after-only' in sys.argv and prefix=='before':continue
 bpy.ops.wm.open_mainfile(filepath=str(file))
 if '--remaining' not in sys.argv:draw(prefix+'_hip_right',1);draw(prefix+'_hip_quarter',2)
 else:
  for label,f in [('hip_right',1),('hip_quarter',2)]:
   path=frames/(prefix+'_'+label+'.png');assert path.is_file();views.append({'path':str(path.relative_to(R)),'sha256':c.sha(path),'facing':f,'kind':'hip','shield_cloak_hidden_for_diagnostic':False,'reused_matched_final_draft':True})
 if not draft:
  draw(prefix+'_hip_left_diagnostic',5,diagnostic=True);draw(prefix+'_hip_back_diagnostic',7,diagnostic=True)
  if prefix=='after':
   draw(prefix+'_mounted',2,'full');draw(prefix+'_mounted_front',3,'full');draw(prefix+'_mounted_side',1,'full');draw(prefix+'_mounted_back',7,'full')
assert c.sha(R/spec['source'])==spec['source_sha256'] and c.sha(R/rec['scene'])==rec['sha256']
(OUT/('draft_media_receipt.json' if draft else 'media_receipt.json')).write_text(json.dumps({'scene_sha256':rec['sha256'],'render':'Cycles20 / production hoplite-b lights / matched source-candidate at rest','views':views},indent=2))
