"""Catch the observed module-alias overwrite before another native job."""
from pathlib import Path
import ast,json,hashlib
H=Path(__file__).resolve().parent
scripts=['core.py','capture.py','build.py','articulate_cuff.py','finish_motion.py','forearm_skin.py','preview.py']
def overwritten(text):
    return [n.lineno for n in ast.walk(ast.parse(text)) if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Store) and n.id=='old']
assert overwritten('old = object()')==[1], 'Known failed alias fixture must be rejected.'
rows=[]
for name in scripts:
    p=H/name;bad=overwritten(p.read_text(encoding='utf-8'));assert not bad,(name,bad)
    rows.append({'path':name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'overwrites_of_contact_module_alias':bad})
(H/'recipe_alias_check.json').write_text(json.dumps({'known_bad_alias_fixture':'RED caught','production_recipes':rows,'scope':'Static regression for observed NumPy matrix shadowing old.cuff_contacts. Does not certify a model or native action.'},indent=2)+'\n',encoding='utf-8')
print('Known matrix-alias failure caught; seven canonical recipe modules pass.')
