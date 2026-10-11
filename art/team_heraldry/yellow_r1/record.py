"""Commit the shared candidate and new owned work items; preserve other rows."""
import copy,hashlib,importlib.util,json,re,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
OUT=Path('C:/CodexArtReviews/yellow_team_heraldry_r1')
old=json.loads((ROOT/'PROJECT_WORK_ITEMS.json').read_text(encoding='utf-8'));new=copy.deepcopy(old)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
receipts={name:json.loads((OUT/name/'receipt.json').read_text()) for name in ('Hoplite','Sentinel','Vanguard','IconBearer')}
visual=json.loads((OUT/'visual_checks.json').read_text());native=json.loads((OUT/'native_checks.json').read_text())
unchanged=json.loads((OUT/'unchanged_checks.json').read_text())
matte=json.loads((OUT/'matte_checks.json').read_text());assert matte['checks']==6
assert not visual['partial'] and len(visual['pairs'])==20
assert len(native['checks'])==10 and len(unchanged['checks'])==13
assert len(receipts['Hoplite']['rows'])==4 and len(receipts['Sentinel']['rows'])==4
assert len(receipts['Vanguard']['rows'])==10 and len(receipts['IconBearer']['rows'])==4
for path,digest in visual['source_images'].items():assert sha(path)==digest,path
for unit,receipt in receipts.items():
    assert receipt['policy_sha256']==sha(HERE/'policy.json')
    assert receipt['adapter_sha256']==sha(HERE/'materials.py')
    for row in receipt['rows']:
        assert row['object_and_bone_transforms_exact'] and row['exact_restore']
        assert sha(row['source'])==row['source_sha256']
        for block in row.get('renders',[])+row.get('masks',[]):assert sha(block['path'])==block['sha256']
report={'status':'source candidate, author review pending; no atlas or installed runtime integration',
    'unit_receipts':receipts,'close_comparisons':visual['pairs'],'native_projections':native['checks'],
    'source_protection':unchanged['checks'],'palette_selector_checks':19,'matte_pairing_checks':matte,
    'visual_checks_sha256':sha(OUT/'visual_checks.json'),'native_checks_sha256':sha(OUT/'native_checks.json'),
    'overview_sha256':sha(OUT/'all_units_comparison.png'),'output':str(OUT)}
(HERE/'checks.json').write_text(json.dumps(report,indent=2)+'\n')
sp=importlib.util.spec_from_file_location('heraldry_items',ROOT/'tools/project_work_items.py')
mod=importlib.util.module_from_spec(sp);sp.loader.exec_module(mod)
replacements=[];issue=[]
for parent_id,item_id in [('U-HOP','U-HOP-12'),('U-SEN','U-SEN-11'),('U-VAN','U-VAN-15'),('U-ICO','U-ICO-12')]:
    parent=next(p for p in new['deliverables'] if p['id']==parent_id)
    assert not any(i['id']==item_id for p in new['deliverables'] for i in p['items'])
    item={'id':item_id,'title':'Yellow-team shield and standard artwork','status':'open','required':True,
        'evidence':'2026-10-11 author confines yellow white replacement to shield/standard artwork. Shared semantic source adapter and four-unit Cycles comparisons prepared;20 close pairs retain raw alpha/masks,10 native projections retain masks and paired normal mattes (one Icon Bearer raw alpha edge pixel differs by11, recorded).13 source protection,19 standalone palette-selection and6 matte/pairing checks pass. art/team_heraldry/yellow_r1/README.md and checks.json. Source verdict, full paired atlas bake, production draw integration, deployment and live QA pending; no game write.',
        'acceptance':'Gold artwork becomes white only for resolved displayed yellow; other team colors keep gold and existing white designs stay white. Metal equipment/armor trim/fittings remain unchanged. Cover all current actions, shapes and selected banks, preserve timing/pivots/masks/scales, review source then accept the installed result separately.'}
    first=parent['items'][0]['id'];parent['items'].insert(0,item)
    indent='        '
    block=indent+json.dumps(item,ensure_ascii=False,indent=2).replace('\n','\n'+indent)
    before='      "items": [\n        {\n          "id": "'+first+'",'
    after='      "items": [\n'+block+',\n        {\n          "id": "'+first+'",'
    replacements.append([before,after])
    row=next(r for r in mod.render(new).decode().splitlines() if r.startswith('| '+item_id+' -'))
    issue.append(['| '+first+' -',row+'\n| '+first+' -'])
rule=('Shared heraldry rule (author, 2026-10-11): gold shield and standard artwork becomes white for the '
      'displayed yellow team; other colors keep gold. Existing white symbols, equipment metal and armor '
      'trim retain their materials. Apply first to Hoplite/Sentinel/Vanguard/Icon Bearer, then to other units '
      'at their next authorized in-game art update. Follow runtime/team-heraldry/README.md and '
      'team_heraldry/yellow_r1/README.md; resolve native renderer RGB, never assume owner4 means yellow. '
      'Review the source material change before full paired sprite export; preserve every frame/pivot/mask.')
files=[p.relative_to(ROOT).as_posix() for p in HERE.iterdir() if p.is_file()]
files += [p.relative_to(ROOT).as_posix() for p in (ROOT/'runtime/team-heraldry').rglob('*') if p.is_file() and not any(x in p.parts for x in ('bin','obj','__pycache__')) and p.suffix!='.pyc']
spec={'whole':files,'rows':[
    {'path':'PROJECT_WORK_ITEMS.json','text':'','replace':replacements},
    {'path':'ISSUES.md','text':'','replace':issue},
    {'path':'art/ART_PROCESS.md','after':None,'text':'## Shield and standard artwork colors\n\n'+rule},
    {'path':'WORK_LOG.md','after':None,'text':'2026-10-11 Sol shared yellow heraldry SOURCE REVIEW: Four-unit semantic artwork adapters and native-color selector prepared;20 close pairs retain raw alpha/masks;10 native projections retain masks and protected normal mattes, with one Icon Bearer source edge alpha pixel differing by11 explicitly recorded.13 protection/19 standalone selection/6 matte-pairing checks PASS. No game/plugin/assets write. art/team_heraldry/yellow_r1/README.md; runtime/team-heraldry/README.md. Author source appearance verdict required by art/ART_PROCESS.md before full four-unit bake; production integration/deployment/live QA pending. Other owners current sources/statuses preserved.'}
]}
(OUT/'record_spec.json').write_text(json.dumps(spec,indent=2)+'\n')
(OUT/'record_message.txt').write_text('art: prepare shared yellow-team white heraldry source review\n\nAgent: Sol (ChatGPT Codex)\n')
subprocess.run([sys.executable,str(ROOT/'tools/git/rowcommit.py'),str(ROOT),str(OUT/'record_spec.json'),str(OUT/'record_message.txt')],check=True)
# ISSUES has historical CRLF outside its LF delivery section. rowcommit keeps
# that mixed layout and can insert our four new rows with CRLF. Repair only
# these owned row endings; never regenerate another owner's delivery rows.
path=ROOT/'ISSUES.md';original=path.read_bytes();fixed=original
for item_id in ('U-HOP-12','U-SEN-11','U-VAN-15','U-ICO-12'):
    pattern=rb'(?m)^(\| '+item_id.encode()+rb' -[^\r\n]*)\r\n'
    fixed,count=re.subn(pattern,lambda m:m[1]+b'\n',fixed)
    assert count<=1
if fixed!=original:
    assert path.read_bytes()==original,'Concurrent ledger update; retry owned newline repair'
    path.write_bytes(fixed)
subprocess.run([sys.executable,str(ROOT/'tools/project_work_items.py')],check=True)
