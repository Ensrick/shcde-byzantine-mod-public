"""Test the measured outer-arm exit before any native Cloth step."""
from pathlib import Path
import hashlib,json,ast
OWN=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
helper=(OWN/'fit_input_v4.py').read_text().replace('    direction=np.tile((0.,1.,0.),(len(original),1))','    direction=np.tile((0.,np.sqrt(.75),0.),(len(original),1));direction[:,0]=np.where(original[:,0]<0,-.5,.5)')
helper=helper.replace("'input_offset_direction':[0,1,0]", "'input_offset_direction':'outward X .5, rearward Y sqrt(.75)'")
helper=helper.replace("        assert depth.max()<=.105+1e-12,", "        if depth.max()>.105+1e-12:\n            np.savez_compressed(out/'FAILED_INPUT.npz',before=original,after=v,triangles=triangles,pins=pins,depth=depth-.003*np.isin(np.arange(len(v)),list(changed)))\n            (out/'FAILED_INPUT.json').write_text(json.dumps({'iteration':iteration,'remaining':counts,'direction':'rearward/outward','limit_m':.105},indent=2))\n        assert depth.max()<=.105+1e-12,")
path=OWN/'fit_input_v5.py';assert not path.exists();path.write_text(helper)
recipe=(OWN/'build_cloth_v4.py').read_text().replace('fit_input_v4','fit_input_v5').replace('NATIVE_DEPENDENCIES_V4','NATIVE_DEPENDENCIES_V5').replace('build_cloth_v4','build_cloth_v5')
path=OWN/'build_cloth_v5.py';assert not path.exists();path.write_text(recipe)
deps=json.loads((OWN/'NATIVE_DEPENDENCIES_V4.json').read_text())
deps['files'][0]['path']=str(OWN/'fit_input_v5.py')
for item in deps['files']:item['sha256']=sha(Path(item['path']))
for text in (helper,recipe):ast.parse(text)
(OWN/'NATIVE_DEPENDENCIES_V5.json').write_text(json.dumps(deps,indent=2)+'\n')
print('Frozen outward/rearward input trial')
