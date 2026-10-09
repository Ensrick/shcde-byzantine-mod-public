"""Decode every full review movie for actual frame and codec inspection."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib,numpy as np,imageio_ffmpeg,argparse

H=Path(__file__).resolve().parent;W=H/'_work';D=W/'audit';D.mkdir(exist_ok=True)
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',13);rows=[]
VIEWS=['round_ordinary_game','kite_arrow_game','kite_arrow_right'];parser=argparse.ArgumentParser();parser.add_argument('--view',choices=VIEWS);args=parser.parse_args()
for name in ([args.view] if args.view else VIEWS):
 reader=imageio_ffmpeg.read_frames(str(H/(name+'.mp4')),pix_fmt='rgb24');meta=next(reader);decoded=[Image.frombytes('RGB',(480,480),v) for v in reader];native=sorted((W/'renders'/name).glob('p*.png'));assert len(decoded)==len(native)==97
 errors=[]
 for im,path in zip(decoded,native):
  expected=Image.open(path).convert('RGBA');bg=Image.new('RGBA',expected.size,(44,46,50,255));bg.alpha_composite(expected);expected=bg.convert('RGB');ImageDraw.Draw(expected).text((12,12),'Mace death / '+name.replace('_',' '),font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',15),fill='white');mse=float(((np.array(im,dtype=float)-np.array(expected,dtype=float))**2).mean());errors.append(float(10*np.log10(255**2/max(mse,1e-12))))
 for start in range(0,97,25):
  sheet=Image.new('RGB',(5*240,5*266),(44,46,50));draw=ImageDraw.Draw(sheet)
  for j,im in enumerate(decoded[start:start+25]):
   x=j%5*240;y=j//5*266;sheet.paste(im.resize((240,240),Image.Resampling.LANCZOS),(x,y+26));draw.text((x+4,y+3),name+' / '+native[start+j].stem[1:],font=font,fill='white')
  sheet.save(D/f'{name}_{start//25:02d}.jpg',quality=94)
 rows.append({'view':name,'decoded_frames':97,'decoded_fps':meta['fps'],'minimum_psnr_db':min(errors),'mean_psnr_db':float(np.mean(errors)),'video_sha256':hashlib.sha256((H/(name+'.mp4')).read_bytes()).hexdigest(),'scope':'Codec integrity only; every decoded sheet needs visual inspection.'})
(H/('video_decode_check_'+args.view+'.json' if args.view else 'video_decode_check.json')).write_text(json.dumps({'rows':rows},indent=2)+'\n',encoding='utf-8');print(json.dumps(rows,indent=2))
