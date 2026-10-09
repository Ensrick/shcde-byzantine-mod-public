"""Preview native tint equation on genuine Blender neutral/mask output, no hand masks."""
import argparse,json,hashlib
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
H=Path(__file__).resolve().parent
ap=argparse.ArgumentParser();ap.add_argument('input',type=Path);a=ap.parse_args()
palette={'Red':(.800,.109,.219),'Blue':(.058,.572,.831),'Yellow':(1,.823,.137),'Green':(.301,.831,.129)}
def shader(c,m,rgb):
 c=np.asarray(c,dtype=np.float64);mask=np.asarray(m,dtype=np.float64)[:,:,0:1]/255
 result=c.copy();result[:,:,:3]=np.rint(c[:,:,:3]*((1-mask)+mask*np.array(rgb)))
 return Image.fromarray(result.astype(np.uint8),'RGBA')
out=H/'review';out.mkdir(parents=True,exist_ok=True)
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',23);small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
sheet=Image.new('RGB',(1480,1020),(56,53,46));d=ImageDraw.Draw(sheet)
d.text((20,12),'Vanguard — current team brightness, native tint formula',font=font,fill='white')
d.text((20,45),'Same neutral material, light, pose and 3D mask in every color. No darkening applied.',font=small,fill=(220,215,203))
metrics=[]
for i,(name,rgb) in enumerate(palette.items()):
 x=i*370;d.text((x+20,88),name,font=font,fill='white')
 for kind in ['close','native']:
  neutral=Image.open(a.input/(kind+'_neutral.png')).convert('RGBA');mask=Image.open(a.input/(kind+'_mask.png')).convert('RGBA');im=shader(neutral,mask,rgb)
  im.save(out/(name.lower()+'_'+kind+'.png'));box=im.getchannel('A').getbbox();assert box
  crop=im.crop(box)
  if kind=='close':
   crop.thumbnail((350,620));sheet.paste(crop,(x+(370-crop.width)//2,120+(620-crop.height)//2),crop)
  else:
   # Native pixels are never resampled except exact nearest 2x display.
   sheet.paste(crop,(x+24,790),crop);double=crop.resize((crop.width*2,crop.height*2),Image.Resampling.NEAREST)
   sheet.paste(double,(x+140,765),double)
   d.text((x+20,742),'Sprite-camera pixels: 1× / 2×',font=small,fill='white')
   arr=np.array(im);m=np.array(mask)[:,:,0];chosen=(m>=128)&(arr[:,:,3]>=220)
   luma=arr[:,:,:3]@np.array([.2126,.7152,.0722])
   metrics.append({'team':name,'team_pixels':int(chosen.sum()),'median_luma':float(np.median(luma[chosen])),'p95_luma':float(np.quantile(luma[chosen],.95))})
sheet.save(out/'team_colors.png')
receipt=json.loads((a.input/'receipt.json').read_text());receipt.update(palette=palette,palette_source='art/hoplite/sprites/candidates/archer_colour/make_comparison.py: PALETTE (extracted game colors)',formula='mainRGB*((1-maskR)+maskR*paletteRGB), sRGB output-domain; same local game shader equation as archer comparison',metrics=metrics,review_sheet_sha256=hashlib.sha256((out/'team_colors.png').read_bytes()).hexdigest(),limits='Preview of current source materials and actual exported 3D masks, not an installed atlas or in-game acceptance. Fixed rest/frame and four palette entries only. No complete animation export.')
(H/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('R133 four palettes, neutral brightness unchanged')
