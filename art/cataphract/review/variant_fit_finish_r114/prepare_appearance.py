"""Derive scoped fixed-camera renderer; do not alter prior review scripts."""
from pathlib import Path
H=Path(__file__).resolve().parent
p=(H.parent/'variant_palette_r113/render_armor.py').read_text(encoding='utf8')
p=p.replace('from helpers import neutral_copy,gild_copy,mask_copy',
'''from materials import team_depth_copy,calibrated_gold,mask_copy
black = '--' in sys.argv and sys.argv[-1]=='black'
prefix='black_' if black else '' ''')
p=p.replace("source=R/case['actor']['scene'];assert n.sha(source)==case['actor']['scene_sha256']",
"actor=n.read(H/'fit_receipt.json');source=R/actor['scene'];assert n.sha(source)==actor['scene_sha256']")
p=p.replace("steel={name:neutral_copy(m) for name,m in materials.items()};gold={name:gild_copy(steel[name]) for name in materials if not materials[name].get('team_colour') and not materials[name].get('team_color_region')}",
"steel={name:team_depth_copy(m,black) for name,m in materials.items()};gold={}")
p=p.replace("and base.name in gold","and not base.get('team_colour') and not base.get('team_color_region')")
p=p.replace("m=gold[base.name] if finish=='gilded' and gild else steel[base.name]",
'''role='helmet' if o.name=='R97_Cataphract_Helmet' else kind
    key=(role,base.name)
    if finish=='gilded' and gild and key not in gold:gold[key]=calibrated_gold(steel[base.name],role)
    m=gold[key] if finish=='gilded' and gild else steel[base.name]''')
p=p.replace("W/'armor'/f'{kind}_{finish}_{view}_{label}.png'","W/(prefix+'armor')/f'{kind}_{finish}_{view}_{label}.png'")
p=p.replace("(H/'armor_render_receipt.json')","(H/(prefix+'armor_render_receipt.json'))")
p=p.replace("case['actor']['scene_sha256']","actor['scene_sha256']").replace('R113','R114')
p=p.replace("'neutral':.67,'team_depth':.56,","'neutral':.67,'team_depth':.56,'black_linear_depth':.43 if black else 1.,")
p=p.replace('Gilded render copies use the R92 metal-mask gold recipe;',
'Accepted scale gold recipe retained; lamellar metal eligibility x2.5; helmet gold uses paler hue plus0.018 native luma lift;')
assert 'neutral_copy(m)' not in p and 'gild_copy(steel' not in p
(H/'render_appearance.py').write_text(p,encoding='utf8')
print('Prepared source-matched R114 armor renderer with separate native Black bank.')
