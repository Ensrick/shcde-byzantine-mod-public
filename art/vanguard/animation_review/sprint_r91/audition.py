import json
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3];p=REPO/'art/reference_workflow/cases/vanguard-sprint-r91/case.json';d=json.loads(p.read_text())
d['reference'].update(exact_equipment_match=False,visual_audition='Complete original source: all 21 phases in each of front/right/rear/left/quarter inspected; athletic full-body sprint, alternating support and flight. Source is unarmed, so no direct weapon/shield motion match.',evidence=['donor/Sprint_Loop_multiview.gif','donor/receipt.json','D:/Codex-art-work/shcde-byzantine-mod/vanguard-sprint-r91/donor_right_complete.jpg'])
d['allowed_changes']=['New full Sprint_Loop action on existing review rig; arm motion adapted around accepted equipped carry; one constant ground offset.']
d['protected_details']=['R90 accepted walk and earlier accepted actions','Original hand meshes and finger local rotations','All equipment mounts, mesh/UV/weights and materials/textures','Original guarded native rig']
d['required_phases']=['left_support','left_push_off','flight','right_support','right_push_off','loop_seam'];p.write_text(json.dumps(d,indent=2)+'\n')
