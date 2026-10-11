from pathlib import Path
import json,sys,bpy
H=Path(__file__).resolve().parent
sys.path[:0]=[str(H),str(H.parent/'design_r93'),str(H.parent/'design_r89'),str(H.parent/'design_r96')]
import fit,palettes,bow_scope
sys.path.insert(0,str(fit.old.R/'art/shared_gear/recurve_bow'))
import recurve_bow as bow
S=json.loads((H/'scene_receipt.json').read_text())
FR=json.loads((H.parent/'design_r96/framing.json').read_text())
cfg=fit.old.R/'art/hoplite/sprites/sprite_config.json'
assert fit.g.sha(cfg)=='dbb18422e54d3e1bdd5ab787f5d92490ecab1be20e7f0c5e9605defa970dd087'
assert fit.g.sha(S['scene'])==S['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=S['scene']);bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
root=Path(S['scene']).parent/'native';root.mkdir(exist_ok=False)
rows=[];obj=bpy.data.objects['Mameluke_R38_BR_Cavalry_Bow'];scope=bow_scope.begin(obj)
bow.use_model(obj,'bow','cavalry');bow_scope.capture(scope)
camera=fit.setup_render(12)
for key in ['ruddy_gold','ruddy_silver']:
    palettes.apply(S['registry'],key)
    frame=FR['upper'];p=root/(key+'_upper.png')
    rows.append(dict(key=key,view='upper',framing=frame,**fit.render(camera,p,tuple(frame['direction']),frame['ortho_m'],tuple(frame['target']),720)))
    (H/'render_progress.json').write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],images=rows),indent=2))
    print('## R97 native preview',key,flush=True)
assert bow_scope.restore(obj,scope,bow)
(H/'prototype_receipt.json').write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],images=rows,original_config_sha256=fit.g.sha(cfg),same_R96_camera_lights_frame=True,author_review='pending'),indent=2))
