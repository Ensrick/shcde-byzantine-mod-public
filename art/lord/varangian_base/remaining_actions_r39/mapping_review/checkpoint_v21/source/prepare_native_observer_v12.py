"""Retain both native tessellations on disagreement; frozen V11 untouched."""
from pathlib import Path
import json,hashlib,ast
OWN=Path(__file__).resolve().parent
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
f11=OWN/'OVERHEAD_V11_FREEZE.json';f=json.loads(f11.read_text())
for p,h in f['sha256'].items():assert sha(p)==h,('Frozen V11 changed',p)
text=(OWN/'observe_overhead_v11.py').read_text()
old="np.savez_compressed(out/(stem+'.npz'),world=verts,triangles=tris,triangle_polygon_ids=observed['triangle_polygon_ids'],"
new="np.savez_compressed(out/(stem+'.npz'),world=verts,triangles=tris,evaluated_triangles=observed['triangles'],triangle_polygon_ids=observed['triangle_polygon_ids'],"
assert text.count(old)==1 and text.count("OWN/'OVERHEAD_V11_FREEZE.json'")==1
text=text.replace(old,new).replace("OWN/'OVERHEAD_V11_FREEZE.json'","OWN/'OVERHEAD_V12_FREEZE.json'")
builder=OWN/'observe_overhead_v12.py';freeze=OWN/'OVERHEAD_V12_FREEZE.json'
assert not builder.exists() and not freeze.exists(),'Fresh V12 required'
ast.parse(text);builder.write_text(text,encoding='utf-8')
result=dict(f);result.update(status='FROZEN V12 polygon-aware observer + complete dual-tessellation failure witness; UNLAUNCHED, exclusive root grant required',
    parent_v11_freeze_sha256=sha(f11),sha256={**f['sha256'],**{p.as_posix():sha(p) for p in [builder,Path(__file__),f11]}},
    changes=f['changes']+' V12 adds only observed evaluated_triangles to changed/failing witness NPZ, retaining both captures on disagreement; independent V11 review found this observability gap. No acceptance/quality/anatomy predicate change.',
    independent_review='lord_remaining_review_r38/v11_polygon_review reviewed V11 source/boundary/capture; one dual-tessellation witness gap corrected in V12. Native phase evidence remains pending.')
freeze.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print('FROZEN',freeze,sha(freeze),'observer',sha(builder))
