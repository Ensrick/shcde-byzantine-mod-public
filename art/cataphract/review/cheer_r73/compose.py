"""Native PNGs to complete review media; no bitmap alteration of model details."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib,subprocess
import imageio_ffmpeg
H=Path(__file__).resolve().parent;W=H/'_work'
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',15)
def native(path):
 im=Image.open(path).convert('RGBA');back=Image.new('RGBA',im.size,(44,46,50,255));back.alpha_composite(im);return back.convert('RGB')
media=[]
for name,fps in [('quarter',20),('right',20),('rear_quarter',10)]:
 files=sorted((W/'renders'/name).glob('p*.png'));assert len(files)==(46 if fps==10 else 91)
 frames=[native(p) for p in files]
 for im in frames:ImageDraw.Draw(im).text((12,12),'Cataphract / mounted cheer / '+name,font=small,fill='white')
 gif=H/(name+'.gif');frames[0].save(gif,save_all=True,append_images=frames[1:],duration=1000//fps,loop=0,disposal=2)
 video=H/(name+'.mp4');cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-y','-loglevel','error','-f','rawvideo','-pixel_format','rgb24','-video_size','480x480','-framerate',str(fps),'-i','pipe:0','-an','-c:v','libx264','-threads','2','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',str(video)]
 proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
 for im in frames:proc.stdin.write(im.tobytes())
 proc.stdin.close();assert proc.wait()==0
 for path in [gif,video]:media.append({'path':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'frames':len(frames),'fps':fps,'includes':'Complete raise, gestures, recovery and exact native pose endpoint.'})
phases=[0,26,52,77,103,129,154,180];names=['quarter','right','rear_quarter','front','left'];tile=256
sheet=Image.new('RGB',(len(phases)*tile,len(names)*(tile+26)),(44,46,50));draw=ImageDraw.Draw(sheet)
for row,name in enumerate(names):
 files=list((W/'renders'/name).glob('p*.png'))
 for col,f in enumerate(phases):
  p=min(files,key=lambda p:abs(int(p.stem[1:])-f));im=native(p).resize((tile,tile),Image.Resampling.LANCZOS)
  x=col*tile;y=row*(tile+26);sheet.paste(im,(x,y+26));draw.text((x+8,y+3),name+' / '+p.stem[1:],font=small,fill='white')
sheet.save(H/'angles.jpg',quality=93)
media.append({'path':'angles.jpg','sha256':hashlib.sha256((H/'angles.jpg').read_bytes()).hexdigest(),'scope':'Five camera angles over eight phases; nearest sampled phase labeled explicitly.'})
(H/'media_receipt.json').write_text(json.dumps({'native_scene_sha256':json.loads((H/'scene_receipt.json').read_text())['sha256'],'media':media,'processing':'Native render alpha composited over dark gray; titles, gallery resize and lossy video encoding only. No generated/postpainted model details.'},indent=2)+'\n',encoding='utf-8')
print('Complete native cheer media ready')
