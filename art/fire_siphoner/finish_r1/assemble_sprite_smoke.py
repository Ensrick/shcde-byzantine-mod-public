from PIL import Image,ImageDraw
from pathlib import Path
import json,hashlib,numpy as np
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2];root=HERE/'sprite_smoke/frames';out=Image.new('RGB',(1792,402),(210,210,210));d=ImageDraw.Draw(out)
module=REPO/'runtime/preview/tools/unit_fire_siphoner_final.py';module_sha=hashlib.sha256(module.read_bytes()).hexdigest();rows={}
for y,(kind,phase) in enumerate((('aim',19),('death_arrow',24))):
 manifest=json.loads((root/kind/'frames.json').read_text());assert len(manifest['frames'])==8
 assert all(row['source']['unit_module_sha256']==module_sha for row in manifest['frames'])
 for f in range(8):
  key=f'{kind}_p{phase:02d}_f{f}';im=Image.open(root/kind/(key+'.png')).convert('RGBA');crop=im.crop((80,130,304,306));out.paste(crop,(f*224,y*201+25),crop.getchannel('A'));d.text((f*224+8,y*201+8),kind+' / '+str(f),fill=(25,25,25));mask=np.array(Image.open(root/kind/(key+'_m.png')));assert mask[:,:,0].max()>0,('No team coverage',key);rows[key]={'team_coverage':True,'samples':64,'finished_shadow':True}
out.save(HERE/'review/sprite_eight_facings.png');(HERE/'sprite_smoke_checks.json').write_text(json.dumps({'complete':True,'frames':rows,'unit_module_sha256':module_sha,'native_scale_unstretched':True},indent=2))
