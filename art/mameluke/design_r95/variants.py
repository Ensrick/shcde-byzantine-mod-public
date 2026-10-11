"""All ten finishes, with fixed native cameras, lighting and preserved geometry."""
from pathlib import Path
import bpy, json, sys, numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
H=Path(__file__).resolve().parent
sys.path[:0]=[str(H),str(H.parent/'design_r93'),str(H.parent/'design_r89')]
import fit,palettes,bow_scope
sys.path.insert(0,str(fit.old.R/'art/shared_gear/recurve_bow'))
import recurve_bow as bow
source=json.loads((H/'scene_receipt.json').read_text())
proof=json.loads((H/'proof_receipt.json').read_text())
assert fit.g.sha(source['scene'])==source['scene_sha256']==proof['scene_sha256']
assert fit.g.sha(source['source_scene'])==source['source_sha256']
cfg_path=fit.old.R/'art/hoplite/sprites/sprite_config.json'
assert fit.g.sha(cfg_path)==proof['lighting_config_sha256']
bpy.ops.wm.open_mainfile(filepath=source['scene']);bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
bow_source=json.loads((H.parent/'design_r74/saber_render_bow_checks.json').read_text())
assert fit.g.sha(bow.MODEL_BLEND)==bow_source['private_bow_source_sha256']
assert fit.g.sha(bow.MODEL_DATA)==bow_source['private_bow_data_sha256']
obj=bpy.data.objects['Mameluke_R38_BR_Cavalry_Bow'];baseline=bow_scope.begin(obj)
bow.use_model(obj,'bow','cavalry');bow_scope.capture(baseline);bpy.context.view_layer.update()
cam=fit.setup_render(16)
frames={r['name'][6:]:r['framing'] for r in proof['images'] if r['name'].startswith('after_')}
points=[p for o in bpy.context.scene.objects if o.type in ['MESH','CURVE'] and not o.hide_render for p in fit.face_points(o)]
assert len(points)>100000
frame=frames['mounted']
fit.old.gk.aim_camera(cam,Vector(tuple(frame['target'])),tuple(frame['direction']),frame['ortho_m'])
bpy.context.view_layer.update()
projected=np.array([world_to_camera_view(bpy.context.scene,cam,p) for p in points])
assert projected[:,:2].min()>.02 and projected[:,:2].max()<.98 and projected[:,2].min()>0
bounds=projected[:,:2].min(0).tolist(),projected[:,:2].max(0).tolist()
out=Path(source['scene']).parent/'native_palettes';assert not out.exists();out.mkdir()
rows=[]
for key in source['registry']:
    palettes.apply(source['registry'],key)
    for binding in source['registry'][key]['bindings']:
        slot=bpy.data.objects[binding['object']].material_slots[binding['slot']]
        assert slot.link=='OBJECT' and slot.material.name==binding['material']
    for view in ['mounted','upper']:
        assert fit.g.sha(cfg_path)==proof['lighting_config_sha256']
        framing=frames[view];path=out/(key+'_'+view+'.png')
        result=fit.render(cam,path,tuple(framing['direction']),framing['ortho_m'],tuple(framing['target']),800)
        rows.append(dict(key=key,view=view,pixels=800,framing=framing,**result))
        (H/'render_progress.json').write_text(json.dumps(dict(scene_sha256=source['scene_sha256'],images=rows),indent=2))
        print('## R95 complete corrected variant',key,view,flush=True)
palettes.apply(source['registry'],source['default'])
assert bow_scope.restore(obj,baseline,bow)
assert fit.g.sha(source['scene'])==source['scene_sha256']
assert fit.g.sha(source['source_scene'])==source['source_sha256']
(H/'render_receipt.json').write_text(json.dumps(dict(scene_sha256=source['scene_sha256'],images=rows,
    lighting_config_sha256=proof['lighting_config_sha256'],lighting='Unchanged production hoplite-b, Standard color management, Cycles CPU16, one thread.',
    full_model_projected_bounds=bounds,framing='Same fixed R94 cameras as matched proof; all evaluated visible face-bearing model points inside full-model frame.',
    render_only_bow=bow_source,owned_bow_cleanup_after_real_render_pass=True,scope='Static five finishes x two trims only. Accepted R93 anatomy and all source maps unchanged.',
    author_review='pending',installed=False),indent=2))
print('## R95 all20 corrected native variant images complete',flush=True)
