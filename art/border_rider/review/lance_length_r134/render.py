"""Fixed-camera native Cycles review of the equipment-only extension."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Vector
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text())
views={'quarter':(1,1,-.15),'side':(1,0,-.12),'front':(0,1,-.12),'back':(0,-1,-.12),'shield_side':(-1,0,-.12),'game':(0,.8660254,-.5)}
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['riding']
results=json.loads((O/'native_frames.json').read_text()) if (O/'native_frames.json').exists() else {}
for action in args:
 rec=json.loads((O/(action+'_receipt.json')).read_text());p=R/rec['candidate'];assert sha(p)==rec['candidate_sha256']
 bpy.ops.wm.open_mainfile(filepath=str(p));sc=bpy.context.scene
 rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset'])
 prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
 for d in prefs.devices:d.use=d.type=='OPTIX'
 sc.cycles.device='GPU';cam=gk.ensure_camera('R134_Length_Review')
 start,end=sc.frame_start,sc.frame_end
 if action=='riding':phases=list(range(24));step=1
 elif action=='medium':phases=list(range(30));step=(end-start)/30
 else:phases=[0,1];step=end-start
 hashes={}
 for i in phases:
  f=start+i*step;sc.frame_set(int(f),subframe=f-int(f))
  chosen=views if action=='riding' else {k:views[k] for k in ('quarter','game')}
  for view,direction in chosen.items():
   if action=='riding' and view not in ('quarter','game') and i not in (0,6,12,18):continue
   gk.aim_camera(cam,Vector((0,-.36,1.38)),Vector(direction),4.5)
   dest=O/f'_work/frames/{action}/{view}/{i+1:03d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
   gk.render_png(cam,dest,(640,640));hashes[dest.relative_to(O).as_posix()]=sha(dest)
  print('## R134 render',action,i,'/',len(phases),flush=True)
 results[action]={'scene':rec['candidate'],'scene_sha256':sha(p),'frames':hashes,'sample_fps':30 if len(phases)>2 else None,'source_frame_range':[start,end],'source_fps':sc.render.fps}
 (O/'native_frames.json').write_text(json.dumps(results,indent=2)+'\n')
