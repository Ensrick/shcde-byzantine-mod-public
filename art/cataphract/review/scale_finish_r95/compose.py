from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import subprocess,json,hashlib,imageio_ffmpeg,sys
H=Path(__file__).resolve().parent;W=H/'_work';A=W/'audit';A.mkdir(exist_ok=True);font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',15);rows=[]
labels={'mace_cheer':'Mace cheer','lance_cheer':'Lance cheer','death':'Mace ordinary death','arrow':'Mace arrow death'}
def frame(p):
 im=Image.open(p).convert('RGBA');bg=Image.new('RGBA',im.size,(44,46,50,255));bg.alpha_composite(im);return bg.convert('RGB')
actions=sys.argv[1:] or list(labels);assert all(a in labels for a in actions)
for action in actions:
 comparison={};rec=json.loads((H/(action+'_render_receipt.json')).read_text());count=len(rec['native_phases']);phase=rec['native_phases']
 for finish,views in [('steel',['quarter','side']),('gold',['quarter'])]:
  for view in views:
   key=finish+'_'+view;files=sorted((W/'renders'/action/key).glob('p*.png'));assert len(files)==count;frames=[frame(p) for p in files]
   if view=='quarter':comparison[finish]=[im.copy() for im in frames]
   for im in frames:ImageDraw.Draw(im).text((10,10),labels[action]+' / '+finish+' / '+view,font=font,fill='white')
   movie=H/(action+'_'+key+'.mp4');proc=subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),'-y','-loglevel','error','-f','rawvideo','-pixel_format','rgb24','-video_size','480x480','-framerate','20','-i','pipe:0','-an','-c:v','libx264','-threads','2','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(movie)],stdin=subprocess.PIPE)
   for im in frames:proc.stdin.write(im.tobytes())
   proc.stdin.close();assert proc.wait()==0
   small=[im.resize((360,360),Image.Resampling.LANCZOS).convert('P',palette=Image.Palette.ADAPTIVE,colors=128) for im in frames];gif=H/(action+'_'+key+'.gif');small[0].save(gif,save_all=True,append_images=small[1:],duration=50,loop=0,disposal=2,optimize=True)
   reader=imageio_ffmpeg.read_frames(str(movie),pix_fmt='rgb24');meta=next(reader);decoded=[Image.frombytes('RGB',(480,480),b) for b in reader];assert len(decoded)==count
   sheets=[]
   for chunk in range(0,count,30):
    sheet=Image.new('RGB',(1000,6*220),(44,46,50));draw=ImageDraw.Draw(sheet)
    for j,im in enumerate(decoded[chunk:chunk+30]):
     x=j%5*200;y=j//5*220;sheet.paste(im.resize((200,200)),(x,y+20));draw.text((x+3,y+2),str(phase[j+chunk])+' '+key,font=font,fill='white')
    dest=A/(action+'_'+key+f'_{chunk:03d}.jpg');sheet.save(dest,quality=94);sheets.append(str(dest))
   rows.append({'action':action,'key':key,'decoded_frames':count,'fps':meta['fps'],'seconds':count/20,'audit_sheets':sheets,'sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [movie,gif]}})
 comp=[]
 for i in range(count):
  im=Image.new('RGB',(720,390),(44,46,50));draw=ImageDraw.Draw(im)
  for j,finish in enumerate(['steel','gold']):im.paste(comparison[finish][i].resize((360,360),Image.Resampling.LANCZOS),(j*360,30));draw.text((j*360+10,6),labels[action]+' / '+finish,font=font,fill='white')
  comp.append(im.convert('P',palette=Image.Palette.ADAPTIVE,colors=128))
 p=H/(action+'_steel_gold.gif');comp[0].save(p,save_all=True,append_images=comp[1:],duration=50,loop=0,disposal=2,optimize=True)
 opposite=sorted((W/'renders'/action/'opposite').glob('p*.png'));assert len(opposite)==9;sheet=Image.new('RGB',(1200,1260),(44,46,50));draw=ImageDraw.Draw(sheet)
 for i,p in enumerate(opposite):sheet.paste(frame(p).resize((400,400)),(i%3*400,i//3*420+20));draw.text((i%3*400+6,i//3*420+1),p.stem+' '+labels[action],font=font,fill='white')
 sheet.save(H/(action+'_opposite.jpg'),quality=94)
 print('Composed and decoded',action,count*3,'native frames',flush=True)
(H/('media_receipt.json' if len(actions)==4 else 'media_'+('_'.join(actions))+'.json')).write_text(json.dumps({'clips':rows,'processing':'Alpha composite/captions/resample/codec only. Actual full-length native renders, no generated or repainted pixels.'},indent=2)+'\n')
