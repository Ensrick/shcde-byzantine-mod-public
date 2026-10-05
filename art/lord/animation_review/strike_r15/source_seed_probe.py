"""Restart actual-skin fitting from the accepted source control branch.

The failed endpoint's extreme Euler branch is not an authority for a fresh fit.
This keeps the original shoulder bounds and positive hinges, and remains a
disposable endpoint, never a completed animation.
"""
from pathlib import Path
p=Path(__file__).with_name('exact_skin_endpoint.py');code=p.read_text()
code=code.replace('x,cost=fit(np.array(start))','x,cost=fit(seed)')
code=code.replace('range(65)','range(100)')
code=code.replace('exact_skin_endpoint_report.json','source_seed_report.json').replace('Lord_R15_Exact_Skin_Endpoint_ONLY','Lord_R15_Source_Seed_Endpoint_ONLY')
exec(compile(code,str(p),'exec'))
