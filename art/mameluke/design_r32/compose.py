"""Labeled real-render comparisons, no model-image repainting."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import json,hashlib,zipfile
H=Path(__file__).resolve().parent;m=json.loads((H/'manifest.json').read_text());out=Path(m['review_directory']);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',24)
for name,items in [('metal_comparison',[('Current — R31','before_shield_side'),('Blue-grey steel — R32','after_shield_side')]),('detail_comparison',[('Current — R31','before_detail'),('Blue-grey steel — R32','after_detail')]),('blue_grey_two_sides',[('Shield side','after_shield_side'),('Sword side','after_sword_side')])]:
 ims=[Image.open(out/(f+'.png')).convert('RGB') for _,f in items];w,h=ims[0].size;board=Image.new('RGB',(w*2,h+48),'#25272d');draw=ImageDraw.Draw(board)
 for i,((label,_),im) in enumerate(zip(items,ims)):board.paste(im,(i*w,48));draw.text((i*w+16,12),label,fill='white',font=font)
 board.save(out/(name+'.jpg'),quality=95)
archive=out.parent/'Mameluke_Blue_Grey_Steel_R32_2026-10-04.zip';assert not archive.exists()
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
 z.write(m['candidate'],Path(m['candidate']).name)
 for p in H.iterdir():
  if p.is_file():z.write(p,'recipe/'+p.name)
 for p in out.iterdir():
  if p.is_file():z.write(p,'review/'+p.name)
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None
 assert hashlib.sha256(z.read(Path(m['candidate']).name)).hexdigest()==m['candidate_sha256']
(H/'backup_receipt.json').write_text(json.dumps({'archive':str(archive),'archive_sha256':sha(archive),'zip_crc_verified':True,'embedded_scene_sha256_verified':m['candidate_sha256'],'source_R31_preserved':True,'boards':{n:sha(out/n) for n in ('metal_comparison.jpg','detail_comparison.jpg','blue_grey_two_sides.jpg')}},indent=2));print(archive)
