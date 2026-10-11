from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib,subprocess,imageio_ffmpeg,sys
H=Path(__file__).resolve().parent;W=H/'_work';D=W/'audit';D.mkdir(exist_ok=True);font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',16)
gait=sys.argv[-1];rows=[]
def frame(path):
 im=Image.open(path).convert('RGBA');bg=Image.new('RGBA',im.size,(44,46,50,255));bg.alpha_composite(im);return bg.convert('RGB')
for finish,views in [('steel',['quarter','side','rear']),('gold',['quarter'])]:
 for view in views:
  key=gait+'_'+finish+'_'+view;files=sorted((W/'renders'/key).glob('p*.png'));assert len(files)==64,(key,len(files));frames=[frame(p) for p in files]
  for im in frames:ImageDraw.Draw(im).text((10,10),gait.title()+' / '+finish+' scale / '+view,font=font,fill='white')
  dest=H/(key+'.mp4');proc=subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),'-y','-loglevel','error','-f','rawvideo','-pixel_format','rgb24','-video_size','480x480','-framerate','20','-i','pipe:0','-an','-c:v','libx264','-threads','2','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(dest)],stdin=subprocess.PIPE)
  for im in frames:proc.stdin.write(im.tobytes())
  proc.stdin.close();assert proc.wait()==0
  small=[im.resize((360,360),Image.Resampling.LANCZOS).convert('P',palette=Image.Palette.ADAPTIVE,colors=128) for im in frames];gif=H/(key+'.gif');small[0].save(gif,save_all=True,append_images=small[1:],duration=50,loop=0,disposal=2,optimize=True)
  reader=imageio_ffmpeg.read_frames(str(dest),pix_fmt='rgb24');meta=next(reader);decoded=[Image.frombytes('RGB',(480,480),b) for b in reader];assert len(decoded)==64
  for start in range(0,64,16):
   sheet=Image.new('RGB',(1000,4*275),(44,46,50));draw=ImageDraw.Draw(sheet)
   for j,im in enumerate(decoded[start:start+16]):
    x=j%4*250;y=j//4*275;sheet.paste(im.resize((250,250)),(x,y+25));draw.text((x+3,y+3),key+' '+str((start+j)*2),font=font,fill='white')
   sheet.save(D/(key+'_'+str(start//16)+'.jpg'),quality=94)
  rows.append({'key':key,'frames':64,'fps':meta['fps'],'sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [dest,gif]}})
# Easy material comparison at the same native pose; no generated pixels.
out=Image.new('RGB',(960,520),(44,46,50));draw=ImageDraw.Draw(out)
for i,finish in enumerate(['steel','gold']):out.paste(frame(W/'renders'/(gait+'_'+finish+'_quarter')/'p000.png'),(i*480,40));draw.text((i*480+10,10),finish.title()+' scale armor',font=font,fill='white')
out.save(H/(gait+'_finishes.jpg'),quality=94)
comparisons=[]
for f in range(0,128,2):
 sheet=Image.new('RGB',(720,390),(44,46,50));draw=ImageDraw.Draw(sheet)
 for i,finish in enumerate(['steel','gold']):
  sheet.paste(frame(W/'renders'/(gait+'_'+finish+'_quarter')/f'p{f:03d}.png').resize((360,360),Image.Resampling.LANCZOS),(i*360,30));draw.text((i*360+10,7),gait.title()+' / '+finish.title()+' scale',font=font,fill='white')
 comparisons.append(sheet.convert('P',palette=Image.Palette.ADAPTIVE,colors=128))
dest=H/(gait+'_steel_gold.gif');comparisons[0].save(dest,save_all=True,append_images=comparisons[1:],duration=50,loop=0,disposal=2,optimize=True)
rows.append({'key':gait+'_steel_gold','frames':64,'fps':20,'sha256':{dest.name:hashlib.sha256(dest.read_bytes()).hexdigest()}})
(H/(gait+'_media_receipt.json')).write_text(json.dumps({'rows':rows,'processing':'Plain alpha background, captions/codec and GIF scaling only; every native frame included'},indent=2)+'\n');print('Completed',gait,len(rows),'clips')
