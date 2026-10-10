from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib,subprocess,numpy as np,imageio_ffmpeg,argparse
H=Path(__file__).resolve().parent;W=H/'_work';D=W/'audit';D.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',15)
def native(p):
 im=Image.open(p).convert('RGBA');bg=Image.new('RGBA',im.size,(44,46,50,255));bg.alpha_composite(im);return bg.convert('RGB')
parser=argparse.ArgumentParser();parser.add_argument('--view',choices=['kite_game','kite_right','kite_opposite']);args=parser.parse_args()
rows=[];decoded_rows=[]
for view in ([args.view] if args.view else ['kite_game','kite_right','kite_opposite']):
 files=sorted((W/'renders'/view).glob('p*.png'));assert len(files)==36
 frames=[native(p) for p in files]
 for im in frames:ImageDraw.Draw(im).text((12,12),'Cataphract / two-blow mace / '+view,font=font,fill='white')
 dest=H/(view+'.mp4');proc=subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),'-y','-loglevel','error','-f','rawvideo','-pixel_format','rgb24','-video_size','480x480','-framerate','20','-i','pipe:0','-an','-c:v','libx264','-threads','2','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',str(dest)],stdin=subprocess.PIPE)
 for im in frames:proc.stdin.write(im.tobytes())
 proc.stdin.close();assert proc.wait()==0
 small=[im.resize((320,320),Image.Resampling.LANCZOS).convert('P',palette=Image.Palette.ADAPTIVE,colors=128) for im in frames]
 gif=H/(view+'.gif');small[0].save(gif,save_all=True,append_images=small[1:],duration=50,loop=0,disposal=2,optimize=True)
 reader=imageio_ffmpeg.read_frames(str(dest),pix_fmt='rgb24');meta=next(reader);decoded=[Image.frombytes('RGB',(480,480),b) for b in reader];assert len(decoded)==36
 errors=[]
 for im,expected in zip(decoded,frames):
  mse=float(((np.array(im,dtype=float)-np.array(expected,dtype=float))**2).mean());errors.append(float(10*np.log10(255**2/max(mse,1e-12))))
 for start in range(0,36,24):
  sheet=Image.new('RGB',(1200,4*226),(44,46,50));draw=ImageDraw.Draw(sheet)
  for j,im in enumerate(decoded[start:start+24]):
   x=j%6*200;y=j//6*226;sheet.paste(im.resize((200,200),Image.Resampling.LANCZOS),(x,y+26));draw.text((x+4,y+4),view+' / '+files[start+j].stem[1:],font=font,fill='white')
  sheet.save(D/f'{view}_{start//24:02d}.jpg',quality=94)
 decoded_rows.append({'view':view,'decoded_frames':36,'fps':meta['fps'],'minimum_psnr_db':min(errors),'mean_psnr_db':float(np.mean(errors)),'scope':'Decoded codec/frame integrity; all sheets require actual visual inspection.'})
 rows.extend({'path':p.name,'sha256':sha(p),'bytes':p.stat().st_size,'scope':'Full36-frame/1.8s native clip; GIF downsized320px, movie480px.'} for p in [dest,gif])
if not args.view:
 phases=[0,12,24,36,48,60,70];sheet=Image.new('RGB',(7*220,2*246),(44,46,50));draw=ImageDraw.Draw(sheet)
 for row,view in enumerate(['kite_game','round_game']):
  for col,f in enumerate(phases):
   im=native(W/'renders'/view/f'p{f:03d}.png').resize((220,220),Image.Resampling.LANCZOS);x=col*220;y=row*246;sheet.paste(im,(x,y+26));draw.text((x+4,y+4),view+' / '+str(f),font=font,fill='white')
 sheet.save(H/'shield_comparison.jpg',quality=94)
(H/('media_receipt_'+args.view+'.json' if args.view else 'media_receipt.json')).write_text(json.dumps({'scene_sha256':json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'))['scene_sha256'],'media':rows,'processing':'Native alpha background/title/codec and GIF gallery scaling only. No AI/postpaint model changes.'},indent=2)+'\n',encoding='utf-8')
(H/('video_decode_check_'+args.view+'.json' if args.view else 'video_decode_check.json')).write_text(json.dumps({'rows':decoded_rows},indent=2)+'\n',encoding='utf-8')
print('R79 complete native two-blow mace attack media decoded',decoded_rows)
