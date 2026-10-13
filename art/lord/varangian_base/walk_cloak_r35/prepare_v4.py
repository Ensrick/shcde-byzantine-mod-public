"""Freeze the measured rearward input trial and its direct runtime dependencies."""
from pathlib import Path
import hashlib,json,ast
OWN=Path(__file__).resolve().parent
REPO=OWN.parents[3]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
helper=(OWN/'fit_input.py').read_text()
old='    radial=original.copy();radial[:,0]-=.02;radial[:,1]-=.09;radial[:,2]=0\n    radial/=np.maximum(np.linalg.norm(radial,axis=1)[:,None],1e-12)'
assert old in helper
helper=helper.replace(old,'    direction=np.tile((0.,1.,0.),(len(original),1))')
helper=helper.replace('depth[:,None]*radial','depth[:,None]*direction')
helper=helper.replace("'maximum_input_displacement_m':", "'input_offset_direction':[0,1,0],'maximum_input_displacement_m':")
helper=helper.replace("<=.105,", "<=.105+1e-12,").replace("<=.105,'", "<=.105+1e-12,'")
path=OWN/'fit_input_v4.py';assert not path.exists();path.write_text(helper)
recipe=(OWN/'build_cloth_v3.py').read_text().replace('from fit_input import fit','from fit_input_v4 import fit').replace("OWN/'build_cloth_v3.py'", "OWN/'build_cloth_v4.py'")
needle="source=Path(bpy.data.filepath);assert sha(source)=="
assert needle in recipe
recipe=recipe.replace(needle,"deps=json.loads((OWN/'NATIVE_DEPENDENCIES_V4.json').read_text())\nfor item in deps['files']:assert sha(item['path'])==item['sha256'],('Runtime dependency changed',item['path'])\n"+needle)
path=OWN/'build_cloth_v4.py';assert not path.exists();path.write_text(recipe)
paths=[OWN/'fit_input_v4.py',OWN/'material_review/inspect_cloth_shader.py',REPO/'art/tools/gear_kit.py',REPO/'art/reference_workflow/checks/compare_preservation.py']
for p in paths:ast.parse(p.read_text(encoding='utf-8-sig'))
ast.parse(recipe)
(OWN/'NATIVE_DEPENDENCIES_V4.json').write_text(json.dumps({'scope':'Direct imported recipe dependencies frozen before native dispatch','files':[{'path':str(p),'sha256':sha(p)} for p in paths]},indent=2)+'\n')
print('Frozen rearward-only input trial; no native scene modified')
