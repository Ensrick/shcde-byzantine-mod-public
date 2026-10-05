"""Inspect the preserved valid frame24 of a rejected partial trial; no approval."""
from pathlib import Path
F=Path(__file__).resolve();p=F.with_name('exact_skin_review.py');code=p.read_text()
for old,new in [('Lord_R15_Exact_Skin_Endpoint_ONLY','Lord_R15_Analytic_Motion_Probe'),('frame_set(44)','frame_set(24)'),("'frame':44","'frame':24"),("ROOT/'exact_skin_review'","ROOT/'rejected_midstroke_review'")]:
 assert code.count(old)>=1,old;code=code.replace(old,new)
exec(compile(code,str(p),'exec'))
