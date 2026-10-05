"""Two labeled boards; no alteration of source render content."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import json,hashlib,zipfile
H=Path(__file__).resolve().parent;m=json.loads((H/'manifest.json').read_text());out=Path(m['review_directory'])/'all_sides';receipt=json.loads((out/'receipt.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();assert receipt['scene_sha256']==m['candidate_sha256'];font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',24)
for name,files in [('four_sides',[('Front','front'),('Right — sword side','right'),('Back','back'),('Left — shield side','left')]),('four_quarters',[('Front-right','front_right'),('Back-right','back_right'),('Back-left','back_left'),('Front-left','front_left')])]:
 ims=[Image.open(out/(f+'.png')).convert('RGB') for _,f in files];w,h=ims[0].size;board=Image.new('RGB',(w*2,(h+48)*2),'#25272d');draw=ImageDraw.Draw(board)
 for i,((label,_),im) in enumerate(zip(files,ims)):
  x=(i%2)*w;y=(i//2)*(h+48);board.paste(im,(x,y+48));draw.text((x+16,y+12),label,fill='white',font=font)
 board.save(out/(name+'.jpg'),quality=95)
archive=out.parent/'Mameluke_R31_All_Sides_Previews_2026-10-04.zip';assert not archive.exists()
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for p in out.iterdir():
  if p.is_file():z.write(p,p.name)
with zipfile.ZipFile(archive) as z:assert z.testzip() is None
(H/'all_sides_receipt.json').write_text(json.dumps({'scene_sha256':m['candidate_sha256'],'review_directory':str(out),'render_receipt':receipt,'boards':{n:sha(out/n) for n in ('four_sides.jpg','four_quarters.jpg')},'archive':str(archive),'archive_sha256':sha(archive),'zip_crc_verified':True,'model_changed':False},indent=2));print(archive)
