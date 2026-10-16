from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).parent))
import replay as r
c=r.c;np=r.np;H=r.H;O=r.O
case=sys.argv[sys.argv.index('--')+1];x,base,n=r.load(case);folder=O/'frames'/case;assert not folder.exists();folder.mkdir(parents=True)
renderer=c.module('r115_production_renderer',H.parent/'design_r93/fit.py');cam=renderer.setup_render(8);s=c.bpy.context.scene;s.render.threads_mode='FIXED';s.render.threads=2;s.cycles.use_denoising=True;s.render.use_persistent_data=True
prefs=c.bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for dev in prefs.devices:dev.use=dev.type=='OPTIX'
s.cycles.device='GPU';shield=next(o for o in x['copies'] if 'Seljuk_Eagle_Shield' in o.name);images=[];checks=[]
for aim in range(8):
 data,br,offset,cache=r.action(x,base,aim);proofi=list(data['indices']).index(55)
 # Reopened actual source/gear, exact cached support surfaces, both loadouts.
 for phase in [0,55,119,120]:
  i=list(data['indices']).index(phase)
  for weapon in ['saber','lance']:
   check=r.apply(x,data,br,offset,cache,i,weapon);assert all(o.hide_render==(weapon=='saber') for o in x['support']);assert x['new_lance'].hide_render==(weapon=='saber');assert x['old_lance'].hide_render
   for ob,role in zip(x['support'],['sling','cuffs']):
    q,_=c.surface(ob);assert float(np.abs(q-cache[role][i]).max())<1e-6
   checks.append({'aim':aim,'phase':phase,'weapon':weapon,'pose':check})
 shots=[(proofi,'back','proof','lance'),(proofi,'quarter','proof','lance')]
 if aim==6:shots += [(i,'back','loop','lance') for i,phase in enumerate(data['indices']) if phase<120 and phase%3==0]+[(proofi,'back','proof','saber')]
 for i,view,kind,weapon in shots:
  r.apply(x,data,br,offset,cache,i,weapon);target=c.bbox(shield).mean(0);direction=[0,-1,-.16] if view=='back' else [-.7,-1,-.12];renderer.old.gk.aim_camera(cam,target,direction,1.65 if kind=='loop' else 1.40);path=folder/f'{aim}_{kind}_{weapon}_{view}_{int(data["indices"][i]):03d}.png';assert not path.exists();s.cycles.samples=4 if kind=='loop' else 8;renderer.old.gk.render_png(cam,path,(448,448) if kind=='loop' else (640,640));images.append({'aim':aim,'kind':kind,'weapon':weapon,'view':view,'index':int(data['indices'][i]),'path':str(path),'sha256':c.sha(path)})
 assert all(c.stamp(c.bpy.data.objects[name])==value for name,value in n['appearance_fingerprints'].items());print('## rendered',case,aim,flush=True)
 (H/(case+'_render.json')).write_text(json.dumps({'native':n,'images':images,'readback':checks,'duration_ms':4000,'fps':10,'scope':'Close shield/strap proofs in all eight relative aims; complete aim6 loop. Exact native samples, no game.'},indent=2)+'\n')
print('## render complete',case,flush=True)
