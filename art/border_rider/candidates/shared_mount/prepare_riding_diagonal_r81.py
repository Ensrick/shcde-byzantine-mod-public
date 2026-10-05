"""Create scoped R81 review tools from the preserved R80 tooling."""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
for stem in ('render_riding_shot','compose_riding_shot','verify_riding_shot','probe_riding_loop'):
    src=HERE/f'{stem}_r80.py'
    dst=HERE/f'{stem.replace("riding_shot","riding_diagonal")}_r81.py'
    assert not dst.exists(),dst
    text=src.read_text(encoding='utf-8').replace('riding_shot_r80','riding_diagonal_r81').replace('R80','R81')
    text=text.replace('Forward riding shot','Forward-right riding shot').replace('forward riding-shot','forward-right riding-shot')
    text=text.replace('forward riding shot','forward-right riding shot').replace('forward relative','forward-right relative')
    text=text.replace('forward_riding_two_views','diagonal_riding_two_views').replace('Forward_Riding_Shooting','Diagonal_Riding_Shooting')
    if stem=='verify_riding_shot':
        needle="assert x[k]<5e-6"
        text=text.replace(needle,needle+"\n        assert x['arm_transport_error']<5e-6 and x['turn_lower_error']<5e-6")
    dst.write_text(text,encoding='utf-8')
out=HERE.parents[1]/'review/riding_diagonal_r81'
(out/'.gitignore').write_text('_frames/\n_tools/\n',encoding='utf-8')
(out/'DESIGN.md').write_text('''# R81 forward-right riding shot

One next reviewable relative firing direction: -45 degrees over accepted R80.
Reuse the complete source action with its draw/release/recovery and independent
horse clock. Distribute the turn over the connected spine; transport complete
arms and equipment with the chest, without repeating world-space forearm roll.
Keep R80 forward and R79 rear checkpoints, original fists and source geometry.
''',encoding='utf-8')
(out/'changes.md').write_text('''# R81 changes

- Gradual -45 degree aim, using existing decelerating turn and eased recovery.
- Native arm transport and unchanged lower-body checks added to R80 guards.
- Same 30fps, 120-phase complete action and fixed full-horse cameras.
- No source mesh/material changes, game export or installation.
''',encoding='utf-8')
current=HERE.parents[1]/'CURRENT_ART.json'
r=json.loads(current.read_text())
a=r['riding_shot_review']
a['status']='Shown R80 forward riding shot accepted by author on 2026-10-04: Looking good, next. Acceptance covers the shown forward riding action only. No export or installation.'
a['author_review']={'status':'accepted_shown_action','date':'2026-10-04','verdict':'Looking good, next','scope':'Shown forward riding shot; other firing/horse headings remain pending.'}
a['pending'].remove('Author playback review of forward riding shot')
current.write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
readme=out.parent/'riding_shot_r80/README.md'
readme.write_text(readme.read_text(encoding='utf-8')+'''\n## Author approval

2026-10-04: “Looking good, next.” The shown R80 forward riding shot is accepted.
Other aim headings, horse facings, cloth, export and runtime integration remain
pending. Earlier probe/media receipts retain their generation-time pending
status; this verdict and CURRENT_ART.json record the subsequent approval.
''',encoding='utf-8')
