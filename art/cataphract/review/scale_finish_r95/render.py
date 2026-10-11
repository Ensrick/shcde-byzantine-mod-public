from pathlib import Path
import bpy,json,sys,numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';A=sys.argv[-1]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c,render_sprites as rs
rec=json.loads((H/(A+'_scene_receipt.json')).read_text());assert c.sha(R/rec['scene'])==rec['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(R/rec['scene']));s=bpy.context.scene;cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,24);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices();gpu=[d for d in prefs.devices if d.type=='OPTIX'];assert gpu
for d in prefs.devices:d.use=d in gpu
s.cycles.device='GPU';frames=list(range(rec['frames'][0],rec['frames'][1] if A not in ['death','arrow'] else rec['frames'][1]+1,2));cameras=json.loads((H/(A+'_checks.json')).read_text())['framing'];cam=gk.ensure_camera('R95 Complete Native Review');outputs=[]
for finish,views in [('steel',['quarter','side']),('gold',['quarter'])]:
 if finish=='gold':
  for ob in s.objects:
   if 'R95_gilded_slots' in ob:
    for slot,name in zip(ob.material_slots,json.loads(ob['R95_gilded_slots'])):slot.material=bpy.data.materials[name]
  mace=bpy.data.objects['Cataphract_Mace']
  if not mace.hide_render:
   gold=bpy.data.materials.get(mace['cataphract_gilded_material']);assert gold;mace.material_slots[0].material=gold
 for view in views:
  v=cameras[view];gk.aim_camera(cam,v['target'],v['direction'],v['ortho'])
  for j,f in enumerate(frames):
   s.frame_set(f);bpy.context.view_layer.update();dest=W/'renders'/A/(finish+'_'+view)/f'p{f:03d}.png';gk.render_png(cam,dest,(480,480));outputs.append({'path':dest.relative_to(R).as_posix(),'sha256':c.sha(dest),'frame':f})
   if j%20==0:print('## R95 render',A,finish,view,j,'/',len(frames),flush=True)
 # Additional full-size rear/other-quarter contextual evidence at nine complete phases.
 if finish=='steel':
  v=cameras['opposite'];gk.aim_camera(cam,v['target'],v['direction'],v['ortho'])
  for f in np.linspace(*rec['frames'],9):
   s.frame_set(int(f),subframe=float(f)%1);bpy.context.view_layer.update();dest=W/'renders'/A/'opposite'/f'p{f:06.2f}.png';gk.render_png(cam,dest,(640,640));outputs.append({'path':dest.relative_to(R).as_posix(),'sha256':c.sha(dest),'frame':float(f)})
(H/(A+'_render_receipt.json')).write_text(json.dumps({'scene_sha256':rec['scene_sha256'],'native_phases':frames,'framing':cameras,'frames':outputs,'method':'Native Cycles OptiX24, original production light preset. Three complete clips plus9opposite static phases; steel/gold native PBR shaders. No image generation.'},indent=2)+'\n');print('## R95',A,'rendered complete',flush=True)
