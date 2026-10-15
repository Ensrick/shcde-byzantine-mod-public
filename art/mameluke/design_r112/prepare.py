"""Record exact author approval and claim the next source-only art task."""
from pathlib import Path
import hashlib,json,subprocess
P=Path(__file__).resolve().parents[3];H=Path(__file__).resolve().parent
R=P.parent/'shcde-byzantine-mod'
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r112')
O.mkdir(parents=True,exist_ok=True)
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,x):p.write_bytes((json.dumps(x,indent=2,ensure_ascii=False)+'\n').encode())
prior=H.parent/'design_r111'
review=json.loads((prior/'CURRENT_REVIEW.json').read_text())
for row in review['native_banks'].values():assert sha(row['scene'])==row['sha256']
media=json.loads((prior/'media_receipt.json').read_text())
approval=prior/'AUTHOR_APPROVAL_2026-10-15.json';assert not approval.exists()
write(approval,dict(date='2026-10-15',quote="Looks good! Let's proceed with the next thing?",source_commit='9454d42bcaf9b26021c13b311c4b246950f5432f',native_banks=review['native_banks'],shown_media_receipt_sha256=sha(prior/'media_receipt.json'),scope='Eight shown complete current-outfit attacks, scale and lamellar: saber downward/upward, lance forward/downward. Appearance and local cuff/sleeve fit accepted as shown. Other actions, palettes, sprites and runtime remain separate.',waist_finding_disposition='Existing waist trim/sash poke-through accepted as shown for this native review. Historical OPEN_FIT_OBSERVATIONS.json preserved; no geometric repair claimed. Recheck before export.',author_native_approved=True,installed=False,next='Mounted archery audit/adoption on current outfits, stationary and riding, all relative aims.'))
claim='2026-10-15 Sol CLAIM Mameluke R112 mounted archery: author approves eight R111 melee clips. Own private art/mameluke/design_r112, R111 new approval and scoped checklist/handoff/tracker; shared own docs/art artifact/evidence/log row only. Preserve R108-R111 native/source motion and original hands. Resolve R58/R60/R62 bow plus current Border Rider layered/phase lessons; prepare current-outfit complete standing/riding shooting review, no sprites/runtime/game/desktop/Downloads scratch.'
p=R/'WORK_LOG.md';raw=p.read_bytes();assert claim.encode() not in raw
with p.open('ab') as f:f.write((claim+'\n').encode())
write(H/'TASK.json',dict(request="Looks good! Let's proceed with the next thing?",r111_approval=str(approval),claim=claim,outputs=str(O),scope='Next review gate: mounted archery. Complete current-outfit actions first; no sprite or runtime promotion.',preserve=['R108 idles','R109 walk','R110 gallop','R111 melee','R58 shooting motion','R60 case fit','R62 conditional diagonal back lance','Original meshes/materials/hands/fingers and source guard profiles']))
print(json.dumps({'approval':str(approval),'claim_written':True,'output':str(O)}))
