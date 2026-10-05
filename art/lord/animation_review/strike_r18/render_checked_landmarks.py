"""Inspect accepted private key data before the complete cycle is published."""
from pathlib import Path
p=Path(__file__).with_name('author.py')
exec(compile(p.read_text().split('rows=[]\nfor phase')[0],str(p),'exec'))
ROOT=Path('D:/CodexArtBackups/lord-attack-r18/complete_steady_girdle')
cache=json.loads((ROOT/'checked_checkpoint.json').read_text());assert cache['source_sha256']==SOURCE
sys.path.insert(0,str(ART/'hoplite/sprites'));import render_sprites as rs
cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset'])
hp=ART/'lord/model_edits/hammered_helmet_r37.py';ns={'__file__':str(hp)};exec(compile(hp.read_text().split("if MODE=='build':")[0],str(hp),'exec'),ns);ns['tint']()
cam=gk.ensure_camera('Lord R18 checked-key inspection');target=ROOT/'checked_landmarks';target.mkdir(exist_ok=True)
for f in (0,36,66):
 assert cache['next_sample']>f*4
 for obj,table in [(rig,'keys'),(weapon,'weapon_keys'),(sourceCape,'cape_keys')]:
  if obj is not rig:obj.rotation_mode='QUATERNION'
  for path,index,co in cache[table]:
   assert abs(co[int(f*8)]-f)<1e-5
   obj.path_resolve(path)[index]=co[int(f*8)+1]
 bpy.context.view_layer.update();guard.structural()
 for n,visibility in sourceObjects.items():bpy.data.objects[n].hide_viewport=visibility
 for name,loc in {'quarter':(-4,-6,1.7),'side':(-6,0,1.7),'rear':(0,6,1.7)}.items():
  cam.location=loc;cam.rotation_euler=(Vector((0,0,1.3))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=3.1
  gk.render_png(cam,target/f'{name}_{f:03d}.png',(384,512));print('## checked landmark',name,f,flush=True)
assert sha(sourcePath)==SOURCE
