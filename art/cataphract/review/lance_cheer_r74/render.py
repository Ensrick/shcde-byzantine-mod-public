"""Native current materials, complete motion, three cameras and five-angle stills."""
from pathlib import Path
import bpy,json,sys,hashlib
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
receipt=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));p=R/receipt['scene']
assert hashlib.sha256(p.read_bytes()).hexdigest()==receipt['sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));scene=bpy.context.scene
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text(encoding='utf-8'))
rs.setup_render(cfg,6);rs.setup_lights(cfg,cfg['lighting']['preset']);scene.render.threads=2
cam=gk.ensure_camera('R74 Lance Cheer Native Review')
views={'quarter':(.72,.7,-.25),'right':(1,0,-.13),'rear_quarter':(.6,-.75,-.22),'front':(0,1,-.13),'left':(-1,0,-.13)}
rows=[]
for name,direction in views.items():
 frames=list(range(0,181,2)) if name in ['quarter','right'] else (list(range(0,181,4)) if name=='rear_quarter' else [0,26,52,77,103,129,154,180])
 for f in frames:
  scene.frame_set(f);bpy.context.view_layer.update()
  gk.aim_camera(cam,(0,-.08,2.0),direction,4.3)
  path=W/'renders'/name/f'p{f:03d}.png'
  gk.render_png(cam,path,(480,640));rows.append({'view':name,'frame':f,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
  if f%20==0:print('## native cheer render',name,f,flush=True)
for f in [0,60,100,150]:
 scene.frame_set(f);bpy.context.view_layer.update()
 pole=bpy.data.objects['Cataphract_Lance']
 target=pole.matrix_world@Vector((0,0,1.375))+Vector((0,0,.12))
 gk.aim_camera(cam,target,(.8,.7,-.15),1.25)
 path=W/'renders'/'grip'/f'p{f:03d}.png'
 gk.render_png(cam,path,(640,640));rows.append({'view':'grip','frame':f,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
 print('## native lance grip render',f,flush=True)
(H/'render_receipt.json').write_text(json.dumps({'scene_sha256':receipt['sha256'],'fps_source':40,'period_frames':180,'native_cycles_samples':6,'lighting_preset':cfg['lighting']['preset'],'resolution':[480,640],'rows':rows},indent=2)+'\n',encoding='utf-8')
print('## complete native cheer views ready',len(rows),flush=True)
