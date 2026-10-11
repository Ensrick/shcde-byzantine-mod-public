"""Claim a material-only candidate and pin the reviewed R106 source."""
from pathlib import Path
import datetime, hashlib, json, subprocess
H=Path(__file__).resolve().parent; R=H.parents[3]; W=H/'_work'
W.mkdir(exist_ok=True)
receipt=json.loads((H.parent/'forward_height_armor_r106/scene_receipt.json').read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
source=R/receipt['scene']; assert sha(source)==receipt['scene_sha256']
claim='Cataphract R107 helmet steel brightness'
with (R/'WORK_LOG.md').open('a',encoding='utf8',newline='') as f:
    f.write('\n'+datetime.datetime.now(datetime.timezone.utc).isoformat()+' Sol CLAIM '+claim+': author says the helmet in both is a tad dark. Own only art/cataphract/review/helmet_steel_r107 and exact U-CAT appearance evidence. Small steel albedo change on private copies of the two actual helmet materials; preserve original texture/normal/wear, roughness/metallic, geometry, fists, shield, motion, armor and cloth. Fixed-light lamellar/scale comparison and native-size proofs; no game/runtime/export/install/desktop or other-owner edits.\n')
case={'request':'Yeah, the helmet in both is a tad dark.', 'source':receipt['scene'], 'source_sha256':receipt['scene_sha256'],
 'scope':'Slightly brighter steel albedo on the helmet shell and hanging scale material only; matched lamellar/scale review.',
 'protected':['Original geometry, UVs, all textures and wear/normal inputs','Original metallic/roughness, armor materials and team colors','R106 motion, grip, shield, horse and cloth'],
 'author_review':'PENDING','status':'PROPOSED','helmet_object':'R93_Cataphract_Helmet',
 'head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()}
(H/'case.json').write_text(json.dumps(case,indent=2)+'\n',encoding='utf8')
data=json.loads((R/'PROJECT_WORK_ITEMS.json').read_text(encoding='utf8'))
rows=[]
def walk(x):
    if isinstance(x,dict):
        if str(x.get('id','')).startswith('U-CAT'):rows.append(x)
        for v in x.values():walk(v)
    elif isinstance(x,list):
        for v in x:walk(v)
walk(data)
(W/'work_items.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8')
print('R107 claim and source pinned; existing Cataphract work items read.')
