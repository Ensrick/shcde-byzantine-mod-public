from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/deeper_team_r36'
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',22)
def sheet(name,items,size):
 im=Image.new('RGB',(len(items)*size,size+42),(24,26,29));d=ImageDraw.Draw(im)
 for i,(label,p) in enumerate(items):
  src=Image.open(OUT/p).convert('RGBA');src.thumbnail((size,size),Image.Resampling.LANCZOS)
  d.text((i*size+10,8),label,fill='white',font=font);im.paste(src,(i*size+(size-src.width)//2,42+(size-src.height)//2),src)
 im.save(OUT/name)
sheet('comparison.png',[('Previous','before_red.png'),('Deeper team color','after_red.png')],650)
sheet('red_blue.png',[('Red team','after_red.png'),('Blue team','after_blue.png')],600)
sheet('detail_back.png',[('Rider and shield','after_red_detail.png'),('Cloak, tack and blanket','after_red_back.png')],560)
a=Image.open(OUT/'native_before.png').convert('RGBA');b=Image.open(OUT/'native_after.png').convert('RGBA')
boxes=[im.getbbox() for im in [a,b]];box=(min(x[0] for x in boxes),min(x[1] for x in boxes),max(x[2] for x in boxes),max(x[3] for x in boxes))
ims=[a.crop(box),b.crop(box)];w,h=ims[0].size
im=Image.new('RGB',(2*(w*4+30),h*5+100),(24,26,29));d=ImageDraw.Draw(im)
for i,(src,label) in enumerate(zip(ims,['Previous — 1x / 4x','Deeper — 1x / 4x'])):
 x=i*(w*4+30)+10;d.text((x,8),label,font=font,fill='white');im.paste(src,(x,42),src);big=src.resize((w*4,h*4),Image.Resampling.NEAREST);im.paste(big,(x,72+h),big)
im.save(OUT/'native_comparison.png');print('R36 contact sheets saved')
