"""Decode every review frame for contact-sheet inspection and codec integrity."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import subprocess,json,hashlib,numpy as np
import imageio_ffmpeg
H=Path(__file__).resolve().parent;W=H/'_work';D=W/'audit';D.mkdir(exist_ok=True)
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',13)
rows=[]
for name in ['quarter','right','rear_quarter']:
 path=H/(name+'.mp4');native=sorted((W/'renders'/name).glob('p*.png'))
 reader=imageio_ffmpeg.read_frames(str(path),pix_fmt='rgb24');meta=next(reader)
 decoded=[Image.frombytes('RGB',(480,480),v) for v in reader]
 assert len(decoded)==len(native),(name,len(decoded),len(native))
 errors=[]
 for index,(im,source) in enumerate(zip(decoded,native)):
  # Match compose's deliberate background/title before codec comparison.
  expected=Image.open(source).convert('RGBA');bg=Image.new('RGBA',expected.size,(44,46,50,255));bg.alpha_composite(expected);expected=bg.convert('RGB')
  titlefont=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',15);ImageDraw.Draw(expected).text((12,12),'Cataphract / mounted cheer / '+name,font=titlefont,fill='white')
  mse=float(((np.array(im,dtype=float)-np.array(expected,dtype=float))**2).mean());errors.append(float(10*np.log10(255**2/max(mse,1e-12))))
 for start in range(0,len(decoded),24):
  sheet=Image.new('RGB',(6*200,4*224),(44,46,50));draw=ImageDraw.Draw(sheet)
  for j,im in enumerate(decoded[start:start+24]):
   x=(j%6)*200;y=(j//6)*224;sheet.paste(im.resize((200,200),Image.Resampling.LANCZOS),(x,y+24));draw.text((x+4,y+4),name+' / '+native[start+j].stem[1:],font=font,fill='white')
  sheet.save(D/(name+f'_{start//24:02d}.jpg'),quality=94)
 end_delta=np.abs(np.array(Image.open(native[0]),dtype=int)-np.array(Image.open(native[-1]),dtype=int))
 rows.append({'view':name,'decoded_frames':len(decoded),'decoded_fps':meta['fps'],'minimum_psnr_db':min(errors),'mean_psnr_db':float(np.mean(errors)),'native_start_end_pixel_max_difference':int(end_delta.max()),'native_start_end_pixel_mean_difference':float(end_delta.mean()),'video_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'scope':'Codec integrity and rendered endpoint comparison only; decoded sheets require visual inspection.'})
(H/'video_decode_check.json').write_text(json.dumps({'rows':rows},indent=2)+'\n',encoding='utf-8')
print(json.dumps(rows,indent=2))
