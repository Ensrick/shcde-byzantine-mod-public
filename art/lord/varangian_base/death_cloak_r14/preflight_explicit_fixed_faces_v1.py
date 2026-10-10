"""Check actual43 support mask against every explicit physical triangle."""
from pathlib import Path
base=Path(__file__).with_name('preflight_collar_polygons_v2.py');code=base.read_text()
assert code.count("assert mode in ['all120','shoulder43']")==1
code=code.replace("assert mode in ['all120','shoulder43']","assert mode=='shoulder43'")
assert code.count('assert len(pins)==120')==1
code=code.replace('assert len(pins)==120','assert len(pins)==43 and all(len(p.vertices)==3 for p in cloth.data.polygons)')
code=code.replace('All original polygons whose entire boundary is selected as fixed. No assumed diagonal in mixed/free quads.','Actual explicit physical triangles whose complete boundary belongs to the actual43 selected supports. No mixed quad interpretation.')
exec(compile(code,str(base),'exec'),globals())
