"""Native matched-material review, with unchanged body/lighting/pose."""
from pathlib import Path
import bpy,json,sys,math
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/hoplite/sprites')]
import common as c,gear_kit as gk,render_sprites as rs
case=json.loads((H/'case.json').read_text(encoding='utf8'));receipt=json.loads((H/'scene_receipt.json').read_text(encoding='utf8'))
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text(encoding='utf8'))
scale=['R93_Cataphract_R83_Full_Original_Torso','R93_Cataphract_R83_Full_Original_boots']
lamellar=['Cataphract_Varangian_Torso_R1','Cataphract_Varangian_Bracers_Greaves_Boots_R2']
horse_names=['Cataphract_R6_Front_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor','Cataphract_R8_Fitted_Throat_Neck_Armor','Cataphract_R9_Joined_Poll_Face_Armor','Cataphract_R13_Upper_Tail_Lamellar_Closure']
lam=json.loads((H.parent/'border_lance_r66/author_approval.json').read_text(encoding='utf8'));lp=Path(lam['candidate_scene']);assert c.sha(lp)==lam['candidate_sha256']
cameras=json.loads((H.parent/'forward_height_armor_r106/comparison_receipt.json').read_text(encoding='utf8'))['cameras']
cameras['game_density']={'target':[0,0,1.15],'direction':[0,1,-math.tan(math.radians(30))],'ortho':256/cfg['px_per_m'],'res':[256,256]}
rows=[]
for stage,path,sha in [('before',case['source'],case['source_sha256']),('after',receipt['scene'],receipt['scene_sha256'])]:
    assert c.sha(R/path)==sha;bpy.ops.wm.open_mainfile(filepath=str(R/path));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update()
    rs.setup_render(cfg,32);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
    for d in prefs.devices:d.use=d.type=='OPTIX'
    s.cycles.device='GPU';cam=gk.ensure_camera('R107 helmet tone comparison')
    horse_scale={n:bpy.data.objects[n].material_slots[0].material for n in horse_names}
    with bpy.data.libraries.load(str(lp),link=False) as (src,dst):dst.objects=list(horse_names)
    donors=list(dst.objects);horse_lam={n:o.material_slots[0].material for n,o in zip(horse_names,donors)}
    for ob in donors:bpy.data.objects.remove(ob,do_unlink=True)
    for variant in ['lamellar','scale']:
        for n in scale:bpy.data.objects[n].hide_render=variant!='scale'
        for n in lamellar:
            o=bpy.data.objects[n];o.hide_render=variant!='lamellar';o.hide_viewport=False;o.hide_set(False)
        chosen=horse_lam if variant=='lamellar' else horse_scale
        for n,m in chosen.items():bpy.data.objects[n].material_slots[0].material=m
        bpy.context.view_layer.update()
        for label,v in cameras.items():
            if stage=='before' and label not in ['front_detail','game_density']:continue
            gk.aim_camera(cam,v['target'],v['direction'],v['ortho']);dest=W/'renders'/f'{stage}_{variant}_{label}.png';dest.parent.mkdir(exist_ok=True);assert not dest.exists()
            gk.render_png(cam,dest,tuple(v['res']))
            rows.append({'stage':stage,'variant':variant,'view':label,'frame':0,'path':dest.relative_to(R).as_posix(),'sha256':c.sha(dest)})
            print('## R107 render',stage,variant,label,flush=True)
(H/'render_receipt.json').write_text(json.dumps({'source_sha256':case['source_sha256'],'candidate_sha256':receipt['scene_sha256'],
 'cameras':cameras,'lighting':cfg['lighting'],'pose':0,'actor_unturned':True,'native_render_rows':rows,
 'no_scene_saved_by_render':True,'scope':'Same actual native scene/frame/cameras/light before and after; same brighter helmet on both original armor options. Native-size proof is a diagnostic still, not exported game art.'},indent=2)+'\n',encoding='utf8')
