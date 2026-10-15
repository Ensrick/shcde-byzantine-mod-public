from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from outfit import *
from mathutils import Vector
fit=load('r112_render_fit',H.parent/'design_r93/fit.py')
rec=json.loads((H/'capture_receipt.json').read_text())
style=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'scale';mode='stationary'
record=rec[mode+'_forward'];assert sha(record['cache'])==record['sha256']
with np.load(record['cache']) as d:data={k:d[k] for k in d.files}
x=open_style(style);install_mode(x,mode,record)
cam=fit.setup_render(8);s=bpy.context.scene;s.render.threads_mode='FIXED';s.render.threads=2;s.cycles.use_denoising=True
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for dev in prefs.devices:dev.use=dev.type=='OPTIX'
s.cycles.device='GPU'
rows=[]
for phase in [0,55,99]:
    i=record['indices'].index(phase);check=apply(x,data,i,'lance')
    for view,direction,ortho,target in [('quarter',[.72,.7,-.24],4.5,[0,0,1.4]),('right',[1,0,-.16],4.5,[0,0,1.4]),('arm',[.8,.7,-.2],1.25,((x['rig'].matrix_world@x['rig'].pose.bones['hand_r'].matrix).translation+Vector((-.1,0,.08))).to_tuple())]:
        fit.old.gk.aim_camera(cam,target,direction,ortho);file=O/('pilot_'+style+'_'+view+'_'+str(phase)+'.png');assert not file.exists()
        fit.old.gk.render_png(cam,file,(640,640));rows.append({'path':str(file),'sha256':sha(file),'phase':phase,'view':view,'check':check})
(H/(style+'_pilot.json')).write_text(json.dumps({'images':rows,'weight_adapter':x['weight_adapter'],'current_palette_roles':x['palette']},indent=2)+'\n')
