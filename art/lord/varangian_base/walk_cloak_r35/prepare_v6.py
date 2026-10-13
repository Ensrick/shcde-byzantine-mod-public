from pathlib import Path
import hashlib,json,ast
OWN=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
recipe=(OWN/'build_cloth_v4.py').read_text().replace('fit_input_v4','fit_input_v6').replace('NATIVE_DEPENDENCIES_V4','NATIVE_DEPENDENCIES_V6').replace('build_cloth_v4','build_cloth_v6')
path=OWN/'build_cloth_v6.py';assert not path.exists();path.write_text(recipe)
deps=json.loads((OWN/'NATIVE_DEPENDENCIES_V4.json').read_text())
deps['files'][0]['path']=str(OWN/'fit_input_v6.py')
for item in deps['files']:
    p=Path(item['path']);ast.parse(p.read_text(encoding='utf-8-sig'));item['sha256']=sha(p)
ast.parse(recipe)
(OWN/'NATIVE_DEPENDENCIES_V6.json').write_text(json.dumps(deps,indent=2)+'\n')
print('Frozen measured posterior envelope recipe')
