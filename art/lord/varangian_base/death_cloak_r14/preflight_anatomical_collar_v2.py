"""Exclude the tested cloth itself from unchanged-body clearance diagnostics."""
from pathlib import Path
import hashlib
base=Path(__file__).with_name('preflight_anatomical_collar.py')
assert hashlib.sha256(base.read_bytes()).hexdigest()=='90663d567829ecef245b01e144fe1834fe40427356fe35fc8b6d3c65167bd3e3'
code=base.read_text()
old="body=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and o.name!='Lord_R11_Continuous_Cloak']"
assert code.count(old)==1
code=code.replace(old,old[:-1]+" and o!=cloth]\nassert cloth not in body and all('Cloth' not in o.name and 'Cloak' not in o.name and 'cloak' not in o.name for o in body)\nprint('## Original body collider count',len(body),flush=True)")
assert code.count('anatomical_collar_preflight.json')==1
code=code.replace('anatomical_collar_preflight.json','anatomical_collar_preflight_v2.json')
exec(compile(code,str(base),'exec'),globals())
