"""Full-horse native materials plus close front/side attachment review."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Vector
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
rec=json.loads((O/'fit_receipt.json').read_text());src=R/rec['candidate'];assert sha(src)==rec['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(src));sc=bpy.context.scene
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,cfg['lighting']['preset'])
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for d in prefs.devices:d.use=d.type=='OPTIX'
sc.cycles.device='GPU';cam=gk.ensure_camera('R135_Bow_Mount_Review')
views={'front':(0,1,-.12),'quarter':(1,1,-.15),'side':(1,0,-.12),'back':(0,-1,-.12),'case_side':(-1,0,-.12),'game':(0,.8660254,-.5)}
hashes={};probe='--probe' in sys.argv
for i in ((0,) if probe else range(24)):
 sc.frame_set(sc.frame_start+i)
 for view,direction in views.items():
  if not probe and view not in ('front','quarter','game') and i not in (0,6,12,18):continue
  gk.aim_camera(cam,Vector((0,-.36,1.38)),Vector(direction),4.5)
  dest=O/f'_work/frames/{view}/{i+1:03d}.png';dest.parent.mkdir(parents=True,exist_ok=True);gk.render_png(cam,dest,(640,640));hashes[dest.relative_to(O).as_posix()]=sha(dest)
 print('## R135 native frame',i,flush=True)
# Close native geometry, independent of the full-horse camera framing.
sc.frame_set(sc.frame_start)
for view in ('front','case_side','quarter'):
 gk.aim_camera(cam,Vector((.12,-.03,1.35)),Vector(views[view]),2.15)
 dest=O/f'_work/close/{view}.png';dest.parent.mkdir(parents=True,exist_ok=True);gk.render_png(cam,dest,(720,720));hashes[dest.relative_to(O).as_posix()]=sha(dest)
(O/('probe_frames.json' if probe else 'native_frames.json')).write_text(json.dumps({'candidate':rec['candidate'],'candidate_sha256':sha(src),'frames':hashes,'fps':30,'samples':1 if probe else 24,'native_materials_and_lights':True,'author_review':'pending','installed':False},indent=2)+'\n')
