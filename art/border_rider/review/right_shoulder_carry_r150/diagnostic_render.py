"""Private stills for fitting inspection; not complete-motion acceptance."""
import sys,json
from pathlib import Path
import bpy
from mathutils import Vector
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(R/'art/hoplite/sprites'),str(R/'art/tools'),str(R/'art/border_rider/review/stowed_lance_r144')]
import render_sprites as rs,gear_kit as gk,inspect_fitting as read
bank=json.loads((O/'fitting_manifest_c.json').read_bytes());cfg=json.loads((R/'art/border_rider/game_ready_r138/inputs.json').read_bytes())['config']
for row in bank['sources']:
    source=R/row['candidate'];assert read.sha(source)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(source));sc=bpy.context.scene;rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset']);prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
    for d in prefs.devices:d.use=d.type=='OPTIX'
    sc.cycles.device='GPU';cam=gk.ensure_camera('R150_Diagnostic')
    for f in (691,731,751,781):
        read.frame(f)
        for name,v in {'right':(1,0,-.15),'rear':(0,-1,-.16),'front':(1,1,-.5)}.items():
            gk.aim_camera(cam,Vector((0,-.2,1.55)),Vector(v),4.1);dest=O/'_work/diagnostic_c'/row['id']/(str(f)+'_'+name+'.png');dest.parent.mkdir(parents=True,exist_ok=True);gk.render_png(cam,dest,(400,600))
        print('## R150 DIAGNOSTIC',row['id'],f,flush=True)
