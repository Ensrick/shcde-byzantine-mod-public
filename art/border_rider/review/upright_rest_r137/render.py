"""Whole action at fixed cameras, native rendered pixels only."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Vector
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
args=sys.argv[sys.argv.index('--')+1:];mode=args[0];kinds=args[1:] or ['lift','relaxed']
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text())
views={'front':(0,1,-.12),'quarter':(1,1,-.15),'side':(1,0,-.12),'game':(0,.8660254,-.5)}
rows=json.loads((O/(mode+"_frames.json")).read_text()) if (O/(mode+"_frames.json")).exists() else {}
for kind in kinds:
 rec=json.loads((O/(kind+('_native_receipt.json' if mode=='native' else '_receipt.json'))).read_text());p=R/rec['candidate'];assert sha(p)==rec['candidate_sha256']
 bpy.ops.wm.open_mainfile(filepath=str(p));sc=bpy.context.scene
 rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset'])
 prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
 for d in prefs.devices:d.use=d.type=='OPTIX'
 sc.cycles.device='GPU';cam=gk.ensure_camera('R137_Upright_Review')
 a,b=rec['frame_range'];times=list(range(a,b+1)) if kind=='lift' else list(range(a,b,2));frames={}
 angles=('quarter','side','game')
 for j,f in enumerate(times):
  sc.frame_set(int(f),subframe=f%1)
  for view in angles:
   gk.aim_camera(cam,Vector((0,-.4,1.80)),Vector(views[view]),5.05)
   dest=O/f'_work/frames/{mode}/{kind}/{view}/{j+1:03d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
   gk.render_png(cam,dest,(480,480));frames[dest.relative_to(O).as_posix()]=sha(dest)
 rows[kind]=dict(candidate=rec['candidate'],candidate_sha256=sha(p),frames=frames,source_phases=times,display_fps=30 if kind=='lift' else 15)
 (O/(mode+'_frames.json')).write_text(json.dumps(rows,indent=2)+'\n')
 print('## R137 full render',mode,kind,len(times),flush=True)
