"""Fill odd frames without replacing the verified even-frame pixels."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent
receipt=json.loads((ROOT/'render_receipt.json').read_text())
assert sha(bpy.data.filepath)==receipt['scene_sha256']
ac.play(rig,bpy.data.actions[receipt['action']])
cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text())
rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset']);tint()
cam=gk.ensure_camera('Lord R14 full-body strike review')
views={'front':((0,-6,1.7),(0,0,1.30)), 'quarter':((-4,-6,1.95),(0,0,1.30)), 'side':((-6,0,1.7),(0,0,1.30))}
for name,bank in receipt['camera_bank'].items():
 # The even receipt captured matrix_world before dependency-graph update.
 # Recreate its actual explicit camera inputs, then record evaluated matrices.
 location,target=views[name]
 cam.location=location;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=bank['scale']
 bpy.context.view_layer.update();bank['matrix_world']=[list(r) for r in cam.matrix_world]
 for f in receipt['frame_samples']:
  assert sha(ROOT/'frames'/f'{name}_{f:03d}.png')==receipt['images'][name][str(f)]
 for f in range(1,44,2):
  scene.frame_set(f);bpy.context.view_layer.update()
  path=ROOT/'frames'/f'{name}_{f:03d}.png';gk.render_png(cam,path,tuple(bank['resolution']))
  receipt['images'][name][str(f)]=sha(path)
  print('## Odd frame',name,f,flush=True)
receipt['even_receipt_sha256']=sha(ROOT/'render_receipt.json')
receipt['odd_script_sha256']=sha(F)
receipt['camera_receipt_correction']='Even camera_bank matrices were read before graph update; restored from exact render.py location/target inputs, verified after update. Even pixels unchanged.'
receipt['frame_samples']=list(range(45))
(ROOT/'render_full_receipt.json').write_text(json.dumps(receipt,indent=2))
