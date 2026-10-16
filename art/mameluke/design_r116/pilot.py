from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).parent))
import independent as f
c=f.c;np=f.np;H=Path(__file__).parent;O=Path(json.loads((H/'TASK.json').read_text())['output'])
x,base,n=f.r.load('scale_riding');up,br,offset,support=f.r.action(x,base,6);indices=list(up['indices']);rows=[]
for phase in [0,25,55,70,90,119]:
 for gait in [0,6,12,18]:rows.append(f.apply(x,up,base,br,support,indices.index(phase),indices.index(gait),offset))
(H/'pilot2_readback.json').write_text(json.dumps(rows,indent=2)+'\n')
renderer=c.module('r116_pilot_lighting',H.parent/'design_r93/fit.py');cam=renderer.setup_render(8);s=c.bpy.context.scene;s.render.threads_mode='FIXED';s.render.threads=2;s.cycles.use_denoising=True;s.render.use_persistent_data=True
prefs=c.bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for dev in prefs.devices:dev.use=dev.type=='OPTIX'
s.cycles.device='GPU'
folder=O/'pilot2';assert not folder.exists();folder.mkdir()
for gait in [0,6,12,18]:
 f.apply(x,up,base,br,support,indices.index(55),indices.index(gait),offset)
 for view,d in {'game':[-.7,1,-.704745817],'side':[1,0,-.16],'back':[0,-1,-.16]}.items():
  renderer.old.gk.aim_camera(cam,(0,0,1.35),d,4.4);renderer.old.gk.render_png(cam,folder/f'draw55_gait{gait}_{view}.png',(640,640))
print('##24 independent full-pose readbacks and12 native pilot views ready',flush=True)
