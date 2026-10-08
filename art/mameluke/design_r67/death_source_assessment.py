"""Read-only source preparation, not an animation or approval."""
from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent
shared=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
inventory=shared/'art/cataphract/review/border_death_r68/source_inventory.json'
drop=shared/'art/cataphract/review/lance_drop_r69/scene_receipt.json'
data=json.loads(inventory.read_text());receipt=json.loads(drop.read_text())
approval_path=drop.parent/'author_approval.json'
approval=json.loads(approval_path.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
donor=shared/data['donor']['path'];revised=Path(receipt['scene'])
assert sha(donor)==data['donor']['sha256']
assert sha(revised)==receipt['sha256']
assert approval['status']=='3D-APPROVED' and approval['sha256']==sha(revised)
out=dict(assessment_only=True,implemented=False,installed=False,
    ordinary_fall=dict(path=str(donor),sha256=sha(donor),
      horse_motion='Quaternius human-authored Death clip',rider_motion='Existing local Bullet adaptation; not mocap',
      recorded_rigs={n:dict(bones=len(v['bones']),action=v.get('action')) for n,v in data['donor']['rigs'].items()}),
    revised_cataphract_pole=dict(path=str(revised),sha256=sha(revised),author_review=approval['status'],approval_scope=approval['scope'],author_quote=approval['author_quote'],
      lesson='Collision proxy at shaft midpoint, not visible butt origin. Mameluke3.2m pole requires its own1.6m proxy and independent solve.'),
    evidence_hashes={str(inventory):sha(inventory),str(drop):sha(drop),str(approval_path):sha(approval_path)},
    next_steps=['Choose a current Mameluke recipient; guarded75-bone melee and65-bone shooting setups are distinct.',
      'Audit complete full-body donor and fixed original fists; adapt only within native bounds.',
      'Move mesh and rig together during root floor travel; rebind shield to falling forearm.',
      'Solve actual Mameluke equipment contacts and garment settling separately for saber/lance loadouts.',
      'Render complete fall, release, settling and visible corpse hold from front and both sides.',
      'Ordinary death first; arrow death remains separate coverage.'])
(H/'death_source_assessment.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
print(json.dumps(out,indent=2))
