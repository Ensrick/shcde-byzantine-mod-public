"""Native static export/fitting audit for all approved choices, not new motions."""
from pathlib import Path
import argparse,bpy,json,sys
H=Path(__file__).resolve().parent;R=H.parents[3];W=R/'_work/cataphract-full-variants-20261028'
sys.path[:0]=[str(H),str(R/'art/hoplite/sprites')]
import loadout as look,render_sprites as rs
from shield_select import select
from materials import mask_copy
n=look.n;inp=n.read(H/'inputs.json');item=next(v for v in inp['actions'] if v['action']=='mace_rest')
p=argparse.ArgumentParser();p.add_argument('--attempt',type=int,required=True);p.add_argument('--only',choices=['yellow']);a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
O=Path(f'C:/CodexArtReviews/byzantine-cataphract-variant-assembly-20261028/attempt{a.attempt}');O.mkdir(parents=True,exist_ok=False)
donors=look.donor_references();refs=look.sf.references();session=look.Session(item,refs,donors);rows=[]
cases=[{'key':style+'_'+finish,'style':style,'finish':finish} for style in ['lamellar','scale'] for finish in ['steel','fire_gilded']]
cases += [{'key':'coat_'+v['key'],'coat':v['key']} for v in inp['coats']]
cases += [{'key':'shield_'+str(v['index']).zfill(2),'shield':v['key']} for v in inp['shields']]
cases += [{'key':'black_'+style+'_'+finish,'style':style,'finish':finish,'palette':6} for style in ['lamellar','scale'] for finish in ['steel','fire_gilded']]
cases += [{'key':'black_shield_'+str(v['index']).zfill(2),'shield':v['key'],'palette':6} for v in inp['shields']]
yellow_keys={v['key'] for v in n.read(R/'art/cataphract/review/variant_fit_finish_r114/shield_exception_receipt_C.json')['rows'] if v['color']=='Yellow'}
assert len(yellow_keys)==14
cases += [{'key':'yellow_shield_'+str(v['index']).zfill(2),'shield':v['key'],'palette':4} for v in inp['shields'] if v['key'] in yellow_keys]
if a.only=='yellow':cases=[v for v in cases if v['key'].startswith('yellow_shield_')]
for case in cases:
    update,guard=session.select(coat=case.get('coat','Black'),style=case.get('style','scale'),finish=case.get('finish','steel'),owner_palette=case.get('palette',1))
    shield=None
    if 'shield' in case:update,shield=select(case['shield'],update,owner_palette=case.get('palette',1))
    s=bpy.context.scene;update(0)
    visible=[o for o in s.objects if o.type in ['MESH','CURVE'] and not o.hide_render and not o.hide_get() and o.name!='Ground']
    for o in s.objects:
        if o.type in ['LIGHT','CAMERA'] or o.name=='Ground':o.hide_render=True
    cfg=n.read(R/'art/hoplite/sprites/sprite_config.json');rs.setup_render(cfg,32);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices();gpu=[d for d in prefs.devices if d.type=='OPTIX'];assert gpu
    for d in prefs.devices:d.use=d==gpu[0]
    s.cycles.device='GPU';cam=n.gk.ensure_camera('Cataphract full-variant native audit');n.gk.aim_camera(cam,[0,-.15,1.15],(-.65,1,-.35),3.25)
    originals={(o.name,i):slot.material for o in visible for i,slot in enumerate(o.material_slots) if slot.material};masks={}
    for o in visible:
        if o.type=='MESH':
            marked=[i for i,slot in enumerate(o.material_slots) if slot.material and slot.material.get('team_colour')]
            if marked:
                attr=o.data.attributes.get('sprite_team') or o.data.attributes.new('sprite_team','FLOAT','FACE')
                for p in o.data.polygons:attr.data[p.index].value=float(p.material_index in marked)
    for m in set(originals.values()):masks[m.name]=mask_copy(m)[0]
    for kind in ['beauty','mask']:
        rs.set_view(s,'Standard' if kind=='beauty' else 'Raw','None')
        for o in visible:
            for i,slot in enumerate(o.material_slots):
                original=originals.get((o.name,i))
                if original:slot.link='OBJECT';slot.material=original if kind=='beauty' else masks[original.name]
        path=O/(case['key']+'_'+kind+'.png');n.gk.render_png(cam,path,(336,384))
    assert n.c.digest(look.sf.coord(bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']).tolist())==guard['finger']
    assert n.sha(R/item['scene'])==item['sha256']
    rows.append({'case':case,'shield_fit':shield,'source':item['sha256'],'protected_motion_fists_and_source_unchanged':True,'visible_parts':len(visible)})
    (W/f'native_gallery_{a.attempt}_progress.json').write_text(json.dumps(rows,indent=2)+'\n')
    print('## current native appearance',case['key'],flush=True)
session.verify()
(W/f'native_gallery_{a.attempt}.json').write_text(json.dumps({'status':'STATIC_NATIVE_FITTING_CANDIDATES_NOT_FULL_ACTION_OR_GAME_APPROVAL','rows':rows,'directory':str(O),'scope':'All23 shield choices,6 coats,4 matching armor styles/finishes at current rest phase0; dedicated Black materials and all14 Yellow fixed-art exceptions. No new action, bone pose, source file or installed change.','original_geometry_UVs_skin_actions_material_graphs_and_fists_preserved':True},indent=2)+'\n')
