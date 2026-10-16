from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from adopt import *
fit=module('r113_native_render',H.parent/'design_r93/fit.py');rows=[]
for style in ['scale','lamellar']:
    x,data,br=load(style,'riding');i=list(data['indices']).index(55);checks=apply(x,data,br,i,'lance');cam=fit.setup_render(4);s=bpy.context.scene;s.render.threads_mode='FIXED';s.render.threads=2;s.cycles.use_denoising=True
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
    for d in prefs.devices:d.use=d.type=='OPTIX'
    s.cycles.device='GPU'
    for view,direction in {'quarter':[.72,.7,-.24],'back':[0,-1,-.16],'side':[1,0,-.16]}.items():
        path=O/(style+'_pilot_'+view+'.png');assert not path.exists();fit.old.gk.aim_camera(cam,[0,0,1.75],direction,4.7);fit.old.gk.render_png(cam,path,(640,640));rows.append({'style':style,'view':view,'path':str(path),'checks':checks})
(H/'pilot_receipt.json').write_text(json.dumps(rows,indent=2)+'\n')
