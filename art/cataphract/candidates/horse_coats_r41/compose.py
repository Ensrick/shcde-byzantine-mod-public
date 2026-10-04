import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/horse_coats_r41'
rec=json.loads((OUT/'manifest.json').read_text());font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',25)
names={'Bay':'Bay','Black':'Black','IronGrey':'Iron grey','Chestnut':'Chestnut','Palomino':'Palomino','White':'White'}
for role in ['quarter','side']:
    w,h=380,430;im=Image.new('RGB',(3*w,2*h),(24,26,29));draw=ImageDraw.Draw(im)
    for i,v in enumerate(rec['variants']):
        p=R/v['views'][role]['path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==v['views'][role]['sha256']
        tile=Image.open(p).convert('RGBA');tile.thumbnail((w-8,h-39),Image.Resampling.LANCZOS)
        x,y=(i%3)*w,(i//3)*h;im.paste(tile,(x+(w-tile.width)//2,y+(h-39-tile.height)//2),tile)
        draw.text((x+10,y+h-34),names[v['coat']],font=font,fill='white')
    im.save(OUT/('six_coats_'+role+'.jpg'),quality=96,subsampling=0)
print('Cataphract six-coat quarter/side sheets assembled')
