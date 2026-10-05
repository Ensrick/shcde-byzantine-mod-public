"""Label native previews and preserve all checked scenes in a private backup."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import json,hashlib,zipfile
H=Path(__file__).resolve().parent;m=json.loads((H/'manifest.json').read_text());out=Path(m['review_directory'])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',23)
names=[('warm','Warm metal'),('blue_grey','Blue-grey'),('ruddy','Dark ruddy red'),('brass','Muted brass'),('charcoal','Charcoal')]
board=Image.new('RGB',(2800,1376),'#25272d');draw=ImageDraw.Draw(board)
for row,trim in enumerate(('gold','silver')):
 for col,(finish,label) in enumerate(names):
  x=col*560;y=row*688
  board.paste(Image.open(out/f'{finish}_{trim}_kit.png').convert('RGB'),(x,y+48))
  draw.text((x+12,y+12),label+' / '+trim,fill='white',font=font)
dest=out/'all_trim_matched_kits.jpg';board.save(dest,quality=95)
details=Image.new('RGB',(1300,698),'#25272d');draw=ImageDraw.Draw(details)
for i,trim in enumerate(('gold','silver')):
 details.paste(Image.open(out/f'{trim}_hilt.png').convert('RGB'),(i*650,48));draw.text((i*650+16,12),trim.title()+' hilt / native blade and grip',fill='white',font=font)
detail_path=out/'gold_silver_hilts.jpg';details.save(detail_path,quality=95)
archive=out.parent/'Mameluke_Ten_Trim_Matched_Kits_R41_2026-10-05.zip';assert not archive.exists()
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
 for v in m['variants']:z.write(v['candidate'],Path(v['candidate']).name)
 for p in H.iterdir():
  if p.is_file():z.write(p,'recipe/'+p.name)
 for p in out.iterdir():
  if p.is_file():z.write(p,'review/'+p.name)
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None
 for v in m['variants']:assert hashlib.sha256(z.read(Path(v['candidate']).name)).hexdigest()==v['candidate_sha256']
(H/'backup_receipt.json').write_text(json.dumps({'archive':str(archive),'archive_sha256':sha(archive),'ten_embedded_scene_sha256_and_zip_crc_verified':True,'review_board':str(dest),'review_board_sha256':sha(dest),'hilt_board':str(detail_path),'hilt_board_sha256':sha(detail_path),'native_bow_not_embedded_requires_private_source':True,'previous_sources_preserved':True},indent=2)+'\n')
print(archive)
