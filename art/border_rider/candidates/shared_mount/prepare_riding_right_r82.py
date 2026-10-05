"""One-time creation of R82 tools and recording the author's R81 approval."""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
mapping={
 'riding_diagonal_r81.py':'riding_right_r82.py',
 'render_riding_diagonal_r81.py':'render_riding_right_r82.py',
 'compose_riding_diagonal_r81.py':'compose_riding_right_r82.py',
 'verify_riding_diagonal_r81.py':'verify_riding_right_r82.py',
 'probe_riding_loop_r81.py':'probe_riding_loop_r82.py',
}
for original,new in mapping.items():
    dst=HERE/new;assert not dst.exists(),dst
    text=(HERE/original).read_text(encoding='utf-8')
    text=text.replace('riding_diagonal_r81','riding_right_r82').replace('R81','R82')
    text=text.replace('forward-right','right').replace('Forward-right','Right')
    text=text.replace('AIM_DEGREES=-45','AIM_DEGREES=-90')
    text=text.replace('Diagonal_Riding_Shooting','Right_Riding_Shooting')
    text=text.replace('diagonal_riding_two_views','right_riding_two_views')
    text=text.replace('matched_forward_diagonal.jpg','matched_diagonal_right.jpg')
    text=text.replace('accepted forward R80 (top), diagonal R82 (bottom)','accepted diagonal R81 (top), right R82 (bottom)')
    text=text.replace("OUT.parent/'riding_shot_r80'","OUT.parent/'riding_diagonal_r81'")
    text=text.replace(".write_text(decode.stderr,encoding='utf-8')",".write_text('\\n'.join(line.rstrip() for line in decode.stderr.splitlines())+'\\n',encoding='utf-8')")
    dst.write_text(text,encoding='utf-8')
current=HERE.parents[1]/'CURRENT_ART.json'
data=json.loads(current.read_text(encoding='utf-8'))
item=data['riding_diagonal_review']
item['status']='Shown R81 diagonal riding shot accepted by author on 2026-10-04: good, next. Acceptance covers the shown forward-right riding action only. No export or installation.'
item['author_review']={'status':'accepted_shown_action','date':'2026-10-04','verdict':'good, next','scope':'Shown forward-right riding shot; remaining aims/horse facings still pending.'}
item['pending'].remove('Author playback review of this diagonal riding action')
current.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
readme=HERE.parents[1]/'review/riding_diagonal_r81/README.md'
readme.write_text(readme.read_text(encoding='utf-8')+'''\n## Author approval

2026-10-04: “good, next.” The shown R81 diagonal riding shot is accepted.
Acceptance is scoped to this forward-right action. Other aims, horse facings,
cloth, export and runtime integration remain pending. Generation-time receipts
retain their earlier pending status; this verdict and CURRENT_ART.json record
the subsequent author approval.
''',encoding='utf-8')
