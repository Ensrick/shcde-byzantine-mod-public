from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).parent))
import belt
c=belt.c;H=Path(__file__).parent;O=Path(json.loads((H/'TASK.json').read_text())['output'])
O=O/'pilotB';O.mkdir(exist_ok=True)
n=json.loads((c.H/'scale_stationary_native.json').read_text());x,base=c.load('scale','stationary',n['scene']);data,br,_=c.action(base,'stationary',6);f=next(z for z in json.loads((c.H/'scale_stationary_fit.json').read_text()) if z['aim']==6);offset=c.np.array(f['offset_world_m']);i=list(data['indices']).index(55)
renderer=c.module('r115_pilot_renderer',H.parent/'design_r93/fit.py');cam=renderer.setup_render(12);s=c.bpy.context.scene;s.render.threads_mode='FIXED';s.render.threads=2;s.cycles.use_denoising=True;s.render.use_persistent_data=True
prefs=c.bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for dev in prefs.devices:dev.use=dev.type=='OPTIX'
s.cycles.device='GPU'
shield=next(o for o in x['copies'] if 'Seljuk_Eagle_Shield' in o.name)
views={'back':[0,-1,-.16],'quarter':[-.7,-1,-.12],'side':[1,0,-.1]}
for kind in ['before','after']:
 c.apply(x,data,br,i,'lance',offset);raw=br['sling'][i]+c.displacement(br,offset)[i];ob=x['support'][0];ob.data.vertices.foreach_set('co',raw.astype(c.np.float32).ravel());ob.data.update()
 if kind=='after':
  _,points,report=belt.apply(x,data,br,i,'lance',offset);(O/'pilot_gate.json').write_text(json.dumps(report,indent=2))
 target=c.bbox(shield).mean(0)
 for view,direction in views.items():
  renderer.old.gk.aim_camera(cam,target,direction,1.3);renderer.old.gk.render_png(cam,O/f'pilot_{kind}_{view}.png',(768,768))
print('## pilot before/after complete')
