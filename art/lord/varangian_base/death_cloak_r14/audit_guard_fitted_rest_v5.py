"""Independent reopened fitted2mm starting shell, including thicker helmet."""
from pathlib import Path
base=Path(__file__).with_name('audit_fitted_rest_v3.py')
code=base.read_text()
old="if body.type!='MESH' or body.hide_render or body==ob:continue"
assert code.count(old)==1
code=code.replace(old,"if body.type!='MESH' or (body.hide_render and body.name!='R14 thin helmet guard') or body==ob:continue")
code=code.replace('versus all displayed body/gear','versus all displayed body/gear and retained thicker helmet proxy')
exec(compile(code,str(base),'exec'),globals())
