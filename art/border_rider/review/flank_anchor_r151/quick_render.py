"""Private fitting diagnostic; not cleared source media or author acceptance."""
import sys,json
from pathlib import Path
import bpy
from mathutils import Vector
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(R/'art/hoplite/sprites'),str(R/'art/tools'),str(R/'art/border_rider/review/stowed_lance_r144')]
import render_sprites as rs,gear_kit as gk,inspect_fitting as read
row=json.loads((O/'fitting_manifest.json').read_bytes())['sources'][0];path=R/row['candidate'];assert read.sha(path)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(path));cfg=json.loads((R/'art/border_rider/game_ready_r138/inputs.json').read_bytes())['config'];rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset']);sc=bpy.context.scene;prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for d in prefs.devices:d.use=d.type=='OPTIX'
sc.cycles.device='GPU';sc.render.threads_mode='FIXED';sc.render.threads=2;cam=gk.ensure_camera('R151_DIAGNOSTIC_ONLY')
for f in (691,731,751,781):
 read.frame(f)
 for view,direction in {'right':(1,0,-.15),'rear':(0,-1,-.16),'front_quarter':(1,1,-.5)}.items():
  gk.aim_camera(cam,Vector((0,-.2,1.55)),Vector(direction),4.1);dest=O/'_work/diagnostic'/view/(str(f)+'.png');dest.parent.mkdir(parents=True,exist_ok=True);gk.render_png(cam,dest,(360,540))
print('## R151 diagnostic frames rendered',flush=True)
