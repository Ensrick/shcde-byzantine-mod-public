"""Fixed-camera native before/after proof of the actual shader and shield change."""
from pathlib import Path
import bpy,json,sys,numpy as np
from mathutils import Vector
H=Path(__file__).resolve().parent
sys.path[:0]=[str(H),str(H.parent/'design_r93'),str(H.parent/'design_r89')]
import fit,palettes,bow_scope
sys.path.insert(0,str(fit.old.R/'art/shared_gear/recurve_bow'))
import recurve_bow as bow
source=json.loads((H.parent/'design_r94/scene_receipt.json').read_text())
candidate=json.loads((H/'scene_receipt.json').read_text())
old_render=json.loads((H.parent/'design_r94/render_receipt.json').read_text())
contact=json.loads((H/'shield_contact_check.json').read_text());assert not contact['new_crossing_regressions']
output=Path(candidate['scene']).parent/'proof_v2';assert not output.exists();output.mkdir()
frames={r['view']:r['framing'] for r in old_render['images'] if r['key']=='ruddy_gold' and r['view'] in ['upper','mounted','front','side']}
rows=[]
cfg_path=fit.old.R/'art/hoplite/sprites/sprite_config.json'
lighting_hash=fit.g.sha(cfg_path)


def image(camera,key,name,framing,px=900):
 assert fit.g.sha(cfg_path)==lighting_hash
 path=output/(name+'.png')
 result=fit.render(camera,path,tuple(framing['direction']),framing['ortho_m'],tuple(framing['target']),px)
 rows.append(dict(name=name,key=key,framing=framing,**result))
 (H/'proof_v2_progress.json').write_text(json.dumps(dict(images=rows,lighting_config_sha256=lighting_hash),indent=2))
 print('## R95 fixed native proof',name,flush=True)


for label,rec in [('before',source),('after',candidate)]:
 assert fit.g.sha(rec['scene'])==rec['scene_sha256']
 bpy.ops.wm.open_mainfile(filepath=rec['scene']);bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
 obj=bpy.data.objects['Mameluke_R38_BR_Cavalry_Bow'];baseline=bow_scope.begin(obj)
 bow.use_model(obj,'bow','cavalry');bow_scope.capture(baseline);bpy.context.view_layer.update()
 cam=fit.setup_render(16)
 palettes.apply(rec['registry'],'ruddy_gold')
 for view in ['upper','mounted','front','side']:
  image(cam,'ruddy_gold',label+'_'+view,frames[view])
 if label=='after':
  for key in ['blue_grey_gold','brass_gold','charcoal_silver']:
   palettes.apply(rec['registry'],key);image(cam,key,key+'_upper',frames['upper'])
 assert bow_scope.restore(obj,baseline,bow)
assert fit.g.sha(source['scene'])==source['scene_sha256']
assert fit.g.sha(candidate['scene'])==candidate['scene_sha256']
(H/'proof_receipt.json').write_text(json.dumps(dict(source_sha256=source['scene_sha256'],scene_sha256=candidate['scene_sha256'],
 lighting_config_sha256=lighting_hash,images=rows,method='Matched current Cycles hoplite-b lights, identical R94 cameras, saved-scene frame1 and render-only private bow. No raster tinting.',author_review='pending',installed=False),indent=2))
print('## R95 fixed-camera native proof complete',flush=True)
