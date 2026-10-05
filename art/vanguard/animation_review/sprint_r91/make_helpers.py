"""Reuse audited equipped checks/rendering, adapting only action and sample timing."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;BASE=HERE.parent/'walk_r90'
assert not any((HERE/n).exists() for n in ('verify.py','finish_checks.py','render.py','compose.py')), 'Historical bootstrap only: finalized helpers already exist. Do not overwrite their reviewed refinements.'
s=(BASE/'verify.py').read_text();s=s.replace("src=json.loads((HERE.parent/'walk_r86/source_capture.json').read_text());assert h.sha(src['walk']['scene'])==src['walk']['sha256'];assert h.sha(src['relaxed']['scene'])==src['relaxed']['sha256']",'')
s=s.replace('sample_count=17 if quick else 161','sample_count=21 if quick else 81').replace('f=1+i*(5 if quick else .5)','f=1+i*(2 if quick else .5)')
start=s.index("for sample in src['walk']['rows']:");end=s.index("original=json.loads",start);s=s[:start]+s[end:]
s=s.replace("'donor_lower_body_comparison_samples':len(src['walk']['rows']),'donor_lower_body_max_matrix_error':source_error,",'')
s=s.replace('129 source lower-body matrices compared.','Sprint source retarget provenance recorded separately; no exact walk-source comparison claimed.').replace('R90','R91')
(HERE/'verify.py').write_text(s)
s=(BASE/'finish_checks.py').read_text().replace('range(161)','range(81)').replace("'samples':161","'samples':81").replace('R90','R91');(HERE/'finish_checks.py').write_text(s)
s=(BASE/'render.py').read_text().replace('R90','R91').replace("frames=list(range(1,81,2))","frames=list(range(1,41))").replace("rs.setup_render(cfg,6)","rs.setup_render(cfg,6)")
(HERE/'render.py').write_text(s)
s=(BASE/'compose.py').read_text().replace('walk R90','sprint R91').replace('vanguard_walk_','vanguard_sprint_').replace('_r90.gif','_r91.gif').replace('100/30','100/60').replace("for b in range(5)","for b in range(5)")
(HERE/'compose.py').write_text(s)
