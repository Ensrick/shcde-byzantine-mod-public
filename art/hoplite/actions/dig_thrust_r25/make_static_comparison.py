"""Compare native production renders of the protected ready pose and thrust target."""
import argparse, json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--baseline',type=Path,required=True)
p.add_argument('--target',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args()
views=['right','front34']; width=480; label=34
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',19)
sheet=Image.new('RGB',(width*2,(width+label)*2),(219,217,209))
d=ImageDraw.Draw(sheet)
for row,(folder,title) in enumerate([(a.baseline,'Protected ready pose'),(a.target,'Downward thrust target')]):
    m=json.loads((folder/'render_manifest.json').read_text())
    record=m['records'][0]
    for col,view in enumerate(views):
        with Image.open(folder/record['views'][view]['image']) as im:
            sheet.paste(im.convert('RGB').resize((width,width)),(col*width,row*(width+label)+label))
        d.text((col*width+8,row*(width+label)+7),title+' | '+view,font=font,fill=(24,24,24))
a.out.parent.mkdir(parents=True,exist_ok=True)
sheet.save(a.out)
print(a.out.resolve())
