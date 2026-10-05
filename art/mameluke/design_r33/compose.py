from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import json,hashlib,zipfile
H=Path(__file__).resolve().parent;m=json.loads((H/'manifest.json').read_text());out=Path(m['review_directory']);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',24)
for view in ('mounted','detail','helmet'):
 ims=[Image.open(out/f'{f}_{view}.png').convert('RGB') for f in ('warm','blue_grey')];w,h=ims[0].size;board=Image.new('RGB',(w*2,h+48),'#25272d');draw=ImageDraw.Draw(board)
 for i,(label,im) in enumerate(zip(('Warm metal — alternating crown','Blue-grey — alternating crown'),ims)):board.paste(im,(i*w,48));draw.text((i*w+16,12),label,fill='white',font=font)
 board.save(out/f'{view}_comparison.jpg',quality=95)
archive=out.parent/'Mameluke_Two_Finishes_Alternating_Helmet_Gold_Eagles_R33_2026-10-04.zip';assert not archive.exists()
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
 for v in m['variants']:z.write(v['candidate'],Path(v['candidate']).name)
 for p in H.iterdir():
  if p.is_file():z.write(p,'recipe/'+p.name)
 for p in out.iterdir():
  if p.is_file():z.write(p,'review/'+p.name)
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None
 for v in m['variants']:assert hashlib.sha256(z.read(Path(v['candidate']).name)).hexdigest()==v['candidate_sha256']
(H/'backup_receipt.json').write_text(json.dumps({'archive':str(archive),'archive_sha256':sha(archive),'zip_crc_and_embedded_scene_sha256_verified':True,'sources_R31_R32_preserved':True,'boards':{n:sha(out/n) for n in ('mounted_comparison.jpg','detail_comparison.jpg','helmet_comparison.jpg')}},indent=2));print(archive)
