"""Eight-facing native lower/upper proof at a rear-aim full draw; gated wrapper."""
from pathlib import Path
import sys,json
import bpy,numpy as np
from mathutils import Matrix,Vector
H=Path(__file__).parent;sys.path.insert(0,str(H));import layer_setup as layer
sys.path.insert(0,str(H.parent/'design_r118'));from variant_scene import lighting_orbit
f=layer.motion;c=f.c;argument=sys.argv[sys.argv.index('--')+1];style=argument.split(':')[0];rebuild=argument.endswith(':rebuild');anatomy=argument.endswith(':anatomy') or rebuild;repair=argument.endswith(':corrected') or anatomy;suffix='_layer_anatomy' if anatomy else '_layer_corrected' if repair else '_layer';assert style in ['scale','lamellar'];n=json.loads((H/(style+'_audit.json')).read_text());renderer=c.module('r116_layer_light',H.parent/'design_r93/fit.py');out=Path('C:/CodexArtReviews/shcde-mameluke-r116')/('layers_anatomy' if anatomy else 'layers_corrected' if repair else 'layers')/style;out.mkdir(parents=True,exist_ok=True);rows=[];classifications=[]
if repair and not rebuild:
 prior=json.loads((H/(style+'_layer_delivery.json')).read_text());delivered={Path(r['path']).name:r for r in prior['deliverables']}
 needed=[f'{row["weapon"]}_{row["mode"]}_{row["facing"]}.webp' for row in prior['source']['images'] if row['mode'] in (['full'] if anatomy else ['full','upper'])]
 rebuild=not all(Path(delivered[name]['path']).exists() for name in needed)
if repair and not rebuild:
 for row in prior['source']['images']:
  if row['mode'] not in (['full'] if anatomy else ['full','upper']):continue
  old=delivered[f'{row["weapon"]}_{row["mode"]}_{row["facing"]}.webp'];assert c.sha(old['path'])==old['sha256'];rows.append({**row,'path':old['path'],'sha256':old['sha256'],'reused_lossless_native_reference':True,'original_png_sha256':row['sha256']})
for weapon in ['saber','lance']:
 for mode in (['full','lower','upper','semantic_lower'] if rebuild else ['lower','upper','semantic_lower'] if anatomy else ['lower','semantic_lower'] if repair else ['full','lower','upper','semantic_lower']):
  x,base=c.load(style,'riding',n['scene']);up,br,offset,support=f.r.action(x,base,6);indices=list(up['indices']);check=f.apply(x,up,base,br,support,indices.index(55),indices.index(9),offset,weapon);classifications.append({'weapon':weapon,'mode':mode,'parts':layer.partition(x),'bindings':layer.materials(mode)});cam=renderer.setup_render(8);s=bpy.context.scene;s.render.threads_mode='FIXED';s.render.threads=2;s.cycles.use_denoising=True;s.cycles.seed=116;s.cycles.transparent_max_bounces=64;s.render.use_persistent_data=True
  prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
  for d in prefs.devices:d.use=d.type=='OPTIX'
  s.cycles.device='GPU';renderer.old.gk.aim_camera(cam,(0,0,1.4),[-.7,1,-.704745817],4.6);bpy.context.view_layer.update();baseline=cam.matrix_world.copy();assert (cam.matrix_world.inverted()@Vector((0,0,1.4))).z < -20;turn=lighting_orbit(cam);visible=[o for o in s.objects if o.type in ['MESH','CURVE'] and not o.hide_render and o.visible_camera];vertices={o.name:c.surface(o)[0] for o in visible}
  for facing in range(8):
   turn(facing);cam.matrix_world=Matrix.Rotation(-facing*np.pi/4,4,'Z')@baseline;bpy.context.view_layer.update();error=max(float(abs(c.surface(o)[0]-vertices[o.name]).max()) for o in visible);assert error<2e-5;path=out/f'{weapon}_{mode}_{facing}.png';assert not path.exists();renderer.old.gk.render_png(cam,path,(512,512));rows.append({'weapon':weapon,'mode':mode,'facing':facing,'path':str(path),'sha256':c.sha(path),'pose':check,'orbit_surface_error':error})
  (H/(style+suffix+'_render.json')).write_text(json.dumps({'images':rows,'classifications':classifications,'scope':'Representative rear-relative aim6, held draw55 and independent gait9, eight horse facings per loadout. Human faces above anatomical bind-waist are upper even if imported weights say pelvis; geometry and weights unchanged. Fully upper meshes excluded from camera only with shadow/GI retained;64 transparent bounces for mixed meshes. Not all64 exported shooting combinations or a final runtime layer bank.'},indent=2)+'\n');print('## layer proofs',style,weapon,mode,flush=True)
