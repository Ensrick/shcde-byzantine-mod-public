"""Record observed results, without converting numerical passes into approval."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parent;REPO=ROOT.parents[3]
p=REPO/'art/reference_workflow/cases/lord-coupled-overhead-r17/case.json'
c=json.loads(p.read_text());r=json.loads((ROOT/'authoring_report.json').read_text())
c['allowed_changes']=['Separate native-control action for paired arms, coordinated trunk/backstep, mace transport and recovery','Rigid transport of preserved frozen cape; no claim of rebaked cloth']
c['protected_details']=['Original mesh/UV/weights/materials and original actions','Original curled fists, rest skeleton, native transform/rotation limit seal','No limb stretching, finger edits or independent grasp reversal']
c['reference'].update(exact_equipment_match=False,visual_audition='Original full chop contact sheet reinspected; human-authored right-hand and chest motion used as a guide, not an exact donor',evidence=['art/lord/animation_review/strike_r14/original_source_whole_action.jpg','art/reference_workflow/renderer/output/kaykit_twohand_chop/joints.json'])
c['measurements']=[{'receipt':'art/lord/animation_review/strike_r17/authoring_report.json','last_valid_frame':r.get('last_valid_frame'),'complete_authored_cycle':r.get('complete_authored_cycle',False),'failure':r.get('failure'),'scope':'Pre-key sealed native constraints/fists/paired grasp and actual scoped equipment checks; not visual approval'}]
if r.get('candidate_sha256'):
 c['candidate']={'path':'art/lord/animation_review/strike_r17/Lord_R17_Coupled_Attack_UNAPPROVED.blend','sha256':r['candidate_sha256']}
else:c['candidate']={'path':None,'sha256':None}
c['evidence']=['art/lord/animation_review/strike_r17/README.md','art/lord/animation_review/strike_r17/authoring_report.json']
c['visual_review'].update(status='not_reviewed',candidate_sha256=r.get('candidate_sha256'),reviewer=None,observations=[],remaining_defects=['Actual multi-angle full motion and recovery review pending','Other costume contacts and cloth rebake outside the scoped arm checks'])
c['author_review'].update(status='not_reviewed',candidate_sha256=r.get('candidate_sha256'))
p.write_text(json.dumps(c,indent=2)+'\n')
print(p)
