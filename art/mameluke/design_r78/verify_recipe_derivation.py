"""Check bootstrap derivation against the final recipes without file writes."""
from pathlib import Path
import ast,json,hashlib
H=Path(__file__).resolve().parent;rows=[]
for node in ast.parse((H/'setup.py').read_text(encoding='utf-8')).body:
 if not isinstance(node,ast.Expr) or not isinstance(node.value,ast.Call) or not isinstance(node.value.func,ast.Name) or node.value.func.id!='derive':continue
 name,replacements=[ast.literal_eval(arg) for arg in node.value.args]
 text=(H.parent/'design_r77'/name).read_text(encoding='utf-8')
 for old,new in replacements:assert old in text,(name,'missing source marker',old);text=text.replace(old,new)
 actual=(H/name).read_text(encoding='utf-8');assert text==actual,(name,'bootstrap differs from current recipe')
 rows.append({'recipe':name,'sha256':hashlib.sha256((H/name).read_bytes()).hexdigest(),'matches_bootstrap_without_writing':True})
assert len(rows)==6
(H/'recipe_derivation_receipt.json').write_text(json.dumps({'verified':rows,'scope':'Six actual final recipes versus frozen bootstrap transformation; no Blender job, native save or original scene mutation.'},indent=2),encoding='utf-8')
print('All six current native/render recipes reproduce from the corrected bootstrap.')
