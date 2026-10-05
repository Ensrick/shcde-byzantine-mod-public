"""Render the saved analytic endpoint as-is, never apply a different fit."""
from pathlib import Path
p=Path(__file__).with_name('exact_skin_review.py');code=p.read_text()
code=code.replace('Lord_R15_Exact_Skin_Endpoint_ONLY','Lord_R15_Analytic_Free_Grip_Endpoint_ONLY').replace("ROOT/'exact_skin_review'","ROOT/'analytic_free_grip_review'")
exec(compile(code,str(p),'exec'))
