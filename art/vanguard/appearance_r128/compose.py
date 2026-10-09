"""Compose all nine actual equipped/face renders; no model-image edits."""
from pathlib import Path
import argparse,json
from PIL import Image,ImageFont,ImageDraw
ap=argparse.ArgumentParser();ap.add_argument('input',type=Path);ap.add_argument('output',type=Path);a=ap.parse_args()
rows=json.loads((Path(__file__).resolve().parent.parent/'appearance_r127/artwork_manifest.json').read_text())
labels=['White chevrons','Gold chevrons','White diagonal stripes','Gold diagonal stripes','Four-B cross','Four-disc cross','Moon and star','Flower border','Gold Chi-Rho']
sheet=Image.new('RGB',(1350,1410),(56,53,46));d=ImageDraw.Draw(sheet);font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',21)
for i,(r,label) in enumerate(zip(rows,labels)):
 x=(i%3)*450;y=(i//3)*470;d.text((x+12,y+10),label,font=font,fill='white')
 for kind,left,width in [('body',x+5,250),('shield',x+272,167)]:
  im=Image.open(a.input/'review'/(r['key']+'_'+kind+'.png')).convert('RGBA');box=im.getchannel('A').getbbox();assert box
  im=im.crop(box);im.thumbnail((width,405));sheet.paste(im,(left+(width-im.width)//2,y+48+(405-im.height)//2),im)
a.output.parent.mkdir(parents=True,exist_ok=True);sheet.save(a.output)
