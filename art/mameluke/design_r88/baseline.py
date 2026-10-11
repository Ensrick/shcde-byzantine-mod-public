"""Actual rejected native fails direct fitted-source identity; saved candidate passes."""
from pathlib import Path
import bpy,json,sys
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import guard as g
I=json.loads((H/'intake.json').read_text(encoding='utf-8'))
D=json.loads((H/'source_probe.json').read_text(encoding='utf-8'))['cataphract']
S=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'))
assert g.sha(I['failed_scene'])==I['failed_sha256'] and g.sha(S['scene'])==S['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=I['failed_scene']);rows=[]
for old,source in [('Mameluke_R87_Complete_Nordwar_Coat_Sleeves_Trousers','Cataphract_R83_Full_Original_Torso'),
                   ('Mameluke_R87_Complete_Nordwar_Gauntlets_Greaves_Boots','Cataphract_R83_Full_Original_boots')]:
    ob=bpy.data.objects[old];actual=g.geo(ob);expected=D['body'][source]['geometry']
    assert actual!=expected,'Rejected raw fit unexpectedly matches the fitted Cataphract source'
    candidate=next(z for z in S['parts'] if z['source_object']==source)
    assert candidate['geometry']==expected and S['reopened_checks']['donor_body_geometry_uv_weights_exact']
    rows.append(dict(source_object=source,rejected_geometry=actual,expected_fitted_geometry=expected,
        candidate_geometry=candidate['geometry'],rejected_vertices=len(ob.data.vertices),candidate_vertices=candidate['vertices']))
(H/'regression.json').write_text(json.dumps(dict(failed_scene_sha256=I['failed_sha256'],current_scene_sha256=S['scene_sha256'],
    fitted_source_sha256=I['cataphract_sha256'],rejected_RED=True,candidate_GREEN=True,rows=rows,
    coverage='Actual rejected native measured here; Cataphract source independently measured in probe.py; current native verified after save/reopen in build.py and again before render. Exact fitted mesh/UV/weights identity, not human anatomy or all-action acceptance.'),indent=2),encoding='utf-8')
print('## actual rejected raw fit RED, exact fitted-source reuse GREEN',flush=True)
