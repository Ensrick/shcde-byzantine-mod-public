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
for name,fps in [('mace',20),('lance',20)]:
 files=sorted((W/'renders'/name).glob('p*.png'));assert len(files)==91
 frames=[native(p) for p in files]
 for im in frames:ImageDraw.Draw(im).text((12,12),'Cataphract / kite cheer / '+name,font=small,fill='white')
 gif=H/(name+'.gif');frames[0].save(gif,save_all=True,append_images=frames[1:],duration=1000//fps,loop=0,disposal=2)
 video=H/(name+'.mp4');cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-y','-loglevel','error','-f','rawvideo','-pixel_format','rgb24','-video_size','480x640','-framerate',str(fps),'-i','pipe:0','-an','-c:v','libx264','-threads','2','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',str(video)]
 proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
 for im in frames:proc.stdin.write(im.tobytes())
 proc.stdin.close();assert proc.wait()==0
 for path in [gif,video]:media.append({'path':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'frames':len(frames),'fps':fps,'includes':'Complete raise, gestures, recovery and exact native pose endpoint.'})
phases=[0,16,32,60,100,150,180];names=['mace_right','mace_rear','lance_right','lance_rear'];tile=210;tall=280
sheet=Image.new('RGB',(len(phases)*tile,len(names)*(tall+26)),(44,46,50));draw=ImageDraw.Draw(sheet)
for row,name in enumerate(names):
 for col,f in enumerate(phases):
  im=native(W/'renders'/name/f'p{f:03d}.png').resize((tile,tall),Image.Resampling.LANCZOS)
  x=col*tile;y=row*(tall+26);sheet.paste(im,(x,y+26));draw.text((x+8,y+3),name+' / '+str(f),font=small,fill='white')
sheet.save(H/'contact_angles.jpg',quality=94)
media.append({'path':'contact_angles.jpg','sha256':hashlib.sha256((H/'contact_angles.jpg').read_bytes()).hexdigest(),'scope':'Both kite/weapon combinations, two additional cameras and seven exact phases.'})
receipt=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'))
catalog=Image.new('RGB',(4*300,4*336),(44,46,50));draw=ImageDraw.Draw(catalog)
for i,item in enumerate(receipt['variants']):
 im=native(W/'renders'/f'catalog_{i:02d}'/'p060.png').resize((300,300),Image.Resampling.LANCZOS)
 x=(i%4)*300;y=(i//4)*336;catalog.paste(im,(x,y+36));draw.text((x+8,y+3),item['key'],font=small,fill='white');draw.text((x+8,y+19),'shield fit crop / raised phase60',font=small,fill='white')
catalog.save(H/'raised_shields.jpg',quality=94)
media.append({'path':'raised_shields.jpg','sha256':hashlib.sha256((H/'raised_shields.jpg').read_bytes()).hexdigest(),'scope':'All16 accepted shield appearances in the same raised-lance phase; fit/detail crops, not full lance framing.'})
# Direct comparison of the two complete native clips; no resampling of time.
both=[]
for a,b in zip(sorted((W/'renders'/'mace').glob('p*.png')),sorted((W/'renders'/'lance').glob('p*.png'))):
 pair=Image.new('RGB',(960,640),(44,46,50));pair.paste(native(a),(0,0));pair.paste(native(b),(480,0))
 draw=ImageDraw.Draw(pair);draw.text((12,12),'Kite shield / mace cheer',font=font,fill='white');draw.text((492,12),'Kite shield / lance cheer',font=font,fill='white')
 both.append(pair)
assert len(both)==91
both[0].save(H/'kite_cheers.gif',save_all=True,append_images=both[1:],duration=50,loop=0,disposal=2)
media.append({'path':'kite_cheers.gif','sha256':hashlib.sha256((H/'kite_cheers.gif').read_bytes()).hexdigest(),'scope':'Both complete native91-frame clips side by side, same phase/time and background/title only.'})
(H/'media_receipt.json').write_text(json.dumps({'native_scene_sha256':json.loads((H/'scene_receipt.json').read_text())['scene_sha256'],'media':media,'processing':'Native render alpha composited over dark gray; titles, gallery resize and lossy video encoding only. No generated/postpainted model details.'},indent=2)+'\n',encoding='utf-8')
print('Complete native cheer media ready')
