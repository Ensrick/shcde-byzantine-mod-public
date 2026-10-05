from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import json,hashlib,zipfile
H=Path(__file__).resolve().parent;m=json.loads((H/'manifest.json').read_text());out=Path(m['review_directory']);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',24)
for view in ('mounted','detail','helmet'):
 ims=[Image.open(out/f'{f}_{view}.png').convert('RGB') for f in ('warm','blue_grey')];w,h=ims[0].size;board=Image.new('RGB',(w*2,h+48),'#25272d');draw=ImageDraw.Draw(board)
 for i,(label,im) in enumerate(zip(('Warm metal — silver trim','Blue-grey — silver trim'),ims)):board.paste(im,(i*w,48));draw.text((i*w+16,12),label,fill='white',font=font)
 board.save(out/f'silver_{view}_comparison.jpg',quality=95)
# Reuse the immutable gold review renders with identical camera/lighting.
goldout=Path(json.loads((H.parent/'design_r33/manifest.json').read_text())['review_directory']);w=h=900;board=Image.new('RGB',(w*2,(h+48)*2),'#25272d');draw=ImageDraw.Draw(board)
for row,finish in enumerate(('warm','blue_grey')):
 for col,(trim,root) in enumerate((('Gold',goldout),('Silver',out))):
  im=Image.open(root/f'{finish}_detail.png').convert('RGB');assert im.size==(w,h);x=col*w;y=row*(h+48);board.paste(im,(x,y+48));draw.text((x+16,y+12),f'{finish.replace("_"," ").title()} — {trim}',fill='white',font=font)
board.save(out/'gold_to_silver_comparison.jpg',quality=95)
archive=out.parent/'Mameluke_Warm_And_Blue_Grey_Silver_Trim_R34_2026-10-04.zip';assert not archive.exists()
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
 for v in m['variants']:z.write(v['candidate'],Path(v['candidate']).name)
 for p in H.iterdir():
  if p.is_file():z.write(p,'recipe/'+p.name)
 for p in out.iterdir():
  if p.is_file():z.write(p,'review/'+p.name)
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None
 for v in m['variants']:assert hashlib.sha256(z.read(Path(v['candidate']).name)).hexdigest()==v['candidate_sha256']
(H/'backup_receipt.json').write_text(json.dumps({'archive':str(archive),'archive_sha256':sha(archive),'zip_crc_and_embedded_scene_sha256_verified':True,'both_gold_R33_sources_preserved':True,'boards':{n:sha(out/n) for n in ('silver_mounted_comparison.jpg','silver_detail_comparison.jpg','silver_helmet_comparison.jpg','gold_to_silver_comparison.jpg')}},indent=2));print(archive)
