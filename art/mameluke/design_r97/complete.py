"""Finish the same-frame review after inspecting the two prototype frames."""
from pathlib import Path
import sys,json,bpy
H=Path(__file__).resolve().parent
sys.path[:0]=[str(H),str(H.parent/'design_r93'),str(H.parent/'design_r89'),str(H.parent/'design_r96')]
import fit,palettes,bow_scope
sys.path.insert(0,str(fit.old.R/'art/shared_gear/recurve_bow'))
import recurve_bow as bow
S=json.loads((H/'scene_receipt.json').read_text());P=json.loads((H/'prototype_receipt.json').read_text())
assert P['scene_sha256']==S['scene_sha256']==fit.g.sha(S['scene'])
FR=json.loads((H.parent/'design_r96/framing.json').read_text())
cfg=fit.old.R/'art/hoplite/sprites/sprite_config.json'
assert fit.g.sha(cfg)=='dbb18422e54d3e1bdd5ab787f5d92490ecab1be20e7f0c5e9605defa970dd087'
bpy.ops.wm.open_mainfile(filepath=S['scene']);bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
root=Path(S['scene']).parent/'native';rows=P['images']
for row in rows:assert fit.g.sha(row['path'])==row['sha256']
obj=bpy.data.objects['Mameluke_R38_BR_Cavalry_Bow'];scope=bow_scope.begin(obj)
bow.use_model(obj,'bow','cavalry');bow_scope.capture(scope);camera=fit.setup_render(12)
for key in S['registry']:
    palettes.apply(S['registry'],key)
    views=['upper']
    if key=='ruddy_gold':views+=['mounted','front','side','back','native_density']
    if key=='ruddy_silver':views+=['native_density']
    for view in views:
        if any(r['key']==key and r['view']==view for r in rows):continue
        f=FR[view];px=384 if view=='native_density' else 720
        rows.append(dict(key=key,view=view,framing=f,**fit.render(camera,root/(key+'_'+view+'.png'),tuple(f['direction']),f['ortho_m'],tuple(f['target']),px)))
        (H/'render_progress.json').write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],images=rows),indent=2))
        print('## R97 native review',key,view,flush=True)
assert len(rows)==16
assert bow_scope.restore(obj,scope,bow)
assert fit.g.sha(S['scene'])==S['scene_sha256']
(H/'render_receipt.json').write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],images=rows,original_config_sha256=fit.g.sha(cfg),
    actual_native_frames=16,prototype_images_reused_by_sha256=True,same_R96_camera_lights_frame=True,
    render_only_bow_owned_cleanup_verified=True,author_review='pending',installed=False),indent=2))
