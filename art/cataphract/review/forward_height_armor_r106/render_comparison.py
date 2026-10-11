"""Same native actor/pose/cameras/light, with original armor options only."""
from pathlib import Path
import bpy,json,sys
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/hoplite/sprites')]
import common as c,gear_kit as gk,render_sprites as rs
case=json.loads((H/'case.json').read_text(encoding='utf8'));p=R/case['source'];assert c.sha(p)==case['source_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update()
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text(encoding='utf8'));rs.setup_render(cfg,32);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for d in prefs.devices:d.use=d.type=='OPTIX'
s.cycles.device='GPU';cam=gk.ensure_camera('R106 armor comparison')
scale=['R93_Cataphract_R83_Full_Original_Torso','R93_Cataphract_R83_Full_Original_boots']
lamellar=['Cataphract_Varangian_Torso_R1','Cataphract_Varangian_Bracers_Greaves_Boots_R2']
assert all(bpy.data.objects.get(n) for n in scale+lamellar)
horse_names=['Cataphract_R6_Front_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor','Cataphract_R8_Fitted_Throat_Neck_Armor','Cataphract_R9_Joined_Poll_Face_Armor','Cataphract_R13_Upper_Tail_Lamellar_Closure']
horse_scale={n:bpy.data.objects[n].material_slots[0].material for n in horse_names}
# The originals retained in the animated source include their object-level
# material links. Consult the preserved lamellar source for the exact slots.
lam_source=json.loads((H.parent/'border_lance_r66/author_approval.json').read_text(encoding='utf8'));lp=Path(lam_source['candidate_scene']);assert c.sha(lp)==lam_source['candidate_sha256']
with bpy.data.libraries.load(str(lp),link=False) as (src,dst):dst.objects=list(horse_names)
donors=list(dst.objects);horse_lam={n:o.material_slots[0].material for n,o in zip(horse_names,donors)}
for ob in donors:bpy.data.objects.remove(ob,do_unlink=True)
mesh0={o.name:c.mesh_hash(o) for o in s.objects if o.type=='MESH'};helmet=bpy.data.objects['R93_Cataphract_Helmet'];helm_mats=[c.material_hash(x.material) for x in helmet.material_slots]
cameras={
 'mounted':{'target':[-.10,-.32,1.20],'direction':[-.65,1,-.35],'ortho':3.65,'res':[900,1000]},
 'front_detail':{'target':[0,-.32,1.87],'direction':[0,1,-.12],'ortho':1.47,'res':[900,1000]},
 'weapon_side':{'target':[0,-.32,1.85],'direction':[-1,0,-.12],'ortho':1.45,'res':[900,1000]},
 'rear_detail':{'target':[0,-.32,1.85],'direction':[.65,-1,-.14],'ortho':1.50,'res':[900,1000]}}
rows=[]
for variant in ['lamellar','scale']:
    for n in scale:bpy.data.objects[n].hide_render=variant!='scale'
    for n in lamellar:
        o=bpy.data.objects[n];o.hide_render=variant!='lamellar';o.hide_viewport=False;o.hide_set(False)
    chosen=horse_lam if variant=='lamellar' else horse_scale
    for n,m in chosen.items():bpy.data.objects[n].material_slots[0].material=m
    bpy.context.view_layer.update()
    slots={n:[{'link':slot.link,'material':slot.material.name} for slot in bpy.data.objects[n].material_slots] for n in scale+lamellar+horse_names+[helmet.name]}
    assert [c.material_hash(x.material) for x in helmet.material_slots]==helm_mats
    for label,v in cameras.items():
        gk.aim_camera(cam,v['target'],v['direction'],v['ortho']);dest=W/'comparison'/f'{variant}_{label}.png';dest.parent.mkdir(exist_ok=True);assert not dest.exists();gk.render_png(cam,dest,tuple(v['res']))
        rows.append({'variant':variant,'view':label,'path':dest.relative_to(R).as_posix(),'sha256':c.sha(dest),'frame':0,'slots':slots})
        print('## R106 matched armor render',variant,label,flush=True)
assert all(c.mesh_hash(bpy.data.objects[n])==h for n,h in mesh0.items())
(H/'comparison_receipt.json').write_text(json.dumps({'source':case['source'],'source_sha256':case['source_sha256'],'lamellar_slot_source_sha256':lam_source['candidate_sha256'],'helmet_same_geometry_and_materials':True,'helmet_material_hashes':helm_mats,'cameras':cameras,'pose':0,'lighting':cfg['lighting'],'actor_unturned':True,'no_helmet_material_edit':True,'rows':rows,'scope':'Appearance comparison only. Original material links switched transiently to display retained armor options. No source scene saved/overwritten; no runtime/export.'},indent=2)+'\n',encoding='utf8')
