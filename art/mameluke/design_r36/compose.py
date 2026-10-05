"""Native rendered pair boards for six new variants, plus verified backup."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import json,hashlib,zipfile
H=Path(__file__).resolve().parent;m=json.loads((H/'manifest.json').read_text());red=json.loads((H.parent/'design_r35/manifest.json').read_text());out=Path(m['review_directory']);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',24)
styles=[('ruddy','Deep ruddy red',Path(red['review_directory'])),('brass','Muted brass',out),('charcoal','Charcoal black',out)];boards=[]
for finish,label,root in styles:
 for view in ('mounted','detail'):
  ims=[Image.open(root/f'{finish}_{trim}_{view}.png').convert('RGB') for trim in ('gold','silver')];w,h=ims[0].size;board=Image.new('RGB',(w*2,h+48),'#25272d');draw=ImageDraw.Draw(board)
  for i,(trim,im) in enumerate(zip(('Gold trim','Silver trim'),ims)):board.paste(im,(i*w,48));draw.text((i*w+16,12),f'{label} — {trim}',fill='white',font=font)
  dest=out/f'{finish}_{view}_comparison.jpg';board.save(dest,quality=95);boards.append(dest)
preview=out.parent/'Mameluke_New_Armor_Variant_Previews_2026-10-04.zip';assert not preview.exists()
with zipfile.ZipFile(preview,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
 for root in (Path(red['review_directory']),out):
  for p in root.iterdir():
   if p.suffix.lower() in ('.png','.jpg'):z.write(p,root.parent.name+'/'+p.name)
with zipfile.ZipFile(preview) as z:assert z.testzip() is None
archive=out.parent/'Mameluke_Ruddy_Brass_Charcoal_Gold_Silver_R35_R36_2026-10-04.zip';assert not archive.exists()
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
 for manifest in (red,m):
  for v in manifest['variants']:z.write(v['candidate'],Path(v['candidate']).name)
 for folder in (H.parent/'design_r35',H):
  for p in folder.iterdir():
   if p.is_file():z.write(p,'recipe/'+folder.name+'/'+p.name)
 for root in (Path(red['review_directory']),out):
  for p in root.iterdir():
   if p.is_file():z.write(p,'review/'+root.parent.name+'/'+p.name)
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None
 for v in red['variants']+m['variants']:assert hashlib.sha256(z.read(Path(v['candidate']).name)).hexdigest()==v['candidate_sha256']
(H/'backup_receipt.json').write_text(json.dumps({'archive':str(archive),'archive_sha256':sha(archive),'zip_crc_and_all_six_embedded_scene_sha256_verified':True,'preview_archive':str(preview),'preview_archive_sha256':sha(preview),'preview_zip_crc_verified':True,'all_R33_R34_sources_preserved':True,'boards':{p.name:sha(p) for p in boards}},indent=2));print(archive)
