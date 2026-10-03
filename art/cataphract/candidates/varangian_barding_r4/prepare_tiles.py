"""Extract the same untouched lamellar region from all source PBR maps."""
from pathlib import Path
from PIL import Image
import json,hashlib
HERE=Path(__file__).resolve().parent;R=HERE.parents[3]
spec=json.loads((HERE/'contract.json').read_text());src=R/spec['texture_source'];out=HERE/'textures';out.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
report={'crop_pixels_top_left':spec['crop_pixels_top_left'],'sources':{},'tiles':{}}
for kind in ('albedo','metallic','roughness','normal'):
 p=src/('Torso_'+kind+('.png' if kind=='normal' else '.jpeg'));before=sha(p)
 im=Image.open(p);assert im.size==(4096,4096)
 tile=im.crop(tuple(spec['crop_pixels_top_left']));f=out/(kind+'.png');tile.save(f)
 assert before==sha(p)
 report['sources'][kind]={'path':str(p.relative_to(R)),'sha256':before,'pixels':im.size}
 report['tiles'][kind]={'path':str(f.relative_to(R)),'sha256':sha(f),'pixels':tile.size}
(HERE/'texture_receipt.json').write_text(json.dumps(report,indent=2))
print('Extracted correlated original maps',tile.size)
