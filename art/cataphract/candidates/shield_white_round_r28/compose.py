import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_white_round_r28';rec=json.loads((OUT/'media_receipt.json').read_text())
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',23);bold=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',29)
def sheet(mode,path,title,cell):
 views=[v for v in rec['views'] if v['view']==mode];w,h=cell;canvas=Image.new('RGB',(2*w+30,h+90),(37,40,46));draw=ImageDraw.Draw(canvas);draw.text((20,20),title,font=bold,fill=(236,234,229))
 for i,v in enumerate(views):
  p=R/v['path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==v['sha256'];im=Image.open(p).convert('RGBA');im.thumbnail((w-20,h-45),Image.Resampling.LANCZOS);canvas.paste(im,(15+i*w+(w-im.width)//2,80),im);draw.text((i*w+30,h+42),{'flower_border':'White floral motif and border','diamond_ring':'White diamond ring'}[v['pattern']],font=font,fill=(232,231,225))
 canvas.save(OUT/path)
sheet('detail','white_patterns.png','Cataphract — white motifs on team color',(500,570))
sheet('mounted','mounted.png','White floral and diamond shields — mounted',(430,530))
sheet('blue_shield','blue_team_proof.png','White patterns on blue team color',(420,460))
print('Created white detail, mounted and blue-team sheets.')
