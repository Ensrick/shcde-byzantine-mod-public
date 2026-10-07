"""Check author receipts and freeze actual inputs without copying native assets."""
import hashlib,json,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
UNIT=HERE.parent;REPO=UNIT.parents[1]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def historical_json(path,commit):
    rel=path.relative_to(REPO).as_posix()
    content=subprocess.check_output(['git','show',f'{commit}:{rel}'],cwd=REPO)
    if content.startswith(b'version https://git-lfs.github.com/spec/v1'):
        oid=next(line.split(b'oid sha256:')[1].decode() for line in content.splitlines() if line.startswith(b'oid sha256:'))
        assert sha(path)==oid,(path,'differs from author-approved LFS object')
        return
    prior=json.loads(content)
    assert prior==read(path),(path,'differs from author-approved commit')
files={};checks=[]
def add(path):
    p=Path(path).resolve()
    key=p.relative_to(REPO).as_posix() if p.is_relative_to(REPO) else p.as_posix()
    files[key]={'sha256':sha(p)}
for folder in ('walk_free_swing_r48','axe_chop_r51','axe_sweep_r53'):
    receipt=UNIT/'review'/folder/'approval.json';d=read(receipt)
    p=Path(d['candidate']);assert sha(p)==d['candidate_sha256']
    add(p);add(receipt);checks.append(folder)
for folder,name,commit in (
    ('ladder_hoplite_r56','fitted.json','ced0249c'),
    ('deaths_r57','fitted_arrow.json','e5095ba0'),
    ('deaths_r57','fitted_melee.json','116184b7'),
    ('belt_axe_rest_r61','arm_curve.json','5ab48e67'),
    ('belt_axe_rest_r61','anchor_r61.json','5ab48e67')):
    p=UNIT/'review'/folder/name;historical_json(p,commit);add(p);checks.append(folder+'/'+name)
p=UNIT/'review/celebrate_r54/fitted.json'
assert sha(p)==read(UNIT/'review/celebrate_r54/approval.json')['fitted_sha256'];add(p)
for folder in ('rear_foot_r27','direct_up_r31','direct_down_r31'):
    d=read(UNIT/'review'/folder/'preservation.json')
    name={'rear_foot_r27':'Sentinel_Rear_Foot_Bow_R27','direct_up_r31':'Sentinel_Direct_Up_Bow_R31','direct_down_r31':'Sentinel_Direct_Down_Bow_R31'}[folder]
    p=UNIT/'review'/folder/(name+'.blend')
    assert sha(p)==d['candidate_sha256'];add(p);add(UNIT/'review'/folder/'package.py')
registry=UNIT/'review/team_palette_r64/APPROVED_PATTERNS.json';add(registry)
for item in read(registry)['patterns']:
    p=UNIT/item['candidate'];assert sha(p)==item['candidate_sha256'];add(p)
for p in (UNIT/'review/team_depth_r65').glob('*.py'):add(p)
add(UNIT/'review/team_depth_r65/material_depth.json');add(UNIT/'review/team_depth_r65/approval.json')
for folder in ('belt_axe_r52','belt_axe_c_r58','belt_axe_low_r59','belt_axe_angle_r60','belt_axe_rest_r61',
               'ladder_hoplite_r56','deaths_r57','axe_chop_r51','axe_sweep_r53','recurve_unwind_r29'):
    for p in (UNIT/'review'/folder).glob('*.py'):add(p)
for p in HERE.iterdir():
    if p.suffix in ('.py','.ps1') or p.name=='sprite_config.json':add(p)
for rel in ('art/hoplite/sprites/render_sprites.py','art/hoplite/sprites/finish_sprites.py',
            'runtime/preview/tools/render_unit_sprites.py','runtime/preview/tools/build_preview_assets.py'):add(REPO/rel)
report={'unit':'Sentinel','file':'body_archer','author_approval':'Excellent, wire up what animations you can now',
        'inputs':files,'historical_approval_checks':checks,'game_acceptance':'pending',
        'dig_fill':'visible stationary R39 placeholder; final shared motion pending'}
(HERE/'export_inputs.json').write_text(json.dumps(report,indent=2)+'\n')
print('R66 APPROVED INPUTS',len(files),'files',len(checks),'historical approval comparisons')
