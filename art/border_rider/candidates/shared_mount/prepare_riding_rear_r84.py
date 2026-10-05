"""Create scoped R84 review tools and record the subsequent R83 approval."""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
for stem in ('render_riding_rear_right','compose_riding_rear_right','probe_riding_loop'):
    old=HERE/f'{stem}_r83.py';dst=HERE/f'{stem.replace("rear_right","rear")}_r84.py'
    assert not dst.exists(),dst
    text=old.read_text(encoding='utf-8').replace('riding_rear_right_r83','riding_rear_r84').replace('R83','R84')
    text=text.replace('Rear-rear-right','Straight-rear').replace('Rear-right','Straight-rear').replace('rear-right','straight-rear')
    text=text.replace('rear_right_riding_two_views','rear_riding_two_views').replace('Rear_Right_Riding_Shooting','Rear_Riding_Shooting')
    text=text.replace("OUT.parent/'riding_right_r82'","OUT.parent/'riding_rear_right_r83'").replace('accepted right R82 (top), straight-rear R84 (bottom)','accepted rear-right R83 (top), straight-rear R84 (bottom)')
    text=text.replace('matched_right_rear_right.jpg','matched_rear_right_rear.jpg')
    text=text.replace('R67 full-action source keys fitted to R79 continuous native rotation curves; bounded120-degree trunk plus15-degree paired arm aim,', 'Exact accepted R79 stationary leftward rear action carried onto R80 connected gallop,')
    dst.write_text(text,encoding='utf-8')
path=HERE.parents[1]/'CURRENT_ART.json';data=json.loads(path.read_text(encoding='utf-8'))
item=data['riding_rear_right_review']
item['status']='Shown R83 rear-right riding shot accepted by author on 2026-10-04: Good! Next! No export or installation.'
item['author_review']={'status':'accepted_shown_action','date':'2026-10-04','verdict':'Good! Next!','scope':'Shown rear-right riding action only; remaining aims/horse facings still pending.'}
item['pending'].remove('Author playback review of this rear-right riding action')
path.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
readme=HERE.parents[1]/'review/riding_rear_right_r83/README.md'
readme.write_text(readme.read_text(encoding='utf-8')+'''\n## Author approval

2026-10-04: “Good! Next!” The shown R83 rear-right riding shot is accepted.
Other aims/horse facings, cloth, export and runtime integration remain pending.
Generation-time receipts retain their earlier pending status; this verdict
and CURRENT_ART.json record the subsequent scoped author approval.
''',encoding='utf-8')
