"""Full temporal contact sheets from decoded review movies, never skipped phases."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import imageio_ffmpeg,sys
H=Path(__file__).resolve().parent;W=H/'_work/audit';font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',13)
gait=sys.argv[-1]
for finish,views in [('steel',['quarter','side','rear']),('gold',['quarter'])]:
 for view in views:
  key=gait+'_'+finish+'_'+view;r=imageio_ffmpeg.read_frames(str(H/(key+'.mp4')),pix_fmt='rgb24');meta=next(r);frames=[Image.frombytes('RGB',(480,480),b) for b in r];assert len(frames)==64
  sheet=Image.new('RGB',(1280,8*182),(44,46,50));d=ImageDraw.Draw(sheet)
  for i,im in enumerate(frames):
   x=i%8*160;y=i//8*182;sheet.paste(im.resize((160,160),Image.Resampling.LANCZOS),(x,y+22));d.text((x+3,y+3),key+' '+str(i*2),font=font,fill='white')
  sheet.save(W/(key+'_all.jpg'),quality=95)
print('Full decoded temporal sheets',gait)
