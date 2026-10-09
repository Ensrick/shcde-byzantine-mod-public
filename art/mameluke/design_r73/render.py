"""Frozen native source, original materials, complete multi-angle fall."""
from pathlib import Path
import sys,json,math,hashlib
import bpy,numpy as np
from mathutils import Vector
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
S=json.loads((H/'scene_receipt.json').read_text());O=Path(S['scene']).parent
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/shared_gear/recurve_bow')]
import gear_kit as gk,render_sprites as rs,recurve_bow as rb
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [];probe='probe' in args
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(S['scene'])==S['sha256'];bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene
bow_check=json.loads((H/'render_bow_checks.json').read_text())
assert bow_check['scene_sha256']==S['sha256'] and not bow_check['failed_samples']
assert bow_check['private_bow_source_sha256']==sha(rb.MODEL_BLEND) and bow_check['private_bow_data_sha256']==sha(rb.MODEL_DATA)
if not probe:
    checks=json.loads((H/'saved_checks.json').read_text());assert checks['scene_sha256']==S['sha256'] and not checks['failed_samples']
floor=json.loads((H/'whole_arrow_floor_checks.json').read_text());assert floor['scene_sha256']==S['sha256'] and not floor['failures']
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,6);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2
cam=gk.ensure_camera('Mameluke_R73_Arrow_Lance_Death_Review')
views={'game':(-.65,1,-math.tan(math.radians(30))),'right':(1,0,-.38),'opposite':(-.7,-.7,-.38)}
bow=bpy.data.objects['Mameluke_R38_BR_Cavalry_Bow'];rb.use_model(bow,'bow','cavalry')
frames=[1,15,25,33,37,41,49,73,193,233] if probe else list(range(1,194,2))
for f in frames:
    s.frame_set(f);bpy.context.view_layer.update()
    for view,direction in views.items():
        gk.aim_camera(cam,(1.,-.35,1.05),direction,8.5)
        gk.render_png(cam,O/('final_probe' if probe else 'review')/view/f'p{f:03d}.png',(540,540))
    if f%16==1 or probe:print('## native material fall rendered',f,flush=True)
if not probe:
    # Numerical gate confirms the entire corpse's rendered geometry stays
    # exactly held after193. Retain exact native193 PNG for the identical hold.
    import shutil
    for view in views:
        for f in range(195,234,2):shutil.copy2(O/'review'/view/'p193.png',O/'review'/view/f'p{f:03d}.png')
    (H/'render_receipt.json').write_text(json.dumps({'scene_sha256':S['sha256'],'views':list(views),'rendered_phases_per_view':97,
      'hold_images_per_view':20,'hold_source':'Identical native193 frame; complete actual geometry hold independently checked',
      'end':233,'fps':40,'frame_step':2,'samples':6,'private_native_bow_substitution':True,'bow_substitution_embedded':False,
      'ortho_scale_per_view':{'game':8.5,'right':8.5,'opposite':8.5},
      'materials':'Original current Mameluke bindings and Cycles sprite-path lights; no image generation/painted fixes','author_review':'pending','installed':False},indent=2),encoding='utf-8')
assert sha(S['scene'])==S['sha256']
