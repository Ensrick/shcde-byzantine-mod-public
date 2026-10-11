"""Pin the last shown native and prepare this isolated material correction."""
from pathlib import Path
import hashlib,json,datetime,ast
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';P=H.parent/'helmet_steel_r107'
W.mkdir(exist_ok=True)
prior=json.loads((P/'scene_receipt.json').read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(R/prior['scene'])==prior['scene_sha256']
with (R/'WORK_LOG.md').open('a',encoding='utf8',newline='') as f:
    f.write('\n'+datetime.datetime.now(datetime.timezone.utc).isoformat()+' Sol CLAIM Cataphract R108: author says R107 helmet is "Still a tad dark". Own art/cataphract/review/helmet_steel_r108 and exact appearance evidence only. Preserve R107 native/media/backup. Slight dark/midtone lift on two private helmet materials; original texture/normal/wear, metal/roughness, body/armor/team colors and R106 motion/grip/shield/horse/cloth protected. Matched native review, no game/runtime/export/install/desktop.\n')
(H/'case.json').write_text(json.dumps({'request':'Still a tad dark','prior_tone_verdict':'R107 needs further brightening; no new motion or unit approval.',
 'source':prior['scene'],'source_sha256':prior['scene_sha256'],'helmet_object':prior['helmet_object'],
 'scope':'Gentle gamma lift of the final existing textured helmet albedo, retaining the R107 steel ramp and all other shader inputs.',
 'status':'PROPOSED','author_review':'PENDING'},indent=2)+'\n',encoding='utf8')
for name in ['run.ps1','render.py','compose.py','seal_review.py','backup.py','record_art_only.py']:
    code=(P/name).read_text(encoding='utf8').replace('R107','R108').replace('helmet_steel_r107','helmet_steel_r108')
    if name=='backup.py':code=code.replace("H.parent/'forward_height_armor_r106/backup_manifest.json'","H.parent/'helmet_steel_r107/backup_manifest.json'").replace('protected R106 archive','protected R107 archive')
    if name=='seal_review.py':
        code=code.replace('modest visible brightness lift','further dark/midtone brightness lift')
    if name=='record_art_only.py':
        code=code.replace('brighter helmet steel PROPOSED','further helmet tone lift PROPOSED')
        code=code.replace('Two private native helmet material slots; original texture/normal/wear and metallic/roughness retained.','Author says R107 still a tad dark. Two private native helmet material slots add a gentle albedo gamma lift; original texture/normal/wear, R107 ramp and metallic/roughness retained.')
        code=code.replace('Shared board recorder preflight refused foreign JSON/display divergence before any write; own parent/U-CAT-03 evidence append deferred, guard intact.','Appearance verdict is tracked in the owned review and work log; shared board statuses/foreign rows remain unchanged.')
        code=code.replace('Leave shared board divergence intact; record only owned art and work log.','Record only owned art and work log; no shared board rewrite.')
    if name.endswith('.py'):ast.parse(code)
    assert not (H/name).exists();(H/name).write_text(code,encoding='utf8')
audit=(P/'audit.py').read_text(encoding='utf8').replace("not m.name.startswith('R107_')","not m.name.startswith('R108_')")
(H/'audit.py').write_text(audit,encoding='utf8')
print('R108 isolated claim/helpers/source prepared; rejected R107 tone retained.')
