"""One-time R85 tool preparation and record the author's subsequent R84 verdict."""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
for stem in ('riding_rear_right','render_riding_rear_right','compose_riding_rear_right','verify_riding_rear_right','finalize_riding_rear_right','probe_riding_loop'):
    old=HERE/f'{stem}_r83.py';dst=HERE/f'{stem.replace("rear_right","rear_left")}_r85.py'
    assert not dst.exists(),dst
    text=old.read_text(encoding='utf-8').replace('riding_rear_right_r83','riding_rear_left_r85').replace('R83','R85')
    text=text.replace('Rear-rear-right','Rear-left').replace('rear-right','rear-left').replace('Rear_Right','Rear_Left')
    text=text.replace('riding_rear_right_review','riding_rear_left_review').replace("aim='rear_right'","aim='rear_left'").replace('probe_riding_loop_r83.py','probe_riding_loop_r85.py')
    text=text.replace('larger rear-quarter aim','leftward rear-quarter aim')
    text=text.replace('rear_right_riding_two_views','rear_left_riding_two_views')
    text=text.replace('AIM_DEGREES=-135;TORSO_DEGREES=-120','AIM_DEGREES=135;TORSO_DEGREES=120')
    text=text.replace("OUT.parent/'riding_right_r82'","OUT.parent/'riding_rear_r84'")
    text=text.replace('accepted right R82 (top), rear-left R85 (bottom)','accepted straight rear R84 (top), rear-left R85 (bottom)')
    text=text.replace('matched_right_rear_right.jpg','matched_rear_rear_left.jpg')
    # R85's numerical fitting baseline is the unchanged forward action, not
    # its preceding displayed action's different rear-specific arm source.
    text=text.replace("OUT.parent/'riding_right_r82/pose_probe.json'","OUT.parent/'riding_shot_r80/pose_probe.json'")
    text=text.replace("assert min(x['aim_yaw_deg'] for x in rows)==-135", "assert max(x['aim_yaw_deg'] for x in rows)==135")
    text=text.replace("relative_aim_degrees=-135", "relative_aim_degrees=135")
    text=text.replace("if abs(result['torso_yaw_deg'])>120.00001", "if not 0<=result['torso_yaw_deg']<=120.00001")
    text=text.replace("assert abs(x['torso_yaw_deg'])<=120.00001", "assert 0<=x['torso_yaw_deg']<=120.00001")
    text=text.replace('R82/R85','R84/R85').replace('matched R82 baseline','matched R80 baseline').replace('its R82 baseline','its R80 baseline')
    text=text.replace('Complete R80 curve/horse source; accepted R80/R81/R82 riding and R79 stationary rear remain protected','Complete R80 curve/horse source and bounded R83 arm-target recipe; accepted R80–R84 actions preserved')
    if stem=='riding_rear_right':
        marker="    if not 0<=result['torso_yaw_deg']<=120.00001:result['failures'].append('torso_turn')"
        assert text.count(marker)==1
        text=text.replace(marker,marker+"\n    if .82<=f['time_s']<=3.0 and result['shield_contacts']['torso']:result['failures'].append('turn_shield_torso')")
    if stem=='verify_riding_rear_right':
        marker="        assert x['shield_contacts']['bow']==0 and x['shield_contacts']['string']==0 and x['shield_contacts']['horse']==0"
        assert text.count(marker)==1
        text=text.replace(marker,"        assert x['shield_contacts']['bow']==0 and x['shield_contacts']['string']==0 and x['shield_contacts']['arrow']==0 and x['shield_contacts']['horse']==0\n        if .82<=x['time_s']<=3.0:assert x['shield_contacts']['torso']==0")
    dst.write_text(text,encoding='utf-8')
path=HERE.parents[1]/'CURRENT_ART.json';data=json.loads(path.read_text(encoding='utf-8'))
item=data['riding_rear_review']
item['status']='Shown R84 straight-rear riding shot accepted by author on 2026-10-04: Excellent! Next. No export or installation.'
item['author_review']={'status':'accepted_shown_action','date':'2026-10-04','verdict':'Excellent! Next','scope':'Shown straight-rear leftward riding action only; remaining aims/horse facings still pending.'}
item['pending'].remove('Author playback review of this straight-rear riding action')
path.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
readme=HERE.parents[1]/'review/riding_rear_r84/README.md'
readme.write_text(readme.read_text(encoding='utf-8')+'''\n## Author approval

2026-10-04: “Excellent! Next”. The shown R84 straight-rear riding shot,
turning through the left, is accepted. Other aims/horse facings, cloth, export
and runtime integration remain pending. Generation-time receipts retain their
earlier pending status; this verdict and CURRENT_ART record subsequent approval.
''',encoding='utf-8')
