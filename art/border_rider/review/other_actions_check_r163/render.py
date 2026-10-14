"""Render untouched fitted action sources through their original native Cycles path."""
import hashlib,json,sys,time
from pathlib import Path
import bpy
from mathutils import Vector
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
data=json.loads((O/'inputs.json').read_bytes());cfgpath=R/data['render_config'];assert sha(cfgpath)==data['render_config_sha256'];cfg=json.loads(cfgpath.read_bytes())
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
views={'quarter':(1,1,-.18),'saddle_side':(-1,0,-.15)}
for row in data['actions']:
 if args and row['id'] not in args:continue
 src=R/row['source'];assert sha(src)==row['source_sha256']
 bpy.ops.wm.open_mainfile(filepath=str(src));sc=bpy.context.scene
 rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset'])
 prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
 assert any(d.type=='OPTIX' for d in prefs.devices)
 for d in prefs.devices:d.use=d.type=='OPTIX'
 sc.cycles.device='GPU';sc.render.threads_mode='FIXED';sc.render.threads=2
 cam=gk.ensure_camera('R163_Equipment_Review');a,b=row['frame_range'];duration=(b-a)/row['source_fps'];n=round(duration*row['preview_fps']);phases=[a+i*row['source_fps']/row['preview_fps'] for i in range(n)];phases.append(float(b))
 frames=[];start=time.time()
 for i,f in enumerate(phases):
  sc.frame_set(int(f),subframe=f-int(f))
  for view,direction in views.items():
   gk.aim_camera(cam,Vector((0,-.36,1.38)),Vector(direction),5.3)
   dest=O/'_work/frames'/row['id']/view/f'{i:03d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
   if not dest.exists():gk.render_png(cam,dest,(480,560))
   frames.append(dict(view=view,index=i,phase=f,file=dest.relative_to(O).as_posix(),sha256=sha(dest)))
  if i%15==0:print('R163',row['id'],i+1,'/',len(phases),'phases',round(time.time()-start,1),'s',flush=True)
 assert sha(src)==row['source_sha256']
 report=dict(id=row['id'],source=row['source'],source_sha256=row['source_sha256'],source_unchanged=True,frame_range=row['frame_range'],source_fps=row['source_fps'],preview_fps=row['preview_fps'],duration_seconds=duration,phases=phases,frames=frames,views=views,lighting=cfg['lighting']['preset'],cycles_samples=8,resolution=[480,560],geometry_material_motion_edits=False,installed=False)
 (O/(row['id']+'_render.json')).write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
 print('R163 COMPLETE',row['id'],len(frames),'native frames',round(time.time()-start,1),'s',flush=True)
