from pathlib import Path
import importlib.util,json,sys
H=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('r115_source',H.parent/'design_r114/common.py');c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
O=Path(json.loads((H/'TASK.json').read_text())['output']);O.mkdir(exist_ok=True)
case='scale_stationary';aim=1
n=json.loads((c.H/(case+'_native.json')).read_text());assert c.sha(n['scene'])==n['sha256']
x,base=c.load('scale','stationary',n['scene']);data,br,src=c.action(base,'stationary',aim);fit=next(r for r in json.loads((c.H/(case+'_fit.json')).read_text()) if r['aim']==aim);i=list(data['indices']).index(55);c.apply(x,data,br,i,'lance',c.np.array(fit['offset_world_m']))
inventory=[]
for ob in c.bpy.context.scene.objects:
    if ob.type=='MESH' and not ob.hide_render:
        inventory.append({'name':ob.name,'verts':len(ob.data.vertices),'bbox':c.bbox(ob).tolist(),'materials':[s.material.name if s.material else None for s in ob.material_slots],'parent':ob.parent.name if ob.parent else None,'bone':ob.parent_bone})
(O/'inventory.json').write_text(json.dumps({'scene':n,'setup':json.loads(c.bpy.context.scene['Mameluke_R112_Setup']),'carry':json.loads(c.bpy.context.scene['Mameluke_R113_Setup']),'visible':inventory},indent=2))
shield=next(o for o in x['copies'] if 'Seljuk_Eagle_Shield' in o.name)
q,t=c.surface(shield);s,st=c.surface(x['support'][0]);c.np.savez_compressed(O/'baseline_surfaces.npz',shield=q,shield_tri=t,sling=s,sling_tri=st,shield_matrix=c.np.array(shield.matrix_world))
renderer=c.module('r115_inspection_renderer',H.parent/'design_r93/fit.py');cam=renderer.setup_render(8);sc=c.bpy.context.scene;sc.render.threads_mode='FIXED';sc.render.threads=2;sc.cycles.use_denoising=True;sc.render.use_persistent_data=True
prefs=c.bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for dev in prefs.devices:dev.use=dev.type=='OPTIX'
sc.cycles.device='GPU'
target=c.bbox(shield).mean(0)
for view,dir in {'back':[0,-1,-.16],'quarter_back':[-.7,-1,-.12],'side':[1,0,-.1]}.items():
    renderer.old.gk.aim_camera(cam,target,dir,1.35);renderer.old.gk.render_png(cam,O/('baseline_'+view+'.png'),(768,768))
print('## native inventory and three close views saved',flush=True)
