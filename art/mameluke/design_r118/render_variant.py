"""Eight native Cycles views for one validated variant, with fixed joint poses."""
from pathlib import Path
import sys,json,re,importlib.util
import bpy,numpy as np
from mathutils import Matrix,Vector
H=Path(__file__).parent;sys.path.insert(0,str(H))
from variant_scene import setup,surface,lighting_orbit,materials
key=sys.argv[sys.argv.index('--')+1];assert re.fullmatch('[0-9a-f]{20}',key)
source=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r118/jobs');request=json.loads((source/(key+'.json')).read_text());report=setup(request['selection'])
spec=importlib.util.spec_from_file_location('r118_native_light',H.parent/'design_r93/fit.py');fit=importlib.util.module_from_spec(spec);spec.loader.exec_module(fit);cam=fit.setup_render(8);scene=bpy.context.scene;scene.render.threads_mode='FIXED';scene.render.threads=2;scene.cycles.use_denoising=True;scene.render.use_persistent_data=True
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for device in prefs.devices:device.use=device.type=='OPTIX'
scene.cycles.device='GPU';visible=[o for o in scene.objects if o.type in ['MESH','CURVE'] and not o.hide_render and o.visible_camera];points={o.name:surface(o) for o in visible};cloud=np.concatenate(list(points.values()));target=(cloud.min(0)+cloud.max(0))/2;bb=[Vector((a,b,c)) for a in [cloud[:,0].min(),cloud[:,0].max()] for b in [cloud[:,1].min(),cloud[:,1].max()] for c in [cloud[:,2].min(),cloud[:,2].max()]]
fit.old.gk.aim_camera(cam,target,[-.7,1,-.704745817],1);bpy.context.view_layer.update();camera_base=cam.matrix_world.copy();assert (cam.matrix_world.inverted()@Vector(target)).z < -20;turn=lighting_orbit(cam);spans=[]
for index in range(8):
 cam.matrix_world=Matrix.Rotation(-index*np.pi/4,4,'Z')@camera_base;bpy.context.view_layer.update();q=np.array([cam.matrix_world.inverted()@v for v in bb]);spans.append(float(max(np.ptp(q[:,0]),np.ptp(q[:,1]))*1.09))
cam.data.ortho_scale=max(spans);folder=Path('C:/CodexArtReviews/shcde-mameluke-r118/jobs')/key;folder.mkdir(parents=True,exist_ok=False);rows=[]
for index in range(8):
 turn(index);cam.matrix_world=Matrix.Rotation(-index*np.pi/4,4,'Z')@camera_base;bpy.context.view_layer.update();error=max(float(abs(surface(o)-points[o.name]).max()) for o in visible);assert error<2e-5,('Facing review changed native pose',index,error);path=folder/f'{index}.png';fit.old.gk.render_png(cam,path,(640,640));rows.append({'facing':index,'degrees':index*45,'path':str(path),'sha256':materials.sha(path),'native_surface_error':error});print('## native variant',key,index,flush=True)
report.update(images=rows,camera={'ortho_m':cam.data.ortho_scale,'target':target.tolist(),'method':'Inverse camera AND light orbit; rig stays unmodified to preserve world-space arm limits.'},installed=False)
(source/(key+'_render.json')).write_text(json.dumps(report,indent=2)+'\n')
