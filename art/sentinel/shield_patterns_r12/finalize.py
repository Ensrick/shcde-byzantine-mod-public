"""Record scoped approvals and point current review to four new layouts."""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent;UNIT=HERE.parent;OLD=UNIT/'shield_patterns_r11'
registry=json.loads((HERE/'manifest.json').read_text());assert len(registry['patterns'])==7
old=json.loads((OLD/'manifest.json').read_text())
approval={'date':'2026-10-02','author_words':'I like them all','scope':'All six R11 shield patterns; no exclusions. Later alterations preserve approval of those exact versions.',
          'approved_patterns':[{k:p[k] for k in ['number','key','candidate_sha256']} for p in old['patterns']],
          'subsequent_edits':'R12 revised 3/4/5 and added 7 pending review; CURRENT_REVIEW/R12 registry hold current choices.'}
(OLD/'approval.json').write_text(json.dumps(approval,indent=2))
tracker=json.loads((UNIT/'CURRENT_REVIEW.json').read_text())
tracker.update(current_candidate=registry['patterns'][2]['candidate'],
               current_candidate_note='First revised pattern preview only; all seven possible patterns retained, no default selected',
               current_candidates=[p['candidate'] for p in registry['patterns']],
               request='Add reference diamond ring; reduce cross bars/discs and crescent/star; white crescent border; intersecting gold border on both crosses',
               preview='shield_patterns_r12/out/red_close_grid.png',blue_preview='shield_patterns_r12/out/blue_close_grid.png',
               side_preview='shield_patterns_r12/out/red_side_grid.png',whole_figure='shield_patterns_r12/out/red_full_grid.png',
               before_after='shield_patterns_r12/out/red_comparison.png',
               status='six_R11_patterns_accepted_revised_3_4_5_and_added_7_pending_review',
               pattern_selection={'chosen':[p['key'] for p in registry['patterns']],'excluded':[],
                                  'approved_version':'All six R11 versions','current_approved_numbers':[1,2,6],
                                  'pending_current_numbers':[3,4,5,7],'registry':'shield_patterns_r12/manifest.json'},
               shield_author_feedback={'candidate':'shield_patterns_r11/manifest.json','words':'I like them all','status':'All six R11 accepted; subsequent edits pending preview review'},
               last_author_verdict={'candidate':'shield_patterns_r11/manifest.json','scope':'All six R11 shield designs','words':'I like them all'},
               shield_fit='Accepted R10 round shield/boss removal unchanged. R12 changes paint layouts only: 178 outward faces, one extra planar UV; board/rim/grip/mount/pose/rig/actions preserved. Seven options tracked; revised 3/4/5 and additional 7 await review. Static color/layout proof only.')
(UNIT/'CURRENT_REVIEW.json').write_text(json.dumps(tracker,indent=2))
for key in ['crescent_star','tetragrammatic_cross','four_discs_cross','diamond_ring']:
    p=HERE/key/'manifest.json';m=json.loads(p.read_text());m['status']='R11 all six accepted; revised 3/4/5 and new diamond ring awaiting review. Static material-only variants; no runtime/sprite/animation changes.';p.write_text(json.dumps(m,indent=2))
