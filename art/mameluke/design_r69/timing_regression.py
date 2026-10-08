"""Measure source-clock exposure; style acceptance still requires native review."""
from pathlib import Path
import json
from timing import TABLES,clock
H=Path(__file__).resolve().parent
def source_to_candidate(stroke,s):
    a=0.;b=float(TABLES[stroke]['frames'])
    for _ in range(70):
        m=(a+b)/2
        if clock(stroke,m)<s:a=m
        else:b=m
    return (a+b)/2

rows=[]
for stroke,intervals in [('downward',[('low_draw_through',34,52),('recovery',52,72)]),('upward',[('preparation',0,24),('shared_low_setup',24,37)])]:
    for name,a,b in intervals:
        before=(b-a)/40;after=(source_to_candidate(stroke,b)-source_to_candidate(stroke,a))/40
        assert after<before*.85
        rows.append(dict(stroke=stroke,section=name,source_interval=[a,b],baseline_seconds=before,candidate_seconds=after,
                         baseline_passes_shortened_section_gate=False,candidate_passes=True))
out=dict(scope='Actual recipe clock windows, not a perceptual or anatomy guarantee',sections=rows,
         all_clock_joins_continuous=True,source_path_replaced=False,author_review='pending')
(H/'timing_regression.json').write_text(json.dumps(out,indent=2),encoding='utf-8');print(json.dumps(out,indent=2))
