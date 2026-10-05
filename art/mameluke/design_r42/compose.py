"""Arrange native lance and sheath previews; verify private scene backup."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib,zipfile
H=Path(__file__).resolve().parent;m=json.loads((H/'manifest.json').read_text());out=Path(m['review_directory'])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',24)
board=Image.new('RGB',(1700,1048),'#25272d');d=ImageDraw.Draw(board)
for i,(name,label) in enumerate([('gold_mounted','Lance / gold trim / sabre sheathed'),('gold_weapon_side','Weapon side: original grip')]):
 board.paste(Image.open(out/f'{name}.png').convert('RGB'),(i*850,48));d.text((i*850+12,12),label,font=font,fill='white')
dest=out/'lance_and_sheathed_sabre.jpg';board.save(dest,quality=95)
details=Image.new('RGB',(1850,798),'#25272d');d=ImageDraw.Draw(details)
details.paste(Image.open(out/'gold_stowed_hilt.png').convert('RGB'),(0,48));d.text((12,12),'Sheathed hilt behind shield',font=font,fill='white')
details.paste(Image.open(out/'gold_sheathed_detail.png').convert('RGB'),(650,48));d.text((662,12),'Matching scabbard / suspension',font=font,fill='white')
details.paste(Image.open(out/'gold_lance_head.png').convert('RGB'),(1350,48));d.text((1362,12),'Fluted socket / steel point',font=font,fill='white')
detail_path=out/'lance_sheath_details.jpg';details.save(detail_path,quality=95)
archive=out.parent/'Mameluke_Lance_Sheathed_Sabre_R42_2026-10-05.zip';assert not archive.exists()
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
 for v in m['variants']:z.write(v['candidate'],Path(v['candidate']).name)
 for p in H.iterdir():
  if p.is_file():z.write(p,'recipe/'+p.name)
 for p in out.iterdir():
  if p.is_file():z.write(p,'review/'+p.name)
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None
 for v in m['variants']:assert hashlib.sha256(z.read(Path(v['candidate']).name)).hexdigest()==v['candidate_sha256']
(H/'backup_receipt.json').write_text(json.dumps({'archive':str(archive),'archive_sha256':sha(archive),'zip_crc_and_two_scene_sha256_verified':True,'board':str(dest),'board_sha256':sha(dest),'details':str(detail_path),'details_sha256':sha(detail_path),'previous_sources_preserved':True},indent=2)+'\n')
print(archive)
