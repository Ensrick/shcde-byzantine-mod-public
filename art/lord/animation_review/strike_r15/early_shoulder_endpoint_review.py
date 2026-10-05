"""Inspect the last authored valid pose of the rejected follow-through trial."""
from pathlib import Path
F=Path(__file__).resolve();p=F.with_name('exact_skin_review.py');code=p.read_text()
for old,new in [('Lord_R15_Exact_Skin_Endpoint_ONLY','Lord_R15_Early_Shoulder_Motion_Probe'),('frame_set(44)','frame_set(35)'),("'frame':44","'frame':35"),("ROOT/'exact_skin_review'","ROOT/'early_shoulder_endpoint_review'")]:
 assert old in code,old
 code=code.replace(old,new)
exec(compile(code,str(p),'exec'))
