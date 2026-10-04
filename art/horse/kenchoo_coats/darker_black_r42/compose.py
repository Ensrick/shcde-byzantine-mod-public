import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=HERE/'review'
rec=json.loads((HERE/'receipt.json').read_text());font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',24)
w,h=450,490;image=Image.new('RGB',(2*w,2*h),(24,26,29));d=ImageDraw.Draw(image)
for row,actor in enumerate(rec['actors']):
    for col,state in enumerate(['before','after']):
        view=actor['files'][state];p=R/view['path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==view['sha256']
        tile=Image.open(p).convert('RGBA');tile.thumbnail((w-12,h-36),Image.Resampling.LANCZOS)
        x,y=col*w,row*h;image.paste(tile,(x+(w-tile.width)//2,y+(h-36-tile.height)//2),tile)
        d.text((x+10,y+h-31),actor['actor'].replace('_',' ')+' — '+state,font=font,fill='white')
image.save(OUT/'before_after.jpg',quality=96,subsampling=0)
print('Two-rider darker black comparison assembled')
