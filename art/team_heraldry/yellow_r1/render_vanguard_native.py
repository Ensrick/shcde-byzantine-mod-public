"""Two native facings of the actual equipped actor; no motion/source saves."""
import json,sys,math
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).parent));import review_common as c
R=c.ROOT;H=R/'art/vanguard'
sys.path.insert(0,str(R/'art/hoplite/sprites'));import render_sprites as rs
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text())
paint=c.load('native_yellow_vanguard_paint',H/'appearance_r132/pattern_adapter.py')
brightness=c.load('native_yellow_vanguard_depth',H/'team_review_r134/materials.py')
tri=c.load('native_yellow_vanguard_triangle',H/'game_ready_r138/triangle_patterns.py')
spat=c.load('native_yellow_vanguard_sword',H/'spathion_r129/adapter.py')
fit=c.load('native_yellow_vanguard_sword_fit',H/'spathion_r131/fit.py')
source=json.loads((H/'game_ready_r122/plan.json').read_text())['groups'][0]
pattern=next(p for p in json.loads((H/'appearance_r127/artwork_manifest.json').read_text()) if p['key']=='chi_rho_gold')
rows=[]
for shape in ('kite','triangular'):
    path=Path(source['scene']);assert c.sha(path)==source['sha256'].lower()
    bpy.ops.wm.open_mainfile(filepath=str(path));sc=bpy.context.scene
    paint.install(pattern);spat.fit();fit.apply();brightness.apply();paint.set_team(None)
    ob=bpy.data.objects[paint.TARGET]
    gear=tri.install('chi_rho_gold',ob) if shape=='triangular' else None
    sc.frame_set(1)
    if gear:gear.refresh()
    rs.setup_render(cfg,24);rs.setup_lights(cfg,cfg['lighting']['preset']);cam=rs.Camera(cfg);c.gpu(24)
    ground=bpy.data.objects.get('Ground')
    if ground:ground.hide_render=True
    visible=[o for o in sc.objects if o.type=='MESH' and not o.hide_render]
    materials=list(gear.objects['paint'].data.materials) if gear else list(ob.data.materials)
    for facing in (3,5):
        bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=math.radians((3-facing)*45)
        bpy.context.view_layer.update();base=c.OUT/'Vanguard/native'/shape/f'f{facing}'
        renders=[c.render(base/'gold.png')]
        edits,audit=c.audit_apply('Vanguard','chi_rho_gold',materials,shape)
        renders.append(c.render(base/'white.png'));c.artwork.restore(edits)
        saved=(tri.apply_mask if gear else paint.apply_mask)(visible)
        sc.view_settings.view_transform='Raw';mask=c.render(base/'mask.png')
        paint.restore_mask(saved);sc.view_settings.view_transform='Standard'
        rows.append({'shape':shape,'facing':facing,'source':str(path),'source_sha256':c.sha(path),
                     'renders':renders,'masks':[mask],**audit})
    print('VANGUARD NATIVE',shape,flush=True)
(c.OUT/'Vanguard/native_receipt.json').write_text(json.dumps({'status':'source native projection proof, not a sprite package or installed acceptance','rows':rows},indent=2)+'\n')
