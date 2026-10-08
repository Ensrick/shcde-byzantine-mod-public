"""Native Cycles material review; no sprite export or 2D asset editing."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Vector
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text())
rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset'])
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for d in prefs.devices:d.use=d.type=='OPTIX'
sc=bpy.context.scene;sc.cycles.device='GPU'
cam=gk.ensure_camera('R133_Riding_Review')
views={'quarter':(1,1,-.15),'side':(1,0,-.12),'front':(0,1,-.12),'back':(0,-1,-.12),'shield_side':(-1,0,-.12),'game':(0,.8660254,-.5)}
probe='--probe' in sys.argv
start=sc.frame_start;n=24
indices=(0,) if probe else range(n)
hashes={}
for i in indices:
 sc.frame_set(start+i)
 for view,direction in views.items():
  if not probe and view not in ('quarter','game') and i not in (0,6,12,18):continue
  gk.aim_camera(cam,Vector((0,-.36,1.38)),Vector(direction),4.5)
  dest=O/('_work/probe' if probe else '_work/frames')/view/f'{i+1:03d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
  gk.render_png(cam,dest,(640,640));hashes[dest.relative_to(O).as_posix()]=sha(dest)
 print('R133 render',i,'of',n,flush=True)
(O/('probe_frames.json' if probe else 'native_frames.json')).write_text(json.dumps({'scene':str(Path(bpy.data.filepath).relative_to(R)),'scene_sha256':sha(bpy.data.filepath),'frames':hashes,'fps':30,'cycle_samples':n,'source_start':start,'views':views,'render':'Cycles12 OPTIX, unchanged atlas lighting/materials, full horse','author_review':'pending','installed':False},indent=2)+'\n')
