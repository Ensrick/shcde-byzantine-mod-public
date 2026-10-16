from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).parent))
import independent as f
c=f.c;np=f.np;H=Path(__file__).parent;O=Path(json.loads((H/'TASK.json').read_text())['output']);style=sys.argv[sys.argv.index('--')+1]
n=json.loads((H/(style+'_audit.json')).read_text());assert c.sha(n['scene'])==n['sha256'];x,base=c.load(style,'riding',n['scene']);review=Path('C:/CodexArtReviews/shcde-mameluke-r116');folder=review/'clock_frames'/style;folder.mkdir(parents=True,exist_ok=True);relocation=json.loads((H/'media_relocation.json').read_text()) if (H/'media_relocation.json').exists() else {'files':[]};verified={r['path']:r['sha256'] for r in relocation['files'] if 'path' in r}
renderer=c.module('r116_clock_lighting',H.parent/'design_r93/fit.py');cam=renderer.setup_render(4);s=c.bpy.context.scene;s.render.threads_mode='FIXED';s.render.threads=2;s.cycles.use_denoising=True;s.render.use_persistent_data=True
prefs=c.bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for d in prefs.devices:d.use=d.type=='OPTIX'
s.cycles.device='GPU';images=[]
for aim in range(8):
 up,br,offset,support=f.r.action(x,base,aim);indices=list(up['indices']);shots=[]
 for weapon in ['saber','lance']:
  shots += [('proof',55,9,weapon,'game'),('proof',55,9,weapon,'back')]
  if aim in [0,6]:shots += [('loop',phase,(phase+6)%24,weapon,'quarter') for phase in range(0,120,3)]
  if aim==6:shots += [('held_draw',55,g,weapon,'quarter') for g in range(0,24,3)]
 for kind,phase,gait,weapon,view in shots:
  check=f.apply(x,up,base,br,support,indices.index(phase),indices.index(gait),offset,weapon);direction={'quarter':[.72,.7,-.24],'game':[-.7,1,-.704745817],'back':[0,-1,-.16]}[view];renderer.old.gk.aim_camera(cam,(0,0,1.4),direction,4.4);s.cycles.samples=8 if kind=='proof' else 4;path=folder/f'{aim}_{weapon}_{kind}_{phase:03d}_{gait:02d}_{view}.png';reused=path.exists()
  if reused:assert str(path) in verified and c.sha(path)==verified[str(path)],('Unverified existing frame',path)
  else:renderer.old.gk.render_png(cam,path,(640,640) if kind=='proof' else (448,448))
  images.append({'aim':aim,'weapon':weapon,'kind':kind,'shot_index':phase,'gait_index':gait,'view':view,'path':str(path),'sha256':c.sha(path),'native_pose':check,'reused_verified_prior_frame':reused})
 (H/(style+'_clock_render_resumed.json')).write_text(json.dumps({'native':{'scene':n['scene'],'sha256':n['sha256']},'images':images,'loop_duration_ms':4000,'held_draw_duration_ms':800,'fps':10,'installed':False},indent=2)+'\n');print('## clock previews',style,aim,flush=True)
assert all(c.stamp(c.bpy.data.objects[name])==v for name,v in n['protected_appearance'].items());print('## complete clock preview',style,flush=True)
