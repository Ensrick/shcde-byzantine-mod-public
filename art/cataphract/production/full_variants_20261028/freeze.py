"""Pin approved geometry/material donors and exact unchanged first-test actions."""
from pathlib import Path
import hashlib, json, sys
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path.insert(0,str(H.parent/'first_test_20261022'))
from plan import plan
def sha(p):
    s=hashlib.sha256()
    with Path(p).open('rb') as f:
        while b:=f.read(4*1024*1024):s.update(b)
    return s.hexdigest()
def main():
    read=lambda p:json.loads(Path(p).read_text(encoding='utf8'))
    assert not (H/'inputs.json').exists(),'Frozen inputs already exist; verify or make an explicitly scoped revision'
    palette=read(R/'art/cataphract/review/variant_palette_r113/case.json')
    audit=read(R/'art/cataphract/review/variant_coverage_r99/audit_receipt.json')
    shields=[]
    for i,v in enumerate(palette['shields']):
        assert sha(R/v['library'])==v['sha256'],v['key']
        shields.append(dict(index=i,key=v['key'],shape=v['source']['shape'],library=v['library'],sha256=v['sha256'],kind=v['kind']))
    assert len(shields)==23 and len({v['key'] for v in shields})==23
    coats=[]
    for i,v in enumerate(audit['horse_art_donors']):
        d=v['current_art_donor'];p=R/d['path'];assert sha(p)==d['expected_sha256'],v['coat']
        coats.append(dict(index=i,key=v['coat'],scene=p.relative_to(R).as_posix(),sha256=d['expected_sha256']))
    assert [v['key'] for v in coats]==['Bay','Black','IronGrey','Chestnut','Palomino','White']
    actions=plan()
    for a in actions:assert sha(R/a['scene'])==a['sha256'],a['action']
    lam=read(R/'art/cataphract/review/border_lance_r66/author_approval.json')
    lamellar=Path(lam['candidate_scene']);assert sha(lamellar)==lam['candidate_sha256']
    recipe_paths=['art/cataphract/review/variant_fit_finish_r114/materials.py','art/cataphract/review/variant_fit_finish_r114/appearance_rules.json','art/cataphract/review/variant_fit_finish_r114/author_approval.json','art/cataphract/review/variant_fit_finish_r114/fit_receipt.json','art/cataphract/review/shield_forearm_fit_r105/fit_c_receipt.json','art/cataphract/review/shield_packages_r100/load.py','art/cataphract/shields/load.py','art/cataphract/review/variant_palette_r113/helpers.py','art/cataphract/review/shield_masks_r101/adapter.py','art/cataphract/production/first_test_20261022/plan.py','art/cataphract/production/first_test_20261022/source_fit.py','art/cataphract/review/sprite_pilot_r96/sprite_config.json']
    x={'schema':1,'date':'2026-10-28','status':'FROZEN approved inputs for full variants; export/runtime pending','first_test_verdict':'first_test_author_acceptance.json','actions':actions,'coats':coats,'shields':shields,'styles':['lamellar','scale'],'finishes':['steel','fire_gilded'],'weapons':['mace','lance'],'appearance_combinations':1104,'lamellar_horse_material_donor':{'scene':str(lamellar),'sha256':lam['candidate_sha256']},'recipes':{p:sha(R/p) for p in recipe_paths},'owner_conditions':read(R/'art/cataphract/review/variant_fit_finish_r114/appearance_rules.json')['export_owner_palette_indices'],'protected':'Exact first-test motion/physics/time samples/fists, source scenes, UVs, source texture bytes, original material graphs. No new action or body posing.','resource_policy':'Do not materialize all1104 appearances as complete sprite banks; first qualify a bounded source-faithful factorization against whole native reference renders.'}
    (H/'inputs.json').write_text(json.dumps(x,indent=2)+'\n',encoding='utf8');print('Frozen17 actions/6 coats/23 shields/4 armor styles-finishes;1104 appearances including weapons. All donor hashes match.')
if __name__=='__main__':main()
