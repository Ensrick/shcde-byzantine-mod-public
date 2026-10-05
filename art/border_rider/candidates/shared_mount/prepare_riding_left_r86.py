"""One-time left-riding review scaffolding and subsequent R85 approval."""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
for stem in ('riding_rear_left','render_riding_rear_left','compose_riding_rear_left','verify_riding_rear_left','finalize_riding_rear_left','probe_riding_loop'):
    dst=HERE/f'{stem.replace("rear_left","left")}_r86.py';assert not dst.exists(),dst
    text=(HERE/f'{stem}_r85.py').read_text(encoding='utf-8')
    text=text.replace('riding_rear_left_r85','riding_left_r86').replace('probe_riding_loop_r85.py','probe_riding_loop_r86.py').replace('R85','R86')
    text=text.replace('riding_rear_left_review','riding_left_review').replace("aim='rear_left'","aim='left'")
    text=text.replace('rear-left','leftward').replace('Rear-left','Leftward').replace('Rear_Left','Left')
    text=text.replace('rear_left_riding_two_views','left_riding_two_views')
    text=text.replace('AIM_DEGREES=135;TORSO_DEGREES=120','AIM_DEGREES=90;TORSO_DEGREES=90')
    text=text.replace("==135 and metrics['max_torso_turn_deg']<=120.00001","==90 and metrics['max_torso_turn_deg']<=90.00001")
    text=text.replace('relative_aim_degrees=135','relative_aim_degrees=90').replace('<=120.00001','<=90.00001')
    text=text.replace("OUT.parent/'riding_rear_r84'","OUT.parent/'riding_rear_left_r85'")
    text=text.replace('accepted straight rear R84 (top), leftward R86 (bottom)','accepted rear-left R85 (top), leftward R86 (bottom)')
    text=text.replace('matched_rear_rear_left.jpg','matched_rear_left_left.jpg')
    text=text.replace('R84/R86','R85/R86').replace('leftward rear-quarter aim','leftward side aim')
    text=text.replace('bounded120-degree trunk plus15-degree paired arm aim','connected90-degree native trunk turn with complete arms carried intact')
    text=text.replace('Bounded120-degree trunk turn with15 degrees of paired native arm aim. Common bow/wrist target block, calibrated complete arm chains, original finger bases and source-relative forearm twist.','Connected90-degree trunk turn carries the complete native arms, original finger bases and weapon targets intact. No additional arm refit or axial correction.')
    text=text.replace('Complete R80 curve/horse source and bounded R83 arm-target recipe; accepted R80–R84 actions preserved','Complete R80 curve/horse source through R85 adapter with zero extra arm aim; accepted R80–R85 actions preserved')
    dst.write_text(text,encoding='utf-8')
path=HERE.parents[1]/'CURRENT_ART.json';data=json.loads(path.read_text(encoding='utf-8'))
item=data['riding_rear_left_review']
item['status']='Shown R85 rear-left riding shot accepted by author on 2026-10-04: Good, next! No export or installation.'
item['author_review']={'status':'accepted_shown_action','date':'2026-10-04','verdict':'Good, next!','scope':'Shown rear-left riding action only; remaining aims/horse facings still pending.'}
item['pending'].remove('Author playback review of this rear-left riding action')
path.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
readme=HERE.parents[1]/'review/riding_rear_left_r85/README.md'
readme.write_text(readme.read_text(encoding='utf-8')+'''\n## Author approval

2026-10-04: “Good, next!” The shown R85 rear-left riding shot is accepted.
Other aims/horse facings, cloth, export and runtime integration remain pending.
Generation-time receipts retain their earlier pending status; this verdict
and CURRENT_ART record subsequent scoped approval.
''',encoding='utf-8')
