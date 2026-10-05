"""One-time R83 tool preparation and record the author's R82 approval."""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
for stem in ('render_riding_right','compose_riding_right','verify_riding_right','probe_riding_loop'):
    original=HERE/f'{stem}_r82.py';dst=HERE/f'{stem.replace("riding_right","riding_rear_right")}_r83.py'
    assert not dst.exists(),dst
    text=original.read_text(encoding='utf-8').replace('riding_right_r82','riding_rear_right_r83').replace('R82','R83')
    text=text.replace('Right riding shot','Rear-right riding shot').replace('right riding shot','rear-right riding shot').replace('right riding-shot','rear-right riding-shot')
    text=text.replace('right relative firing','rear-right relative firing').replace('Right_Riding_Shooting','Rear_Right_Riding_Shooting')
    text=text.replace('right_riding_two_views','rear_right_riding_two_views')
    text=text.replace('accepted diagonal R81 (top), right R83 (bottom)','accepted right R82 (top), rear-right R83 (bottom)')
    text=text.replace("OUT.parent/'riding_diagonal_r81'","OUT.parent/'riding_right_r82'").replace('matched_diagonal_right.jpg','matched_right_rear_right.jpg')
    text=text.replace("assert x['arm_transport_error']<5e-6 and x['turn_lower_error']<5e-6","assert x['hand_target_error']<5e-6 and x['finger_local_error']<5e-6 and x['turn_lower_error']<5e-6\n        assert abs(x['torso_yaw_deg'])<=120.00001 and x['common_reach_correction_m']<=.06")
    text=text.replace("source keys fitted to R79 continuous native rotation curves,","source keys fitted to R79 continuous native rotation curves; bounded120-degree trunk plus15-degree paired arm aim,")
    dst.write_text(text,encoding='utf-8')
path=HERE.parents[1]/'CURRENT_ART.json';data=json.loads(path.read_text(encoding='utf-8'))
item=data['riding_right_review']
item['status']='Shown R82 rightward riding shot accepted by author on 2026-10-04: Excellent, next! Acceptance covers the shown rightward action only. No export or installation.'
item['author_review']={'status':'accepted_shown_action','date':'2026-10-04','verdict':'Excellent, next!','scope':'Shown rightward riding action; other aim/horse headings remain pending.'}
item['pending'].remove('Author playback review of this rightward riding action')
path.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
readme=HERE.parents[1]/'review/riding_right_r82/README.md'
readme.write_text(readme.read_text(encoding='utf-8')+'''\n## Author approval

2026-10-04: “Excellent, next!” The shown R82 rightward riding shot is accepted.
Other aims/horse facings, cloth, export and runtime integration remain pending.
Generation-time receipts retain their earlier pending status; this verdict
and CURRENT_ART.json record the subsequent scoped author approval.
''',encoding='utf-8')
