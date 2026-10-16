"""Early native full-draw proof of the hardest rear shot, before bulk media."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
rows=[];renderer=module('r114_pilot_lighting',H.parent/'design_r93/fit.py');folder=O/'pilot';assert not folder.exists();folder.mkdir()
for style in ['scale','lamellar']:
    x,base=load(style,'stationary');data,br,_=action(base,'stationary',4);fit=next(r for r in json.loads((H/(style+'_stationary_fit.json')).read_text()) if r['aim']==4);check=apply(x,data,br,list(data['indices']).index(55),'lance',np.array(fit['offset_world_m']));cam=renderer.setup_render(8);s=bpy.context.scene;s.render.threads_mode='FIXED';s.render.threads=2;s.cycles.use_denoising=True
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
    for d in prefs.devices:d.use=d.type=='OPTIX'
    s.cycles.device='GPU';bb=np.array(fit['bounds']);target=bb.mean(0)
    for view,direction in {'quarter':[.72,.7,-.24],'rear':[0,-1,-.16],'side':[-1,0,-.16]}.items():
        renderer.old.gk.aim_camera(cam,target,direction,1);bpy.context.view_layer.update();corners=[Vector((a,b,c)) for a in bb[:,0] for b in bb[:,1] for c in bb[:,2]];q=np.array([cam.matrix_world.inverted()@v for v in corners]);ortho=float(max(np.ptp(q[:,0]),np.ptp(q[:,1]))*1.10);renderer.old.gk.aim_camera(cam,target,direction,ortho);dest=folder/(style+'_'+view+'.png');renderer.old.gk.render_png(cam,dest,(640,640));rows.append({'style':style,'aim':4,'view':view,'path':str(dest),'sha256':sha(dest),'checks':check})
(H/'pilot_receipt.json').write_text(json.dumps(rows,indent=2)+'\n')
