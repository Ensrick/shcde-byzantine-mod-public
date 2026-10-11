import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/left_fist_restore_r2'
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
m=json.loads((O/'manifest.json').read_text());r=json.loads((O/'render_receipt.json').read_text());images=[x for x in r if x['view'].startswith('fist_')];assert len(images)==2;panel=Image.new('RGB',(1536,768),(78,82,84));draw=ImageDraw.Draw(panel);font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',25)
for i,x in enumerate(images):
 p=R/x['file'];assert sha(p)==x['sha256'] and x['candidate_sha256']==m['candidate_sha256'];im=Image.open(p).convert('RGBA');assert im.size==(768,720);panel.paste(im,(i*768,48),im);draw.text((i*768+18,9),'Restored original fist — '+('back of hand' if i==0 else 'fingers and thumb'),fill=(245,245,245),font=font)
out=O/'restored_fist_two_angles.jpg';assert not out.exists();panel.save(out,quality=95)
(H/'MEDIA_RECEIPT.json').write_text(json.dumps({'candidate_sha256':m['candidate_sha256'],'inputs':images,'panel':out.relative_to(R).as_posix(),'panel_sha256':sha(out),'processing':'Native alpha composited over charcoal at original resolution, labels only; no model/pixel warping/filtering. Equipment hidden in these fist diagnostics only; equipped renders separate.'},indent=2)+'\n',encoding='utf-8')
print('NORMAL_FIST_PANEL_PACKAGED')
