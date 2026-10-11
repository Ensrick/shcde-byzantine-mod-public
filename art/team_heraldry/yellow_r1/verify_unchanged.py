"""White-only patterns and equipment names must never enter the gold policy."""
import json,sys
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).parent));import review_common as c
R=c.ROOT;rows=[]
hop=json.loads((R/'art/hoplite/game_ready_r50/inputs.json').read_text())['patterns']
sen=json.loads((R/'art/sentinel/review/team_palette_r64/APPROVED_PATTERNS.json').read_text())['patterns']
for unit in ('Hoplite','Sentinel'):
 for pattern in c.artwork.POLICY['units'][unit]['unchanged_patterns']:
    if unit=='Hoplite':path=R/hop[pattern]['scene'];expected=hop[pattern]['sha256']
    else:
        item=next(i for i in sen if i['key']==pattern)
        path=R/'art/sentinel'/item['candidate'];expected=item['candidate_sha256']
    assert c.sha(path)==expected
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(path),link=False) as (a,b):b.materials=list(a.materials)
    mats=[m for m in b.materials if m and m.use_nodes]
    before={m:c.artwork.material_digest(m) for m in mats}
    assert c.artwork.apply(unit,pattern,mats)==[]
    assert all(c.artwork.material_digest(m)==h for m,h in before.items())
    assert c.sha(path)==expected
    rows.append({'unit':unit,'pattern':pattern,'source_sha256':expected,'all_materials_exact':len(mats)})
# Vanguard's white-pattern branch must remain a no-op even if handed the
# entirety of an actor's materials. Equipment cannot become a fallback target.
for pattern in c.artwork.POLICY['units']['Vanguard']['unchanged_patterns']:
    assert c.artwork.apply('Vanguard',pattern,bpy.data.materials)==[]
    rows.append({'unit':'Vanguard','pattern':pattern,'no_op':True})
for unit in c.artwork.POLICY['units']:
    try:
        c.artwork.apply(unit,'helmet_gold',bpy.data.materials)
        raise RuntimeError('Equipment accepted as heraldry')
    except AssertionError:pass
    rows.append({'unit':unit,'unknown_equipment_refused':True})
(c.OUT/'unchanged_checks.json').write_text(json.dumps({'status':'source protection checks, not installation','checks':rows},indent=2)+'\n')
print('PASS',len(rows),'white-pattern/equipment protection checks',flush=True)
