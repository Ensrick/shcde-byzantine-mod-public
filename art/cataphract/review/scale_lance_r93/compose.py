from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import subprocess,json,hashlib,imageio_ffmpeg
H=Path(__file__).resolve().parent;W=H/'_work';A=W/'audit';A.mkdir(exist_ok=True);font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',16);rows=[];comparison={}
def frame(p):
 im=Image.open(p).convert('RGBA');bg=Image.new('RGBA',im.size,(44,46,50,255));bg.alpha_composite(im);return bg.convert('RGB')
for finish,views in [('steel',['quarter','side','rear']),('gold',['quarter'])]:
 for view in views:
  key=finish+'_'+view;files=sorted((W/'renders'/key).glob('p*.png'));assert len(files)==50;frames=[frame(p) for p in files]
  if view=='quarter':comparison[finish]=[im.copy() for im in frames]
  for im in frames:ImageDraw.Draw(im).text((10,10),'Scale lance / '+finish+' / '+view,font=font,fill='white')
  movie=H/(key+'.mp4');proc=subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),'-y','-loglevel','error','-f','rawvideo','-pixel_format','rgb24','-video_size','480x480','-framerate','20','-i','pipe:0','-an','-c:v','libx264','-threads','2','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(movie)],stdin=subprocess.PIPE)
  for im in frames:proc.stdin.write(im.tobytes())
  proc.stdin.close();assert proc.wait()==0
  small=[im.resize((360,360),Image.Resampling.LANCZOS).convert('P',palette=Image.Palette.ADAPTIVE,colors=128) for im in frames];gif=H/(key+'.gif');small[0].save(gif,save_all=True,append_images=small[1:],duration=50,loop=0,disposal=2,optimize=True)
  reader=imageio_ffmpeg.read_frames(str(movie),pix_fmt='rgb24');meta=next(reader);decoded=[Image.frombytes('RGB',(480,480),b) for b in reader];assert len(decoded)==50
  # Complete temporal review, every actual decoded frame retained.
  sheet=Image.new('RGB',(1000,10*220),(44,46,50));draw=ImageDraw.Draw(sheet)
  for i,im in enumerate(decoded):
   x=i%5*200;y=i//5*220;sheet.paste(im.resize((200,200)),(x,y+20));draw.text((x+3,y+2),str(i*2)+' '+key,font=font,fill='white')
  sheet.save(A/(key+'_all.jpg'),quality=94)
  rows.append({'key':key,'decoded_frames':50,'fps':meta['fps'],'seconds':2.5,'sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [movie,gif]}})
comp=[]
for i in range(50):
 im=Image.new('RGB',(720,390),(44,46,50));draw=ImageDraw.Draw(im)
 for j,finish in enumerate(['steel','gold']):im.paste(comparison[finish][i].resize((360,360),Image.Resampling.LANCZOS),(j*360,30));draw.text((j*360+10,6),'Scale lance / '+finish,font=font,fill='white')
 comp.append(im.convert('P',palette=Image.Palette.ADAPTIVE,colors=128))
p=H/'lance_steel_gold.gif';comp[0].save(p,save_all=True,append_images=comp[1:],duration=50,loop=0,disposal=2,optimize=True)
(H/'media_receipt.json').write_text(json.dumps({'clips':rows,'comparison_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'processing':'Alpha background/caption/downsample/codec only; no generated or painted pixels; all50 native frames per clip retained.'},indent=2)+'\n');print('Four complete clips composed and decoded; visual sheet review pending')
