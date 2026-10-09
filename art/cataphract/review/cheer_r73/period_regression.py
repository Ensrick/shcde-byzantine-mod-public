"""Actual production helper: demonstrate old clock failure and corrected closure."""
from pathlib import Path
import ast,json,numpy as np,hashlib
H=Path(__file__).resolve().parent;R=H.parents[3]
source=R/'art/cataphract/review/mace_swing_r55/melee.py'
node=next(n for n in ast.parse(source.read_text(encoding='utf-8')).body if isinstance(n,ast.FunctionDef) and n.name=='catmull')
code=compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),str(source),'exec')
keys=json.loads((H/'keys.json').read_text(encoding='utf-8'))['keys'];data=[(r['frame'],r['controls']) for r in keys[:-1]]
rows=[]
for period in [72,180]:
 ns={'np':np,'FRAMES':period};exec(code,ns);actual=ns['catmull']
 closure=float(np.max(np.abs(actual(data,180)-actual(data,0))))
 keyerror=max(float(np.max(np.abs(actual(data,r['frame'])-r['controls']))) for r in keys)
 rows.append({'helper_global_period':period,'endpoint_control_error_deg':closure,'source_key_max_error_deg':keyerror,'verdict':'RED' if closure>1e-6 or keyerror>1e-6 else 'GREEN'})
assert rows[0]['verdict']=='RED' and rows[1]['verdict']=='GREEN',rows
result={'production_helper_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'scope':'Actual extracted production interpolation function with failed/correct global period; not Blender mesh or appearance validation.','rows':rows}
(H/'period_regression.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(json.dumps(result,indent=2))
