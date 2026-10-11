"""Claim isolated art correction and preserve its actual inputs before editing."""
from pathlib import Path
import json, hashlib, subprocess, datetime
H=Path(__file__).resolve().parent; R=H.parents[3]; W=H/'_work'
W.mkdir(exist_ok=True)
claim='Cataphract R106 forward-thrust height and matched steel lamellar/scale comparison'
log=R/'WORK_LOG.md'
if claim not in log.read_text(encoding='utf8'):
    with log.open('a',encoding='utf8',newline='') as f:
        f.write('\n\n## '+datetime.datetime.now(datetime.timezone.utc).isoformat()+' — '+claim+'\n\nOwner: current Cataphract art chat. Owns only `art/cataphract/review/forward_height_armor_r106/` and its precise U-CAT evidence append. Preserve R105 shield fitting, original fists, sources, horse/cloth, foreign staged and working changes. Headless bounded Blender only. No runtime, sprite export, game launch, installation or desktop use.\n')
rec=json.loads((H.parent/'shield_forearm_fit_r105/medium_d_receipt.json').read_text(encoding='utf8'))
source=R/rec['candidate']; sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(source)==rec['candidate_sha256']
case={'request':"Better, the forward thrust is a bit low, and I just noticed the helmet is darker than the armor, I want to see the lamellar and scale variants side-by-side.",
      'R105_verdict':'Shield correction improved per "Better"; not blanket whole-action/unit/game acceptance.',
      'source':rec['candidate'],'source_sha256':rec['candidate_sha256'],
      'head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),
      'scope':['Slight elevation of the complete right-arm/lance chain during forward delivery, returning to original rest/recovery.',
               'Same pose, helmet, horse coat, shield, camera and lighting for steel lamellar/scale comparison. Original helmet shaders retained for this comparison.'],
      'protected':['Original fist/finger shape, hand grip and lance mount','R105 left forearm/shield fitting and loose rein route','Original full-body source motion, timing, horse, cape/plume dynamics','Source geometry, UVs, texture payloads and shader detail'],
      'status':'PROPOSED; author review pending; no export/install'}
dest=H/'case.json'; assert not dest.exists();dest.write_text(json.dumps(case,indent=2)+'\n',encoding='utf8')
for n in ['WORK_LOG.md','PROJECT_WORK_ITEMS.json','ISSUES.md']:
    (W/('baseline_'+n.replace('.','_'))).write_bytes((R/n).read_bytes())
data=json.loads((R/'PROJECT_WORK_ITEMS.json').read_text(encoding='utf8'))
rows=[]
def walk(x):
    if isinstance(x,dict):
        if str(x.get('id','')).startswith('U-CAT'): rows.append(x)
        for v in x.values():walk(v)
    elif isinstance(x,list):
        for v in x:walk(v)
walk(data)
(W/'work_items.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8')
print(json.dumps([{k:v for k,v in x.items() if k in ['id','title','status','source_approval','export','installation','acceptance']} for x in rows],indent=2))
