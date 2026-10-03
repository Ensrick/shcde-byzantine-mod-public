import bpy,sys,json,math,numpy as np
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/poll_blinders_r9'
sys.path[:0]=[str(HERE),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import model,common as c,gear_kit as gk,render_sprites as rs
spec=json.loads((HERE/'contract.json').read_text());rec=json.loads((OUT/'manifest.json').read_text())
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());frames=OUT/'frames';frames.mkdir(exist_ok=True)
views=[];cameras={}
def draw(label,facing,kind='head'):
 rs.setup_render(cfg,16);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene;sc.render.threads=2
 sc.render.use_motion_blur=False;sc.render.use_border=False
 bpy.data.objects['Review_Turntable'].rotation_euler.z=math.radians((3-facing)*45);bpy.context.view_layer.update()
 elevation=18 if kind!='poll' else 65
 direction=Vector((0,math.cos(math.radians(elevation)),-math.sin(math.radians(elevation))))
 if (facing,kind) not in cameras:
  if kind=='full':
   pts=[]
   for o in sc.objects:
    if o.type=='MESH' and not o.hide_render and o.name!='Ground':
     co,tr=gk.world_mesh(o)
     if len(tr):pts.append(co[np.unique(tr)])
   p=np.concatenate(pts);up=Vector((0,math.sin(math.radians(elevation)),math.cos(math.radians(elevation))))
   yp=p@np.array(up);xp=p[:,0];dp=p@np.array(direction)
   target=Vector((float((xp.min()+xp.max())*.5),0,0))+up*float((yp.min()+yp.max())*.5)+direction*float(dp.mean())
   scale=float(max(np.ptp(yp),np.ptp(xp)/(640/760))*1.09)
  elif kind=='poll':
   rig=bpy.data.objects['AnimalArmature'];target=rig.matrix_world@rig.pose.bones['Head'].matrix@Vector((0,-.04,.065));scale=.36
  else:
   rig=bpy.data.objects['AnimalArmature'];target=rig.matrix_world@Vector((0,-1.09,1.52));scale=.91
  cameras[(facing,kind)]=(target,scale)
 target,scale=cameras[(facing,kind)];cam=gk.ensure_camera('Cataphract_R9_Head_Review')
 gk.aim_camera(cam,target,direction,scale);path=frames/(label+'.png')
 gk.render_png(cam,path,(640,760) if kind=='full' else (800,800))
 views.append({'path':str(path.relative_to(R)),'sha256':c.sha(path),'facing':facing,'kind':kind})
 print('## poll/blinders rendered',label,flush=True)
draft='--draft' in sys.argv
bpy.ops.wm.open_mainfile(filepath=str(R/spec['source']))
if not draft:
 for f,key in [(1,'side'),(3,'front'),(2,'threequarter')]:draw('before_'+key,f)
 draw('before_poll',3,'poll')
bpy.ops.wm.open_mainfile(filepath=str(R/rec['scene']))
for f,key in [(1,'side'),(3,'front'),(2,'threequarter')]:draw('after_'+key,f)
draw('after_poll',3,'poll')
if not draft:draw('after_complete',2,'full')
assert c.sha(R/spec['source'])==spec['source_sha256'] and c.sha(R/rec['scene'])==rec['sha256']
(OUT/('draft_media_receipt.json' if draft else 'media_receipt.json')).write_text(json.dumps({'scene_sha256':rec['sha256'],'render':'Cycles16 / production hoplite-b lights / matched cameras','views':views},indent=2))
